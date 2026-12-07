import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

RESOURCES = Path(__file__).parent / "resources"


@dataclass(frozen=True)
class VersionedResource:
    folder: ClassVar[str]
    name: str
    version: int

    @property
    def file(self) -> Path:
        return RESOURCES / self.folder / f"{self.name}.v{self.version}.json"

    def template(self) -> dict[str, Any]:
        template: dict[str, Any] = json.loads(self.file.read_text(encoding="utf-8"))
        return template
