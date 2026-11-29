"""Derive a student's progress from their `tk.*` event stream. Pure: no database access."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from app.models import utcnow
from app.services import tukey_store as st
from app.tutoring.course import (
    ACHIEVEMENTS,
    COURSE,
    HINT_PENALTY,
    MAX_HINTS,
    TOPICS,
    Achievement,
    Task,
    classify_error,
    material_by_id,
)

WHY_BONUS = 15
MIN_XP_SHARE = 0.55


@dataclass
class Event:
    action: str
    payload: dict
    at: datetime


@dataclass
class TaskState:
    task: Task
    started_at: datetime | None = None
    completed_at: datetime | None = None
    code: str | None = None
    hints_used: int = 0
    runs: int = 0
    failed_runs: int = 0
    fail_streak: int = 0
    answer_requests: int = 0
    prompt_attacks: int = 0
    xp_earned: int = 0
    why_answered: bool = False
    last_run: dict | None = None
    last_activity: datetime | None = None

    @property
    def status(self) -> str:
        if self.completed_at:
            return "completed"
        if self.started_at:
            return "active"
        return "draft" if self.task.generated else "new"

    @property
    def progress(self) -> int:
        if self.completed_at:
            return 100
        run = self.last_run or {}
        total = run.get("total") or len(self.task.tests) or 1
        return round(100 * (run.get("passed") or 0) / total)

    @property
    def current_code(self) -> str:
        return self.code if self.code is not None else self.task.starter_code

    @property
    def next_hint(self) -> int:
        return min(MAX_HINTS, self.hints_used + 1)


@dataclass
class Mistake:
    at: datetime
    task_id: str
    test: str
    kind: str


@dataclass
class StudentProgress:
    tasks: dict[str, TaskState]
    activity: Counter = field(default_factory=Counter)
    mistakes: list[Mistake] = field(default_factory=list)
    log: list[dict] = field(default_factory=list)
    materials_read: set[str] = field(default_factory=set)
    practices: int = 0
    explains: int = 0
    bonus_xp: int = 0

    @property
    def completed(self) -> list[TaskState]:
        return [s for s in self.tasks.values() if s.status == "completed"]

    @property
    def active(self) -> list[TaskState]:
        return [s for s in self.tasks.values() if s.status == "active"]

    @property
    def xp(self) -> int:
        return sum(s.xp_earned for s in self.tasks.values()) + self.bonus_xp

    @property
    def level(self) -> str:
        if self.xp >= 600:
            return "Advanced"
        if self.xp >= 200:
            return "Intermediate"
        return "Beginner"

    @property
    def last_activity(self) -> datetime | None:
        stamps = [s.last_activity for s in self.tasks.values() if s.last_activity]
        return max(stamps) if stamps else None

    @property
    def hints_used(self) -> int:
        return sum(s.hints_used for s in self.tasks.values())

    @property
    def course_progress(self) -> int:
        done = sum(1 for s in self.completed if not s.task.generated and not s.task.lab)
        return round(100 * done / len(COURSE))

    def streak(self, today: date | None = None) -> int:
        today = today or utcnow().date()
        days = set(self.activity)
        cursor = today if today in days else today - timedelta(days=1)
        count = 0
        while cursor in days:
            count += 1
            cursor -= timedelta(days=1)
        return count

    def topic_mastery(self) -> list[dict]:
        out = []
        for topic in TOPICS:
            course_tasks = [t for t in COURSE if t.topic == topic]
            done = sum(1 for t in course_tasks if self.tasks[t.id].status == "completed")
            out.append(
                {"topic": topic, "done": done, "total": len(course_tasks),
                 "pct": round(100 * done / len(course_tasks)) if course_tasks else 0}
            )
        return out

    def activity_series(self, days: int = 30, today: date | None = None) -> list[tuple[date, int]]:
        today = today or utcnow().date()
        return [
            (today - timedelta(days=i), self.activity.get(today - timedelta(days=i), 0))
            for i in range(days - 1, -1, -1)
        ]

    def mistake_kinds(self) -> Counter:
        return Counter(m.kind for m in self.mistakes)

    def unlocked(self, today: date | None = None) -> list[Achievement]:
        streak = self.streak(today)
        done = self.completed
        checks = {
            "first-code": any(s.runs for s in self.tasks.values()),
            "first-task": len(done) >= 1,
            "five-tasks": len(done) >= 5,
            "streak-3": streak >= 3,
            "streak-7": streak >= 7,
            "fast": any(
                s.started_at and s.completed_at
                and (s.completed_at - s.started_at) < timedelta(minutes=5)
                for s in done
            ),
            "no-hints": any(s.hints_used == 0 for s in done),
            "never-give-up": any(s.hints_used >= MAX_HINTS for s in done),
            "debugger": any(s.failed_runs >= 3 for s in done),
            "explainer": self.explains >= 1,
            "loop-master": all(
                self.tasks[i].status == "completed" for i in ("loops", "nested-loops")
            ),
            "practice": self.practices >= 1,
        }
        return [a for a in ACHIEVEMENTS if checks.get(a.id)]

    def recommendations(self) -> list[str]:
        out: list[str] = []
        weak = self.mistake_kinds().most_common(1)
        if weak:
            out.append(f"Review mistakes of type “{weak[0][0]}” - open the lesson for your last failing task.")
        nxt = next((t for t in COURSE if self.tasks[t.id].status != "completed"), None)
        if nxt:
            out.append(f"Next step: “{nxt.title}” ({nxt.topic}).")
        if self.completed:
            oldest = min(self.completed, key=lambda s: s.completed_at).task
            out.append(f"Spaced repetition: re-explain “{oldest.title}” in your own words in the chat.")
        if self.hints_used > 2 * max(1, len(self.completed)):
            out.append("Try your next task without hints for the first 10 minutes.")
        return out[:4]


def xp_for(task: Task, hints_used: int) -> int:
    share = max(MIN_XP_SHARE, 1 - HINT_PENALTY * min(hints_used, MAX_HINTS))
    return round(task.xp * share)


def build(events: list[Event], extra_tasks: list[Task] | None = None) -> StudentProgress:
    all_tasks = [*COURSE, *(extra_tasks or [])]
    tasks = {t.id: TaskState(t) for t in all_tasks}
    progress = StudentProgress(tasks=tasks)

    for ev in events:
        p = ev.payload or {}
        state = tasks.get(p.get("task", ""))
        progress.activity[ev.at.date()] += 1
        if ev.action == st.MATERIAL:
            progress.materials_read.add(p.get("material", ""))
            lesson = material_by_id(p.get("material", ""))
            title = lesson.title if lesson else p.get("material")
            progress.log.append({"at": ev.at, "icon": "📖", "text": f"Read lesson “{title}”"})
            continue
        if ev.action == st.PRACTICE:
            progress.practices += 1
            progress.log.append({"at": ev.at, "icon": "✨", "text": f"Created practice “{p.get('data', {}).get('title', '')}”"})
            continue
        if state is None:
            continue
        state.last_activity = ev.at
        if state.started_at is None:
            state.started_at = ev.at
        if ev.action == st.CODE:
            state.code = p.get("code", state.code)
        elif ev.action == st.HINT:
            state.hints_used = min(MAX_HINTS, state.hints_used + 1)
            progress.log.append({"at": ev.at, "icon": "💡", "text": f"Hint {state.hints_used}/3 in “{state.task.title}”"})
        elif ev.action == st.ANSWER_REQUEST:
            state.answer_requests += 1
        elif ev.action == st.PROMPT_ATTACK:
            state.prompt_attacks += 1
            progress.log.append(
                {"at": ev.at, "icon": "🚩", "text": f"Tried to change the tutor's rules in “{state.task.title}”"}
            )
        elif ev.action == st.RUN:
            _apply_run(state, p, ev, progress)
        elif ev.action == st.COMPLETED and state.completed_at is None:
            state.completed_at = ev.at
            state.xp_earned = xp_for(state.task, state.hints_used)
            progress.log.append({"at": ev.at, "icon": "🎯", "text": f"Completed “{state.task.title}” (+{state.xp_earned} XP)"})
        elif ev.action == st.WHY and not state.why_answered:
            state.why_answered = True
            progress.explains += 1
            progress.bonus_xp += WHY_BONUS
            progress.log.append({"at": ev.at, "icon": "💬", "text": f"Explained why “{state.task.title}” works (+{WHY_BONUS} XP)"})

    progress.log.sort(key=lambda item: item["at"], reverse=True)
    return progress


def _apply_run(state: TaskState, p: dict, ev: Event, progress: StudentProgress) -> None:
    state.runs += 1
    if p.get("code") is not None:
        state.code = p["code"]
    state.last_run = p
    total = p.get("total") or 0
    passed = p.get("passed") or 0
    if total and passed == total:
        state.fail_streak = 0
        return
    state.failed_runs += 1
    state.fail_streak += 1
    tests = p.get("tests") or []
    failed = [t for t in tests if not t.get("passed")]
    if not tests:
        progress.mistakes.append(Mistake(ev.at, state.task.id, "(code did not run)", classify_error(p.get("error_type"))))
    for t in failed:
        progress.mistakes.append(Mistake(ev.at, state.task.id, t.get("name", "?"), classify_error(t.get("error_type"))))


def from_rows(rows) -> list[Event]:
    return [Event(r.action, r.payload or {}, r.created_at) for r in rows]
