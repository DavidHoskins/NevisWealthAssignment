import itertools
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

from app.bootstrap.versioned import RESOURCES, VersionedResource

MAPPING_FILE = re.compile(r"(?P<name>[a-z0-9-]+)\.v(?P<version>[1-9][0-9]*)\.json")
APP_AUTO_CREATE_FORM = re.compile(r"(?:-[a-z0-9][a-z0-9-]*\*,)*\+\*")


@dataclass(frozen=True)
class IndexMapping(VersionedResource):
    folder: ClassVar[str] = "mappings"

    @property
    def alias(self) -> str:
        return self.name

    @property
    def index(self) -> str:
        return f"{self.name}-v{self.version}"

    def definition(self) -> dict[str, Any]:
        return self.template() | {"aliases": {self.alias: {}}}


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
