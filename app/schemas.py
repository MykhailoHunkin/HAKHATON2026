from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    guard_verdict: str | None = None
    guard_score: float | None = None
    ladder_level: int | None = None
    created_at: datetime


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    status: str
    hint_level: int
    assignment_id: int | None = None
    started_at: datetime


class SessionCreate(BaseModel):
    student_id: int
    assignment_id: int | None = None
    title: str | None = None


class StudentMessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=8000)


class TutorTurnOut(BaseModel):
    student_message: MessageOut
    assistant_message: MessageOut
    blocked_attempts: int
    hint_level: int


class EvidenceOut(BaseModel):
    message_id: int
    signal: str
    note: str = ""


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    student_id: int
    level: str
    summary: str
    strengths: list | None = None
    misconceptions: list | None = None
    help_style: str | None = None
    autonomy: float
    updated_at: datetime


class FeedbackIn(BaseModel):
    teacher_id: int
    student_id: int
    session_id: int | None = None
    kind: str = "note"
    body: str = Field(min_length=1, max_length=4000)


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    teacher_id: int
    student_id: int
    session_id: int | None
    kind: str
    body: str
    created_at: datetime


class VersionOut(BaseModel):
    sha: str
    app_env: str
    llm_provider: str
    llm_model: str = ""
    llm_configured: bool = False


class ProfileVersionOut(BaseModel):
    student_id: int
    version: int
    source_message_count: int
    created_at: datetime
    level: str | None = None
    summary: str | None = None
    strengths: list | None = None
    misconceptions: list | None = None
    help_style: str | None = None
    autonomy: float | None = None
    evidence: list[EvidenceOut] = []
