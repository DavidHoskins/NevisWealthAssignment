from typing import Protocol


class Summarizer(Protocol):
    async def summarise(self, title: str, content: str) -> str: ...
