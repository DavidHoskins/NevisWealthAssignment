from dataclasses import dataclass, replace
from typing import Any, ClassVar

from app.bootstrap.embedding import EmbeddingProfile
from app.bootstrap.versioned import VersionedResource


@dataclass(frozen=True)
class Pipeline(VersionedResource):
    folder: ClassVar[str] = "pipelines"
    kind: str
    processors: str
    processor: str
    field: str
    suffix: str = ""

    @property
    def id(self) -> str:
        return f"{self.name}{self.suffix}"

    @property
    def label(self) -> str:
        return f"{self.kind} pipeline {self.id}"

    @property
    def path(self) -> str:
        return f"_{self.kind}/pipeline/{self.id}"

    def for_profile(self, profile: EmbeddingProfile) -> "Pipeline":
        return replace(self, suffix=profile.suffix)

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
    version=2,
    kind="ingest",
    processors="processors",
    processor="text_embedding",
    field="model_id",
)
SEARCH_PIPELINE = Pipeline(
    name="documents-hybrid",
    version=1,
    kind="search",
    processors="request_processors",
    processor="neural_query_enricher",
    field="default_model_id",
)
