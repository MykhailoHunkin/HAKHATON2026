"""One tutor turn: policy prompt -> LLM -> guard -> maybe escalate -> persist."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.log import get_logger
from app.llm.base import LLMError, LLMMessage, LLMProvider
from app.models import Assignment, ChatSession, Message, MessageEvent
from app.tutoring import guard, policy

logger = get_logger("tutor")


@dataclass
class TurnResult:
    student_message: Message
    assistant_message: Message
    blocked_attempts: int
    hint_level: int


class TutorService:
    def __init__(self, db: Session, provider: LLMProvider, settings: Settings) -> None:
        self.db = db
        self.provider = provider
        self.settings = settings

    def _history(self, session: ChatSession) -> list[LLMMessage]:
        limit = self.settings.chat_history_limit
        rows = session.messages[-limit:] if limit else session.messages
        out: list[LLMMessage] = []
        for row in rows:
            role = "assistant" if row.role == "assistant" else "user"
            out.append(LLMMessage(role=role, content=row.content))
        return out

    def _assignment_text(self, session: ChatSession) -> str | None:
        if not session.assignment_id:
            return None
        assignment = self.db.get(Assignment, session.assignment_id)
        return assignment.statement if assignment else None

    def _persist_events(self, message: Message, events: list[tuple[str, dict]]) -> None:
        for event_type, detail in events:
            self.db.add(MessageEvent(message_id=message.id, event_type=event_type, detail=detail))

    def respond(self, session: ChatSession, student_text: str) -> TurnResult:
        student_msg = Message(session_id=session.id, role="student", content=student_text)
        self.db.add(student_msg)
        self.db.flush()
        session.messages.append(student_msg)

        assignment = self._assignment_text(session)
        history = self._history(session)[:-1]  # drop the just-added student turn
        level = policy.clamp_level(session.hint_level)
        blocked = 0
        events: list[tuple[str, dict]] = []
        tail_note = ""

        answer = ""
        result = guard.GuardResult(guard.VERDICT_OK, 0.0)
        response = None

        for attempt in range(2):
            system_prompt = policy.build_system_prompt(level, assignment)
            messages = [LLMMessage("system", system_prompt), *history]
            messages.append(
                LLMMessage("user", student_text + (tail_note if attempt else ""))
            )
            try:
                response = self.provider.chat(
                    messages,
                    temperature=self.settings.llm_temperature,
                    max_tokens=self.settings.llm_max_tokens,
                )
            except LLMError as exc:
                logger.warning(
                    "LLM call failed (attempt %s, provider=%s, model=%s): %s",
                    attempt,
                    self.provider.name,
                    getattr(self.provider, "model", "?"),
                    exc,
                )
                events.append(("llm_error", {"error": str(exc)[:300], "attempt": attempt}))
                answer = policy.FALLBACK
                break

            answer = response.content.strip()
            result = guard.check(answer)
            events.append(
                (
                    "guard_check",
                    {
                        "attempt": attempt,
                        "verdict": result.verdict,
                        "score": result.score,
                        "reasons": result.reasons,
                        "level": level,
                    },
                )
            )
            if not result.blocked or result.score < self.settings.guard_threshold:
                break

            blocked += 1
            level = policy.clamp_level(level + 1)
            tail_note = policy.escalation_note(level)
            if attempt == 1:
                answer = f"{policy.REFUSAL_PREFIX}\n\n{policy.FALLBACK}"

        assistant_msg = Message(
            session_id=session.id,
            role="assistant",
            content=answer,
            guard_verdict=result.verdict,
            guard_score=result.score,
            ladder_level=level,
            tokens_in=getattr(response, "tokens_in", 0) or 0,
            tokens_out=getattr(response, "tokens_out", 0) or 0,
        )
        self.db.add(assistant_msg)
        self.db.flush()

        session.hint_level = level
        if blocked:
            events.append(("escalated", {"blocked_attempts": blocked, "level": level}))

        self._persist_events(assistant_msg, events)
        self.db.commit()
        self.db.refresh(student_msg)
        self.db.refresh(assistant_msg)
        return TurnResult(student_msg, assistant_msg, blocked, level)
