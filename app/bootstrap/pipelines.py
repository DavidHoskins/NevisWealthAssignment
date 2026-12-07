import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

RESOURCES = Path(__file__).parent / "resources" / "pipelines"


@dataclass(frozen=True)
class Pipeline:
    name: str
    kind: str
    api: str
    processors: str
    processor: str
    field: str
    version: int = 1

    @property
    def label(self) -> str:
        return f"{self.kind} pipeline {self.name}"

    @property
    def path(self) -> str:
        return f"{self.api}/pipeline/{self.name}"

    @property
    def file(self) -> Path:
        return RESOURCES / f"{self.name}.v{self.version}.json"

    def template(self) -> dict[str, Any]:
        template: dict[str, Any] = json.loads(self.file.read_text(encoding="utf-8"))
        return template

    def definition(self, model_id: str) -> dict[str, Any]:
        body = self.template()
        for entry in body[self.processors]:
            if self.processor in entry:
                entry[self.processor][self.field] = model_id
        return body

    def model_ids(self, body: dict[str, Any]) -> list[str]:
        return [
            entry[self.processor][self.field]
            for entry in body.get(self.processors, [])
            if self.processor in entry
        ]


INGEST_PIPELINE = Pipeline(
    "documents-ingest", "ingest", "_ingest", "processors", "text_embedding", "model_id"
)
SEARCH_PIPELINE = Pipeline(
    "documents-hybrid",
    "search",
    "_search",
    "request_processors",
    "neural_query_enricher",
    "default_model_id",
)
