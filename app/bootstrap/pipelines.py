import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

RESOURCES = Path(__file__).parent / "resources" / "pipelines"


@dataclass(frozen=True)
class Pipeline:
    name: str
    kind: str
    processors: str
    processor: str
    field: str
    version: int = 1

    @property
    def label(self) -> str:
        return f"{self.kind} pipeline {self.name}"

    @property
    def path(self) -> str:
        return f"_{self.kind}/pipeline/{self.name}"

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
    name="documents-ingest",
    kind="ingest",
    processors="processors",
    processor="text_embedding",
    field="model_id",
)
SEARCH_PIPELINE = Pipeline(
    name="documents-hybrid",
    kind="search",
    processors="request_processors",
    processor="neural_query_enricher",
    field="default_model_id",
)
