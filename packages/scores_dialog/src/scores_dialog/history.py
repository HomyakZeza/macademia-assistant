from abc import ABC, abstractmethod
from typing import Any

class HistoryStore(ABC):

    @abstractmethod
    async def load(self, conversation_key: str) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    async def save(self, conversation_key: str, messages: list[dict[str, Any]]) -> None:
        ...

    @abstractmethod
    async def clear(self, conversation_key: str) -> None:
        ...