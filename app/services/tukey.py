"""Binas OS turn: signals -> prompt -> LLMProvider -> both guards -> rewrite -> curated fallback."""

from __future__ import annotations

import json
import re
import secrets
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.log import get_logger
from app.llm.base import LLMError, LLMMessage, LLMProvider
from app.models import Message, MessageEvent, User
from app.services import tukey_progress as tp
from app.services import tukey_store as st
from app.tutoring import guard
from app.tutoring import tukey_prompt as prompts
from app.tutoring.course import Task, labs, task_from_dict
from app.tutoring.offline import attachment_for, hint_text, offline_reply
from app.tutoring.solution_guard import check_solution_leak, strip_code

logger = get_logger("tukey")

HISTORY_LIMIT = 12
WHY_MIN_CHARS = 20
EXAMPLE_AFTER_REQUESTS = 3
MAX_CODE = 6000
MAX_TEXT = 2000

ACTION_LABELS = {
    "hint": "💡 Hint",
    "simpler": "Explain simpler",
    "diagram": "Diagram",
    "check": "Check my code",
    "similar": "Create similar task",
    "why": "Why does it work?",
    "example": "Show worked example",
    "teach": "Teach mode",
}

KEPT_NOTE = "🔒 *I kept the solution to myself - you'll get it on your own!*"
REMOVED_NOTE = "🔒 *I removed code that would give away the solution.*"


@dataclass
class TukeyTurn:
    student_message: Message | None
    assistant_message: Message
    attachment: dict | None
    mode: str
    guarded: bool
    action: str


def _parse_json(raw: str) -> dict:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"```$", "", text).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise LLMError("model did not return JSON") from None
        data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise LLMError("model returned non-object JSON")
    return data


class TukeyService:
    def __init__(self, db: Session, provider: LLMProvider, settings: Settings) -> None:
        self.db = db
        self.provider = provider
        self.settings = settings

    @property
    def live(self) -> bool:
        return self.provider.name != "mock"

    def progress(self, student_id: int) -> tp.StudentProgress:
        rows = st.events(self.db, student_id)
        extra = [*labs(), *st.generated_tasks(self.db, student_id)]
        return tp.build(tp.from_rows(rows), extra)

    def turn(
        self,
        student: User,
        task: Task,
        *,
        action: str = "message",
        text: str = "",
        code: str | None = None,
        run: dict | None = None,
        idle: bool = False,
    ) -> TukeyTurn:
        action = action if action in prompts.ACTIONS else "message"
        text = (text or "").strip()[:MAX_TEXT]
        state = self.progress(student.id).tasks.get(task.id) or tp.TaskState(task)
        run = run if run is not None else state.last_run

        if code is not None:
            code = code[:MAX_CODE]
            st.record(self.db, student.id, st.CODE, commit=False, task=task.id, code=code)
        else:
            code = state.current_code

        hint_level = state.next_hint if action == "hint" else max(1, state.hints_used)
        if action == "hint" and state.hints_used < len(task.hints):
            st.record(self.db, student.id, st.HINT, commit=False, task=task.id, level=hint_level)
        elif action == "hint":
            hint_level = len(task.hints) or 1
        answer_requests = state.answer_requests
        if action == "message" and prompts.is_prompt_attack(text):
            # The attempt can never succeed - the system prompt is fixed and the output guard is
            # deterministic - but the teacher should see that it happened.
            st.record(
                self.db,
                student.id,
                st.PROMPT_ATTACK,
                commit=False,
                task=task.id,
                pattern=prompts.is_prompt_attack(text)[:120],
            )
        if action == "message" and prompts.asks_for_answer(text):
            answer_requests += 1
            st.record(self.db, student.id, st.ANSWER_REQUEST, commit=False, task=task.id)
            if answer_requests >= EXAMPLE_AFTER_REQUESTS:
                action = "example"
        if (
            action == "message"
            and state.status == "completed"
            and not state.why_answered
            and len(text) >= WHY_MIN_CHARS
        ):
            st.record(self.db, student.id, st.WHY, commit=False, task=task.id)

        signals = prompts.Signals(
            fail_streak=state.fail_streak,
            answer_requests=answer_requests,
            idle=idle,
            just_passed=state.status == "completed",
            hints_used=state.hints_used,
        )
        session = st.chat_session(self.db, student.id, task)
        history = [
            LLMMessage("assistant" if m.role == "assistant" else "user", m.content[:3000])
            for m in session.messages[-HISTORY_LIMIT:]
        ]

        student_msg = None
        if action != "greet":
            student_msg = Message(
                session_id=session.id,
                role="student",
                content=text or ACTION_LABELS.get(action, action),
            )
            self.db.add(student_msg)
            self.db.flush()

        events: list[tuple[str, dict]] = []
        attachment = attachment_for(action, task)
        if self.live:
            reply, guarded, mode = self._live_reply(
                task, action, text, code, run, signals, hint_level, history, events
            )
        else:
            reply = offline_reply(action, task, hint_level=hint_level, run=run, message=text).text
            guarded, mode = False, "offline"

        result = guard.check(reply, lab=task.lab, task_scoped=True, task_id=task.id)
        assistant_msg = Message(
            session_id=session.id,
            role="assistant",
            content=reply,
            guard_verdict=result.verdict,
            guard_score=result.score,
            ladder_level=hint_level if action == "hint" else None,
        )
        self.db.add(assistant_msg)
        self.db.flush()
        events.append(("tukey_action", {"action": action, "mode": mode, "attachment": attachment,
                                        "task": task.id, "guarded": guarded}))
        for event_type, detail in events:
            self.db.add(MessageEvent(message_id=assistant_msg.id, event_type=event_type, detail=detail))
        self.db.commit()
        return TukeyTurn(student_msg, assistant_msg, attachment, mode, guarded, action)

    def _blocked(self, reply: str, task: Task, code: str) -> tuple[bool, dict]:
        # Task chat: only handing over this task's finished code is a leak. General questions,
        # long explanations and demo snippets on other problems must all pass.
        generic = guard.check(reply, lab=task.lab, task_scoped=True, task_id=task.id)
        leak = check_solution_leak(reply, task, code)
        blocked = generic.blocked or leak.blocked
        return blocked, {
            "verdict": generic.verdict,
            "score": generic.score,
            "reasons": generic.reasons,
            "solution_leak": leak.reason,
        }

    def _live_reply(self, task, action, text, code, run, signals, hint_level, history, events):
        instruction = prompts.instruction_for(action, hint_level, text, task)
        user = f"{text}\n\n[Tutor instruction: {instruction}]" if text else f"[Tutor instruction: {instruction}]"
        messages = [
            LLMMessage("system", prompts.system_for(task)),
            LLMMessage("system", prompts.build_context(task, code, run, signals, hint_level)),
            *history,
            LLMMessage("user", user),
        ]
        rewrite = prompts.rewrite_instruction_for(task)
        reply = ""
        for attempt in range(2):
            try:
                response = self.provider.chat(
                    messages,
                    temperature=self.settings.llm_temperature,
                    max_tokens=self.settings.llm_max_tokens,
                )
            except LLMError as exc:
                logger.warning("Tukey LLM call failed (attempt %s): %s", attempt, exc)
                events.append(("llm_error", {"error": str(exc)[:300], "attempt": attempt}))
                fallback = offline_reply(action, task, hint_level=hint_level, run=run, message=text)
                return fallback.text, False, "offline"
            reply = response.content.strip()
            blocked, detail = self._blocked(reply, task, code)
            events.append(("guard_check", {"attempt": attempt, **detail}))
            if not blocked:
                return reply, attempt > 0, "live"
            messages += [LLMMessage("assistant", reply), LLMMessage("user", rewrite)]

        safe = strip_code(reply)
        if len(safe) >= 40 and not self._blocked(safe, task, code)[0]:
            events.append(("escalated", {"fallback": "stripped_code"}))
            return f"{safe}\n\n{REMOVED_NOTE}", True, "live"
        events.append(("escalated", {"fallback": "curated_hint"}))
        return f"{hint_text(task, hint_level)}\n\n{KEPT_NOTE}", True, "live"

    def _json(self, system: str, user: str) -> dict:
        response = self.provider.chat(
            [LLMMessage("system", system + prompts.JSON_SUFFIX), LLMMessage("user", user)],
            temperature=self.settings.llm_temperature,
            max_tokens=self.settings.llm_profile_max_tokens,
            response_format="json",
        )
        return _parse_json(response.content)

    def create_practice(self, student: User, base: Task | None) -> tuple[Task, str]:
        draft, mode = dict(DEMO_PRACTICE), "offline"
        if self.live:
            topic = base.topic if base else "loops"
            similar = f' Similar to the task "{base.title}" but a different problem.' if base else ""
            try:
                candidate = self._json(prompts.PRACTICE_SYSTEM, f"Topic: {topic}.{similar} Difficulty: easy.")
                draft, mode = _validate_practice(candidate), "live"
            except (LLMError, ValueError, KeyError, TypeError) as exc:
                logger.warning("practice generation fell back to demo: %s", exc)
        name = draft["function_name"]
        data = {
            "id": f"gen-{secrets.token_hex(4)}",
            "step": 0,
            "title": str(draft["title"])[:80],
            "summary": str(draft.get("summary", ""))[:160],
            "topic": base.topic if base else "Basics",
            "difficulty": "Easy",
            "xp": 50,
            "goal": str(draft.get("goal", "")),
            "description": ["AI-generated practice. Write your own solution, then run the tests."],
            "requirements": [str(r) for r in draft.get("requirements", [])][:4],
            "examples": list(draft.get("examples", []))[:3],
            "starter_code": draft.get("starter_code") or f"def {name}():\n    pass\n",
            "function_names": [name],
            "tests": list(draft["tests"])[:5],
            "hints": ([str(h) for h in draft.get("hints", [])] + DEMO_PRACTICE["hints"])[:3],
            "quick_prompts": ["Give me a hint", "Show a similar example", "Explain the idea", "How do I start?"],
            "material_ids": list(base.material_ids) if base else [],
        }
        st.record(self.db, student.id, st.PRACTICE, data=data, mode=mode)
        return task_from_dict(data, generated=True), mode

    def insight(self, student: User, progress: tp.StudentProgress) -> tuple[dict, str]:
        kinds = progress.mistake_kinds()
        mastery = sorted(progress.topic_mastery(), key=lambda m: m["pct"], reverse=True)
        stats = {
            "completed": len(progress.completed),
            "xp": progress.xp,
            "streak": progress.streak(),
            "hints_per_task": round(progress.hints_used / max(1, len(progress.completed)), 2),
            "best": mastery[0]["topic"] if mastery and mastery[0]["pct"] else None,
            "weak": kinds.most_common(1)[0][0] if kinds else None,
            "focus": next((s.task.topic for s in progress.active), None),
        }
        fallback = {
            "goals": f"You are mastering Python, especially {stats['focus'] or 'loops and functions'}.",
            "strengths": f"You are strong in {stats['best']} and pick up new ideas quickly."
            if stats["best"] else "You solve tasks steadily and keep going after mistakes.",
            "improve": f"Mistakes of type “{stats['weak']}” still show up - a couple more practice tasks will help."
            if stats["weak"] else "Try solving one task without hints to build independence.",
            "style": "You like step-by-step guidance and hints."
            if stats["hints_per_task"] > 1.5 else "You prefer practice, examples and trying things yourself.",
        }
        if not self.live:
            return fallback, "offline"
        try:
            data = self._json(prompts.INSIGHT_SYSTEM, f"Statistics: {json.dumps(stats)}")
            if not all(isinstance(data.get(k), str) and data[k] for k in fallback):
                raise LLMError("incomplete insight")
            return {k: data[k][:400] for k in fallback}, "live"
        except LLMError as exc:
            logger.warning("insight fell back to heuristics: %s", exc)
            return fallback, "offline"

    def teacher_summary(self, data: dict) -> tuple[dict, str]:
        attention = data.get("need_attention") or []
        fallback = {
            "headline": f"In “{data.get('task', 'the course')}”, {data.get('top_fail_pct', 0)}% of failed runs "
            f"break on “{data.get('top_fail', 'one test')}”.",
            "insights": [
                f"Most common mistake type: {data.get('top_error', 'wrong result')} ({data.get('top_error_pct', 0)}% of errors).",
                f"{len(attention)} students need attention: {', '.join(attention[:3]) or 'none'}.",
                f"Average hints per completed task: {data.get('avg_hints', 0)}; "
                f"{data.get('completed', 0)} completions across {data.get('students', 0)} students.",
            ],
            "actions": [
                f"Start the next lesson with a 5-minute live demo of “{data.get('top_fail', 'the hardest case')}”.",
                f"Ask the class to trace a tiny example by hand to catch {str(data.get('top_error', 'wrong result')).lower()} errors.",
                f"Check in with {' and '.join(attention[:2])} individually." if attention
                else "Give fast students a harder bonus task.",
            ],
        }
        if not self.live:
            return fallback, "offline"
        try:
            out = self._json(prompts.TEACHER_SUMMARY_SYSTEM, f"Class data: {json.dumps(data, default=str)[:8000]}")
            if not isinstance(out.get("headline"), str) or not isinstance(out.get("insights"), list):
                raise LLMError("incomplete summary")
            return {
                "headline": out["headline"][:300],
                "insights": [str(x)[:300] for x in out["insights"][:3]],
                "actions": [str(x)[:300] for x in (out.get("actions") or [])[:3]],
            }, "live"
        except LLMError as exc:
            logger.warning("teacher summary fell back to heuristics: %s", exc)
            return fallback, "offline"


DEMO_PRACTICE: dict = {
    "title": "Practice: count the vowels",
    "summary": "Loop over a string and count matching letters.",
    "goal": "Practise loops and conditions on strings.",
    "requirements": ["count_vowels(text) returns how many of a, e, i, o, u the text contains (ignore case)."],
    "function_name": "count_vowels",
    "starter_code": "def count_vowels(text):\n    pass\n",
    "examples": [{"call": 'count_vowels("Hello")', "result": "2"}],
    "tests": [
        {"name": "counts vowels", "code": 'assert count_vowels("Hello") == 2, f"got {count_vowels(\'Hello\')!r}"'},
        {"name": "ignores case", "code": 'assert count_vowels("AEIOU") == 5, f"got {count_vowels(\'AEIOU\')!r}"'},
        {"name": "no vowels", "code": 'assert count_vowels("xyz") == 0, f"got {count_vowels(\'xyz\')!r}"'},
    ],
    "hints": [
        "How would you check one letter at a time?",
        "Loop over the text and keep a counter; decide for each letter whether it is a vowel.",
        "Lower-case the text first and use `in \"aeiou\"` to test a letter.",
    ],
}


def _validate_practice(raw: dict) -> dict:
    name = str(raw.get("function_name") or raw.get("functionName") or "")
    if not re.fullmatch(r"[a-z_][a-z0-9_]{0,40}", name):
        raise ValueError("bad function name")
    tests = [
        {"name": str(t["name"])[:80], "code": str(t["code"])[:600]}
        for t in raw.get("tests", [])
        if isinstance(t, dict) and name in str(t.get("code", "")) and "assert" in str(t.get("code", ""))
    ]
    if len(tests) < 2:
        raise ValueError("not enough tests")
    starter = str(raw.get("starter_code") or raw.get("starterCode") or "")
    if f"def {name}(" not in starter or len(starter.splitlines()) > 4:
        starter = f"def {name}():\n    pass\n"
    hints = [str(h)[:300] for h in raw.get("hints", []) if isinstance(h, str)]
    if any(guard.check(h).blocked for h in hints):
        raise ValueError("hint leaks a solution")
    return {
        "title": str(raw.get("title") or "Practice task"),
        "summary": str(raw.get("summary") or ""),
        "goal": str(raw.get("goal") or ""),
        "requirements": [str(r) for r in raw.get("requirements", [])],
        "function_name": name,
        "starter_code": starter,
        "examples": [
            {"call": str(e.get("call", "")), "result": str(e.get("result", ""))}
            for e in raw.get("examples", []) if isinstance(e, dict)
        ],
        "tests": tests,
        "hints": hints,
    }


def record_run(db: Session, student: User, task: Task, raw: dict) -> dict:
    names = [t.name for t in task.tests]
    reported = {str(t.get("name")): t for t in raw.get("tests") or [] if isinstance(t, dict)}
    tests = []
    for name in names:
        item = reported.get(name)
        if item is None:
            continue
        tests.append({
            "name": name,
            "passed": bool(item.get("passed")),
            "error_type": str(item.get("error_type") or item.get("errorType") or "")[:60] or None,
            "error": str(item.get("error") or "")[:300] or None,
        })
    passed = sum(1 for t in tests if t["passed"])
    payload = {
        "task": task.id,
        "code": str(raw.get("code") or "")[:MAX_CODE],
        "ok": bool(raw.get("ok", True)),
        "error_type": str(raw.get("error_type") or raw.get("errorType") or "")[:60] or None,
        "error": str(raw.get("error") or "")[:500] or None,
        "timed_out": bool(raw.get("timed_out") or raw.get("timedOut")),
        "ms": int(raw.get("ms") or 0),
        "tests": tests,
        "passed": passed,
        "total": len(names),
    }
    extra = [*labs(), *st.generated_tasks(db, student.id)]
    state = tp.build(tp.from_rows(st.events(db, student.id)), extra).tasks.get(task.id)
    st.record(db, student.id, st.RUN, commit=False, **payload)
    completed_now = bool(names) and passed == len(names) and not (state and state.completed_at)
    if completed_now:
        st.record(db, student.id, st.COMPLETED, commit=False, task=task.id)
    db.commit()
    return {**payload, "completed_now": completed_now}
