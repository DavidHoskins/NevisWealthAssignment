import pytest

from app.search.rrf import merge

CLIENTS = ["c1", "c2", "c3"]
DOCUMENTS = ["d1", "d2", "d3"]


def test_the_lists_alternate_with_ties_going_to_the_client() -> None:
    assert merge(CLIENTS, DOCUMENTS, k=60, limit=20) == ["c1", "d1", "c2", "d2", "c3", "d3"]


def test_a_longer_list_continues_after_the_shorter_one_ends() -> None:
    assert merge(["c1"], DOCUMENTS, k=60, limit=20) == ["c1", "d1", "d2", "d3"]
    assert merge(CLIENTS, ["d1"], k=60, limit=20) == ["c1", "d1", "c2", "c3"]


@pytest.mark.parametrize(
    ("clients", "documents", "expected"),
    [
        ([], DOCUMENTS, DOCUMENTS),
        (CLIENTS, [], CLIENTS),
        ([], [], []),
    ],
)
def test_an_empty_list_leaves_the_other_in_order(
    clients: list[str], documents: list[str], expected: list[str]
) -> None:
    assert merge(clients, documents, k=60, limit=20) == expected


@pytest.mark.parametrize(("limit", "expected"), [(1, ["c1"]), (3, ["c1", "d1", "c2"])])
def test_the_result_is_cut_at_the_limit(limit: int, expected: list[str]) -> None:
    assert merge(CLIENTS, DOCUMENTS, k=60, limit=limit) == expected


def test_the_order_does_not_depend_on_k() -> None:
    assert merge(CLIENTS, DOCUMENTS, k=1, limit=20) == merge(CLIENTS, DOCUMENTS, k=1000, limit=20)
