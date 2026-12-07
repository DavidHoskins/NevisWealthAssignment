from typing import Any

import pytest

from app.bootstrap.ollama import describe, is_listed, listed_names

LAYER = "pulling 183715c43589"
TOTAL = 986048512


def tags(*names: str) -> dict[str, Any]:
    return {
        "models": [
            {
                "name": name,
                "model": name,
                "modified_at": "2026-12-06T15:10:02.143Z",
                "size": TOTAL,
                "digest": "65ec06548149f7a1a5c3e1c6c1c2a3b4d5e6f708192a3b4c5d6e7f8091a2b3c4",
                "details": {"format": "gguf", "family": "qwen2"},
            }
            for name in names
        ]
    }


def test_listed_names_reads_the_name_of_each_model() -> None:
    assert listed_names(tags("qwen2.5:1.5b", "all-minilm:latest")) == {
        "qwen2.5:1.5b",
        "all-minilm:latest",
    }
    assert listed_names({"models": []}) == set()


@pytest.mark.parametrize(
    ("model", "names", "expected"),
    [
        ("qwen2.5:1.5b", {"qwen2.5:1.5b"}, True),
        ("qwen2.5:1.5b", {"qwen2.5:0.5b"}, False),
        ("llama3.2", {"llama3.2:latest"}, True),
        ("llama3.2:3b", {"llama3.2:latest"}, False),
        ("localhost:5000/team/model", {"localhost:5000/team/model:latest"}, True),
    ],
)
def test_is_listed(model: str, names: set[str], expected: bool) -> None:
    assert is_listed(model, names) is expected


def test_describe_gives_megabytes_and_percent_for_a_layer() -> None:
    progress = {"status": LAYER, "digest": "sha256:1837", "total": TOTAL, "completed": TOTAL // 2}

    assert describe(progress) == "pulling 183715c43589: 493 of 986 MB (50%)"


def test_describe_gives_the_status_alone_without_progress() -> None:
    assert describe({"status": "pulling manifest"}) == "pulling manifest"
    assert describe({"status": LAYER, "digest": "sha256:1837", "total": TOTAL}) == LAYER
