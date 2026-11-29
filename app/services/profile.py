"""Learner profile: derive signals from the prompt history, keep versions + evidence."""

import json
import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.labels import plural_en
from app.core.log import get_logger
from app.llm.base import LLMError, LLMMessage, LLMProvider
from app.models import (
    ChatSession,
    LearnerProfile,
    Message,
    ProfileEvidence,
    ProfileVersion,
)

logger = get_logger("profile")

_GUESSING = (
    r"just tell me",
    r"give me the answer",
    r"do it for me",
    r"solve it for me",
    r"send me the solution",
    r"show me the solution",
    r"write the code",
    r"give me the code",
)

_REASONING = (
    r"i think",
    r"i tried",
    r"i attempted",
    r"i checked",
    r"i tested",
    r"i got",
    r"because",
    r"my approach",
)

_STRUGGLE = (
    r"i don't understand",
    r"i do not understand",
    r"i'm stuck",
    r"i am stuck",
    r"doesn't work",
    r"does not work",
    r"error",
    r"confused",
)


@dataclass
class Signals:
    message_ids: list[int] = field(default_factory=list)
    guessing: list[int] = field(default_factory=list)
    reasoning: list[int] = field(default_factory=list)
    struggle: list[int] = field(default_factory=list)

    @property
    def autonomy(self) -> float:
        total = len(self.guessing) + len(self.reasoning) or 1
        return round(len(self.reasoning) / total, 2)


def _hits(text: str, patterns: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(re.search(p, lowered) for p in patterns)


def collect_signals(messages: list[Message]) -> Signals:
    signals = Signals()
    for msg in messages:
        if msg.role != "student":
            continue
        signals.message_ids.append(msg.id)
        if _hits(msg.content, _GUESSING):
            signals.guessing.append(msg.id)
        if _hits(msg.content, _REASONING):
            signals.reasoning.append(msg.id)
        if _hits(msg.content, _STRUGGLE):
            signals.struggle.append(msg.id)
    return signals


_PROFILE_PROMPT = """You are a pedagogical analyst. From a student's conversation with a \
study assistant, build the learner card. Respond with STRICT valid JSON, no markdown.

Schema:
{"level": "novice|developing|proficient",
 "summary": "2-3 sentences about how this student learns",
 "strengths": ["..."],
 "misconceptions": ["..."],
 "help_style": "how they ask for help: step by step / examples / guessing",
 "evidence": [{"message_id": <int>, "signal": "misconception|strength|help_seeking", "note": "..."}]}

Write in English. Rely only on the conversation, do not invent anything.
"""


@dataclass
class ProfileResult:
    profile: LearnerProfile
    version: ProfileVersion
    evidence_count: int


class ProfileService:
    def __init__(self, db: Session, provider: LLMProvider, settings: Settings) -> None:
        self.db = db
        self.provider = provider
        self.settings = settings

    def _messages(self, student_id: int, limit: int = 120) -> list[Message]:
        session_ids = self.db.scalars(
            select(ChatSession.id).where(ChatSession.student_id == student_id)
        ).all()
        if not session_ids:
            return []
        rows = self.db.scalars(
            select(Message)
            .where(Message.session_id.in_(session_ids))
            .order_by(Message.id.desc())
            .limit(limit)
        ).all()
        return list(reversed(rows))

    @staticmethod
    def _transcript(messages: list[Message]) -> str:
        lines = []
        for msg in messages:
            who = "Student" if msg.role == "student" else "Assistant"
            lines.append(f"[#{msg.id}] {who}: {msg.content[:500]}")
        return "\n".join(lines)

    @staticmethod
    def _parse(raw: str) -> dict:
        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```[a-zA-Z]*\n|```$", "", text).strip()
        try:
            data = json.loads(text)
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def _heuristic(self, signals: Signals, messages: list[Message]) -> dict:
        if signals.autonomy >= 0.6:
            level = "proficient"
        elif signals.autonomy >= 0.25 or signals.reasoning:
            level = "developing"
        else:
            level = "novice"
        misconceptions = [
            m.content[:160] for m in messages if m.id in signals.struggle
        ][:3]
        strengths = [m.content[:160] for m in messages if m.id in signals.reasoning][:3]
        return {
            "level": level,
            "summary": (
                f"Asked {len(signals.message_ids)} "
                f"{plural_en(len(signals.message_ids), 'question', 'questions')}; "
                f"independent attempts - {len(signals.reasoning)}, "
                f"requests for the finished answer - {len(signals.guessing)}."
            ),
            "strengths": strengths or ["Keeps asking clarifying questions"],
            "misconceptions": misconceptions,
            "help_style": (
                "guessing"
                if len(signals.guessing) > len(signals.reasoning)
                else "step-by-step walkthrough"
            ),
            "evidence": [
                {"message_id": mid, "signal": "help_seeking", "note": "asks for the finished answer"}
                for mid in signals.guessing[:3]
            ]
            + [
                {"message_id": mid, "signal": "strength", "note": "shares their own attempt"}
                for mid in signals.reasoning[:3]
            ],
        }

    def build(self, student_id: int, *, force: bool = False) -> ProfileResult | None:
        messages = self._messages(student_id)
        if len(messages) < self.settings.profile_min_messages and not force:
            return None

        signals = collect_signals(messages)
        data = self._heuristic(signals, messages)

        if self.settings.llm_provider.lower() != "mock":
            prompt = [
                LLMMessage("system", _PROFILE_PROMPT),
                LLMMessage("user", self._transcript(messages)),
            ]
            try:
                response = self.provider.chat(
                    prompt,
                    temperature=0.1,
                    max_tokens=self.settings.llm_profile_max_tokens,
                    response_format="json",
                )
            except LLMError as exc:
                logger.warning("profile LLM call failed, using heuristics: %s", exc)
            else:
                parsed = self._parse(response.content)
                if parsed.get("summary"):
                    data.update({k: v for k, v in parsed.items() if v})
                else:
                    logger.warning(
                        "profile: LLM returned no usable JSON (model=%s), using heuristics: %r",
                        response.model,
                        response.content[:200],
                    )

        profile = self.db.scalar(
            select(LearnerProfile).where(LearnerProfile.student_id == student_id)
        )
        if profile is None:
            profile = LearnerProfile(student_id=student_id)
            self.db.add(profile)

        profile.level = data.get("level") or "unknown"
        profile.summary = data.get("summary") or ""
        profile.strengths = data.get("strengths") or []
        profile.misconceptions = data.get("misconceptions") or []
        profile.help_style = (data.get("help_style") or "")[:255] or None
        profile.autonomy = signals.autonomy

        last = self.db.scalar(
            select(ProfileVersion)
            .where(ProfileVersion.student_id == student_id)
            .order_by(ProfileVersion.version.desc())
        )
        version = ProfileVersion(
            student_id=student_id,
            version=(last.version + 1) if last else 1,
            snapshot={
                "level": profile.level,
                "summary": profile.summary,
                "strengths": profile.strengths,
                "misconceptions": profile.misconceptions,
                "help_style": profile.help_style,
                "autonomy": profile.autonomy,
            },
            source_message_count=len(messages),
        )
        self.db.add(version)
        self.db.flush()

        valid_ids = {m.id for m in messages}
        evidence = [
            e
            for e in (data.get("evidence") or [])
            if isinstance(e, dict) and e.get("message_id") in valid_ids
        ]
        for item in evidence:
            self.db.add(
                ProfileEvidence(
                    profile_version_id=version.id,
                    message_id=int(item["message_id"]),
                    signal=str(item.get("signal", "note"))[:64],
                    note=str(item.get("note", ""))[:500],
                )
            )

        self.db.commit()
        self.db.refresh(profile)
        self.db.refresh(version)
        return ProfileResult(profile, version, len(evidence))
