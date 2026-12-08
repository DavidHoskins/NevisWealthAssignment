import logging
from typing import Any

from app.bootstrap.context import StartupContext
from app.bootstrap.indices import IndexMapping, mappings_for
from app.bootstrap.runner import StartupCheckError, request

logger = logging.getLogger(__name__)

NO_MIGRATIONS = (
    "There are no migrations yet (design 1.2): in development, run make clean, "
    "which deletes all data."
)


async def ensure_index(context: StartupContext, mapping: IndexMapping) -> None:
    indices = context.opensearch.indices
    alias, index, version = mapping.alias, mapping.index, mapping.version

    async def read() -> Any:
        return await request(f"read the alias {alias}", indices.get(index=alias), missing_ok=True)

    found = await read()
    if found is not None and len(found) == 1:
        [other] = found
        if other in mapping.other_profile_indices() and alias in found[other]["aliases"]:
            await move_alias(context, mapping, other)
            found = await read()
    if found is None:
        created = await request(
            f"create index {index}",
            indices.create(index=index, body=mapping.definition()),
            exists_ok=True,
        )
        if created is not None:
            logger.info(
                "Created index %s with alias %s at schema version %d", index, alias, version
            )
            return
        logger.info("Index %s already exists (another start created it); reading it again", index)
        found = await read()
        if found is None:
            raise StartupCheckError(
                f"Index {index} exists without its alias {alias}. Add the alias with "
                "POST _aliases, or in development run make clean, which deletes all data."
            )
    if list(found) != [index] or alias not in found[index]["aliases"]:
        raise StartupCheckError(
            f"{alias} resolves to {', '.join(found)}, expected the alias {alias} on {index} "
            f"alone (schema version {version}). {NO_MIGRATIONS}"
        )
    schema_version = found[index]["mappings"].get("_meta", {}).get("schema_version")
    if schema_version != version:
        at = "no schema version" if schema_version is None else f"schema version {schema_version}"
        raise StartupCheckError(f"Index {index} is at {at}, expected {version}. {NO_MIGRATIONS}")
    logger.info("Found index %s behind alias %s at schema version %d", index, alias, version)


async def move_alias(context: StartupContext, mapping: IndexMapping, other: str) -> None:
    indices = context.opensearch.indices
    alias, index = mapping.alias, mapping.index
    created = await request(
        f"create index {index}",
        indices.create(index=index, body=mapping.definition(with_alias=False)),
        exists_ok=True,
    )
    if created is not None:
        logger.info("Created index %s at schema version %d", index, mapping.version)
    await request(
        f"move the alias {alias}",
        indices.update_aliases(
            body={
                "actions": [
                    {"remove": {"index": other, "alias": alias}},
                    {"add": {"index": index, "alias": alias}},
                ]
            }
        ),
    )
    logger.info("Moved alias %s from %s to %s", alias, other, index)


async def ensure_indices(context: StartupContext) -> None:
    for mapping in mappings_for(context.settings.embedding_profile):
        await ensure_index(context, mapping)
