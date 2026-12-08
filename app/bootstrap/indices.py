import itertools
import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, ClassVar

from app.bootstrap.embedding import PROFILES, EmbeddingProfile
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE
from app.bootstrap.versioned import RESOURCES, VersionedResource

MAPPING_FILE = re.compile(r"(?P<name>[a-z0-9-]+)\.v(?P<version>[1-9][0-9]*)\.json")
APP_AUTO_CREATE_FORM = re.compile(r"(?:-[a-z0-9][a-z0-9-]*\*,)*\+\*")
EMBEDDED_ALIAS = "documents"


@dataclass(frozen=True)
class IndexMapping(VersionedResource):
    folder: ClassVar[str] = "mappings"
    profile: EmbeddingProfile | None = None

    @property
    def alias(self) -> str:
        return self.name

    @property
    def index(self) -> str:
        suffix = self.profile.suffix if self.profile else ""
        return f"{self.name}{suffix}-v{self.version}"

    def definition(self, *, with_alias: bool = True) -> dict[str, Any]:
        body = self.template()
        if self.profile is not None:
            index = body["settings"]["index"]
            index["default_pipeline"] = INGEST_PIPELINE.for_profile(self.profile).id
            index["search"]["default_pipeline"] = SEARCH_PIPELINE.for_profile(self.profile).id
            set_vector_dimension(body["mappings"]["properties"], self.profile.dimension)
        return (body | {"aliases": {self.alias: {}}}) if with_alias else body

    def other_profile_indices(self) -> tuple[str, ...]:
        if self.profile is None:
            return ()
        return tuple(
            replace(self, profile=profile).index
            for profile in PROFILES.values()
            if profile != self.profile
        )


def set_vector_dimension(properties: dict[str, Any], dimension: int) -> None:
    for field in properties.values():
        if field.get("type") == "knn_vector":
            field["dimension"] = dimension
        set_vector_dimension(field.get("properties", {}), dimension)


def find_mappings(folder: Path) -> tuple[IndexMapping, ...]:
    files = sorted(
        (match["name"], int(match["version"]), path.name)
        for path in folder.iterdir()
        if (match := MAPPING_FILE.fullmatch(path.name))
    )
    for name, group in itertools.groupby(files, key=lambda found: found[0]):
        names = [file for _, _, file in group]
        if len(names) > 1:
            raise ValueError(
                f"Found {len(names)} mapping files for the alias {name}: {', '.join(names)}. "
                "Keep one: there are no migrations yet (design 1.2), so a mapping change "
                "renames the file to the next version and, in development, needs make clean."
            )
    return tuple(IndexMapping(name, version) for name, version, _ in files)


def auto_create_index_value(mappings: Iterable[IndexMapping]) -> str:
    return ",".join([*(f"-{mapping.alias}*" for mapping in mappings), "+*"])


MAPPINGS = find_mappings(RESOURCES / IndexMapping.folder)


def mappings_for(profile: EmbeddingProfile) -> tuple[IndexMapping, ...]:
    return tuple(
        replace(mapping, profile=profile) if mapping.alias == EMBEDDED_ALIAS else mapping
        for mapping in MAPPINGS
    )
