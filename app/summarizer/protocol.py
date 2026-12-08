from typing import Protocol


class Summarizer(Protocol):
    async def summarise(self, title: str, content: str) -> str: ...

    async def describe_uses(self, title: str, content: str) -> str: ...
