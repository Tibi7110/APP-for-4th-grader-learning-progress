"""Provider interface for future providers and local models."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TypeVar, Generic

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class ProviderResult(Generic[T]):
    value: T | None
    input_tokens: int = 0
    output_tokens: int = 0
    status: str = "ok"


class Provider(ABC):
    @abstractmethod
    def invoke(self, *, instructions: str, context_json: str, schema: type[T],
               settings: dict, content_parts: list[dict] | None = None) -> ProviderResult[T]:
        """Return a strictly validated value or a controlled failure."""


def select_provider(settings: dict) -> Provider | None:
    if settings.get("provider", "openai") == "openai":
        from .openai_provider import OpenAIProvider
        return OpenAIProvider()
    return None
