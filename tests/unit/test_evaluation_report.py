import pytest

from scripts.evaluation.report import (
    Gap,
    Pair,
    Tuned,
    errors_at,
    gap,
    labelled_pairs,
    memory_mib,
    per_query_gaps,
    percentile,
    tune,
    upload_timings,
)

QUERIES = [
    {"query": "bill", "relevant": {"a": "why"}, "ambiguous": {"c": "why"}},
    {"query": "nothing", "relevant": {}, "ambiguous": {}},
]
COSINES = {
    "bill": {"a": 0.6, "b": 0.2, "c": 0.5},
    "nothing": {"a": 0.3, "b": 0.1},
}


def pairs() -> list[Pair]:
    return labelled_pairs(QUERIES, COSINES, ["a", "b", "c"])


def test_every_pair_is_labelled_irrelevant_by_default_and_missing_cosines_are_minus_one() -> None:
    assert pairs() == [
        Pair("bill", "a", "relevant", 0.6),
        Pair("bill", "b", "irrelevant", 0.2),
        Pair("bill", "c", "ambiguous", 0.5),
        Pair("nothing", "a", "irrelevant", 0.3),
        Pair("nothing", "b", "irrelevant", 0.1),
        Pair("nothing", "c", "irrelevant", -1.0),
    ]


def test_pairs_can_be_limited_to_some_documents() -> None:
    assert [(p.query, p.key) for p in labelled_pairs(QUERIES, COSINES, ["b"])] == [
        ("bill", "b"),
        ("nothing", "b"),
    ]


def test_errors_count_relevant_below_and_irrelevant_at_or_above_and_skip_ambiguous() -> None:
    assert errors_at(pairs(), 0.3) == [Pair("nothing", "a", "irrelevant", 0.3)]
    assert errors_at(pairs(), 0.65) == [Pair("bill", "a", "relevant", 0.6)]
    assert errors_at(pairs(), 0.31) == []


def test_gap_is_lowest_relevant_minus_highest_irrelevant() -> None:
    assert gap(pairs()) == Gap(0.6, 0.3, 0.3)


def test_gap_without_relevant_pairs_has_no_value() -> None:
    assert gap(labelled_pairs(QUERIES, COSINES, ["b"])) == Gap(None, 0.2, None)


def test_per_query_gaps_cover_queries_with_relevant_pairs_only() -> None:
    assert per_query_gaps(pairs()) == {"bill": Gap(0.6, 0.2, 0.4)}


def test_tune_takes_the_midpoint_of_the_widest_interval_with_fewest_errors() -> None:
    assert tune(pairs()) == Tuned(0.45, 0, 0.15)


def test_tune_prefers_the_widest_of_several_best_intervals() -> None:
    overlapping = [
        Pair("q", "a", "relevant", 0.5),
        Pair("q", "b", "irrelevant", 0.6),
        Pair("q", "c", "relevant", 0.9),
        Pair("q", "d", "irrelevant", 0.0),
    ]
    assert tune(overlapping) == Tuned(0.25, 1, 0.25)


def test_tune_with_only_irrelevant_pairs_puts_the_threshold_above_them() -> None:
    assert tune([Pair("q", "a", "irrelevant", 0.4)]) == Tuned(0.7, 0, 0.3)


def test_percentile_is_nearest_rank() -> None:
    values = [float(v) for v in range(1, 11)]
    assert percentile(values, 50) == 5.0
    assert percentile(values, 90) == 9.0
    assert percentile(values, 100) == 10.0
    assert percentile([3.0], 90) == 3.0


@pytest.mark.parametrize(
    ("usage", "mib"),
    [("432.5MiB", 432.5), ("2.993GiB", 2.993 * 1024), ("512KiB", 0.5), ("1048576B", 1.0)],
)
def test_memory_mib_reads_docker_stats_units(usage: str, mib: float) -> None:
    assert memory_mib(usage) == pytest.approx(mib)


def test_upload_timings_come_from_the_api_log_by_request_id() -> None:
    log = "\n".join(
        [
            "not json",
            '{"request_id": "eval-0001", "event": "Document created", "summary_seconds": 2.5,'
            ' "uses_seconds": 0.4, "save_seconds": 0.1}',
            '{"request_id": "eval-0001", "event": "Request handled", "duration_ms": 3100.0}',
            '{"request_id": "other", "event": "Document created", "summary_seconds": 9}',
        ]
    )
    assert upload_timings(log) == {
        "eval-0001": {"summary_seconds": 2.5, "uses_seconds": 0.4, "save_seconds": 0.1}
    }
