from typing import Any

TAGS_PATH = "/api/tags"
PULL_PATH = "/api/pull"
EMBEDDINGS_PATH = "/v1/embeddings"
PULL_SUCCESS = "success"
MEGABYTE = 1_000_000


def listed_names(tags: dict[str, Any]) -> set[str]:
    return {str(model["name"]) for model in tags.get("models", [])}


def is_listed(model: str, names: set[str]) -> bool:
    untagged = ":" not in model.rpartition("/")[2]
    return model in names or (untagged and f"{model}:latest" in names)


def describe(progress: dict[str, Any]) -> str:
    status = str(progress.get("status", ""))
    total, completed = progress.get("total"), progress.get("completed")
    if not total or completed is None:
        return status
    return (
        f"{status}: {completed / MEGABYTE:.0f} of {total / MEGABYTE:.0f} MB "
        f"({completed / total:.0%})"
    )
