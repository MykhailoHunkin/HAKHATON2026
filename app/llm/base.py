from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class LLMMessage:
    role: str
    content: str


@dataclass
class LLMResponse:
    content: str
    model: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    finish_reason: str = ""
    reasoning_tokens: int = 0
    raw: dict = field(default_factory=dict, repr=False)


class LLMProvider(ABC):
    """Chat-completion provider. Swappable: OpenAI-compatible HTTP, mock, local."""

    name: str = "base"

    @abstractmethod
    def chat(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: str | None = None,
    ) -> LLMResponse: ...


class LLMError(RuntimeError):
    pass
