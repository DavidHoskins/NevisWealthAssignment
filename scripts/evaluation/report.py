import json
import math
import re
import statistics
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any, Literal

Label = Literal["relevant", "irrelevant", "ambiguous"]
MISSING = -1.0
DATA = Path("data/evaluation")
UNITS = {"B": 1 / 1024**2, "KiB": 1 / 1024, "MiB": 1.0, "GiB": 1024.0}
TIMING_FIELDS = ("summary_seconds", "uses_seconds", "save_seconds")
PHASES = ("idle", "after_ingest", "search")
CONTAINERS = ("ollama-1", "opensearch-1")


@dataclass(frozen=True)
class Pair:
    query: str
    key: str
    label: Label
    cosine: float


@dataclass(frozen=True)
class Gap:
    lowest_relevant: float | None
    highest_irrelevant: float | None
    gap: float | None


@dataclass(frozen=True)
class Tuned:
    threshold: float
    errors: int
    margin: float


def label_of(query: dict[str, Any], key: str) -> Label:
    if key in query["relevant"]:
        return "relevant"
    if key in query["ambiguous"]:
        return "ambiguous"
    return "irrelevant"


def labelled_pairs(
    queries: Sequence[dict[str, Any]], cosines: dict[str, dict[str, float]], keys: Iterable[str]
) -> list[Pair]:
    wanted = list(keys)
    return [
        Pair(
            query["query"],
            key,
            label_of(query, key),
            cosines.get(query["query"], {}).get(key, MISSING),
        )
        for query in queries
        for key in wanted
    ]


def is_wrong(pair: Pair, threshold: float) -> bool:
    if pair.label == "relevant":
        return pair.cosine < threshold
    if pair.label == "irrelevant":
        return pair.cosine >= threshold
    return False


def errors_at(pairs: Iterable[Pair], threshold: float) -> list[Pair]:
    return [pair for pair in pairs if is_wrong(pair, threshold)]


def gap(pairs: Iterable[Pair]) -> Gap:
    listed = list(pairs)
    relevant = [pair.cosine for pair in listed if pair.label == "relevant"]
    irrelevant = [pair.cosine for pair in listed if pair.label == "irrelevant"]
    lowest = min(relevant) if relevant else None
    highest = max(irrelevant) if irrelevant else None
    if lowest is None or highest is None:
        return Gap(lowest, highest, None)
    return Gap(lowest, highest, round(lowest - highest, 4))


def per_query_gaps(pairs: Iterable[Pair]) -> dict[str, Gap]:
    by_query: dict[str, list[Pair]] = {}
    for pair in pairs:
        by_query.setdefault(pair.query, []).append(pair)
    return {
        query: gap(found)
        for query, found in by_query.items()
        if any(pair.label == "relevant" for pair in found)
    }


def tune(pairs: Iterable[Pair]) -> Tuned:
    judged = [pair for pair in pairs if pair.label != "ambiguous"]
    bounds = sorted({-1.0, 1.0, *(pair.cosine for pair in judged)})
    runs: list[tuple[float, float, int]] = []
    for low, high in pairwise(bounds):
        errors = len(errors_at(judged, high))
        if runs and runs[-1][2] == errors:
            runs[-1] = (runs[-1][0], high, errors)
        else:
            runs.append((low, high, errors))
    fewest = min(errors for _, _, errors in runs)
    low, high, _ = max((run for run in runs if run[2] == fewest), key=lambda run: run[1] - run[0])
    return Tuned(round((low + high) / 2, 4), fewest, round((high - low) / 2, 4))


def percentile(values: Sequence[float], percent: float) -> float:
    ordered = sorted(values)
    return ordered[max(1, math.ceil(percent / 100 * len(ordered))) - 1]


def memory_mib(usage: str) -> float:
    found = re.fullmatch(r"([0-9.]+)\s*(KiB|MiB|GiB|B)", usage.strip())
    if found is None:
        raise ValueError(f"not a docker stats memory figure: {usage!r}")
    return float(found[1]) * UNITS[found[2]]


def upload_timings(log: str) -> dict[str, dict[str, float | None]]:
    timings: dict[str, dict[str, float | None]] = {}
    for line in log.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        request_id = str(record.get("request_id") or "")
        if record.get("event") == "Document created" and request_id.startswith("eval-"):
            timings[request_id] = {name: record.get(name) for name in TIMING_FIELDS}
    return timings


def fmt(value: float | None, places: int = 4) -> str:
    return "-" if value is None else f"{value:.{places}f}"


def spread(values: Sequence[float], places: int = 2) -> str:
    if not values:
        return "-"
    return " / ".join(
        fmt(value, places)
        for value in (statistics.median(values), percentile(values, 90), max(values))
    )


def load_run(folder: Path) -> dict[str, Any]:
    run: dict[str, Any] = json.loads((folder / "run.json").read_text())
    log = folder / "api.log"
    run["timings"] = upload_timings(log.read_text()) if log.exists() else {}
    samples: list[tuple[float, str, float]] = []
    memory = folder / "memory.tsv"
    if memory.exists():
        for line in memory.read_text().splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) == 3 and parts[2]:
                samples.append((float(parts[0]), parts[1], memory_mib(parts[2])))
    run["samples"] = samples
    run["name"] = folder.name
    return run


def memory_in(run: dict[str, Any], phase: str, container: str) -> str:
    start, end = run["phases"][phase]
    values = [
        mib for when, name, mib in run["samples"] if name == container and start <= when <= end
    ]
    if not values:
        return "-"
    return f"{values[-1]:.0f} ({max(values):.0f})"


def analyse(
    run: dict[str, Any], queries: list[dict[str, Any]], documents: list[dict[str, Any]]
) -> dict[str, Any]:
    uploaded = [document for document in documents if document["key"] in run["stored"]]
    keys = [document["key"] for document in uploaded]
    old = [document["key"] for document in uploaded if document["set"] == "0022"]
    new = [document["key"] for document in uploaded if document["set"] == "new"]
    cosines = run["cosines"]
    everything = labelled_pairs(queries, cosines, keys)
    brief = {query["query"] for query in queries if query["kind"] == "brief"}
    default_errors = errors_at(everything, run["default_threshold"])
    on_old = tune(labelled_pairs(queries, cosines, old))
    new_pairs = labelled_pairs(queries, cosines, new)
    timings = [run["timings"].get(upload["request_id"], {}) for upload in run["uploads"]]
    return {
        "pairs": everything,
        "judged": sum(pair.label != "ambiguous" for pair in everything),
        "default_errors": default_errors,
        "brief_errors": [pair for pair in default_errors if pair.query in brief],
        "gap": gap(everything),
        "query_gaps": per_query_gaps(everything),
        "tuned": tune(everything),
        "on_old": on_old,
        "transfer_errors": errors_at(new_pairs, on_old.threshold),
        "new_judged": sum(pair.label != "ambiguous" for pair in new_pairs),
        "wall": [upload["wall_seconds"] for upload in run["uploads"] if upload["status"] == 201],
        "timing": {
            name: [t[name] for t in timings if t.get(name) is not None] for name in TIMING_FIELDS
        },
    }


def describe(pairs: Iterable[Pair], titles: dict[str, str]) -> str:
    listed = [f"{p.query} -> {p.key} {titles[p.key]} ({p.label}, {p.cosine:.4f})" for p in pairs]
    return "; ".join(listed) if listed else "none"


def report(folder: Path) -> str:
    queries: list[dict[str, Any]] = json.loads((DATA / "queries.json").read_text())["queries"]
    documents: list[dict[str, Any]] = json.loads((DATA / "documents.json").read_text())["documents"]
    titles = {document["key"]: document["title"] for document in documents}
    runs = [load_run(path.parent) for path in sorted(folder.glob("*/run.json"))]
    results = [analyse(run, queries, documents) for run in runs]
    lines = ["## Quality", ""]
    lines.append(
        "| Run | Default T | Errors at T (of judged) | Brief-example errors | Gap (lowest rel"
        " - highest irr) | Tuned T, errors, margin | Tuned on 0022's five -> errors on new |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for run, result in zip(runs, results, strict=True):
        found_gap: Gap = result["gap"]
        tuned: Tuned = result["tuned"]
        on_old: Tuned = result["on_old"]
        lines.append(
            f"| {run['name']} | {run['default_threshold']} | {len(result['default_errors'])}"
            f" of {result['judged']} | {len(result['brief_errors'])} |"
            f" {fmt(found_gap.lowest_relevant)} - {fmt(found_gap.highest_irrelevant)} ="
            f" {fmt(found_gap.gap)} | {tuned.threshold}, {tuned.errors}, {tuned.margin} |"
            f" {on_old.threshold} ({on_old.errors} on 0022's) -> {len(result['transfer_errors'])}"
            f" of {result['new_judged']} |"
        )
    lines += ["", "## Latency", ""]
    lines.append(
        "| Run | Uploads ok | Upload wall s (median / p90 / max) | summary_seconds | uses_seconds"
        " | save_seconds | Warm /search ms (median of 10) |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for run, result in zip(runs, results, strict=True):
        timing = result["timing"]
        lines.append(
            f"| {run['name']} | {len(result['wall'])} of {len(run['uploads'])} |"
            f" {spread(result['wall'])} | {spread(timing['summary_seconds'])} |"
            f" {spread(timing['uses_seconds'])} | {spread(timing['save_seconds'], 3)} |"
            f" {statistics.median(run['warm_search_ms']):.1f} |"
        )
    lines += ["", "## Memory (MiB, docker stats: last in phase (peak in phase))", ""]
    header = " | ".join(f"{c} {p}" for c in CONTAINERS for p in PHASES)
    lines.append(f"| Run | {header} |")
    lines.append("|---" * (1 + len(CONTAINERS) * len(PHASES)) + "|")
    for run in runs:
        row = " | ".join(memory_in(run, p, c) for c in CONTAINERS for p in PHASES)
        lines.append(f"| {run['name']} | {row} |")
    lines += ["", "## Gap per query (lowest relevant - highest irrelevant)", ""]
    lines.append("| Query | " + " | ".join(run["name"] for run in runs) + " |")
    lines.append("|---" * (1 + len(runs)) + "|")
    for query in queries:
        if not query["relevant"]:
            continue
        cells = [fmt(result["query_gaps"][query["query"]].gap) for result in results]
        lines.append(f"| {query['query']} | " + " | ".join(cells) + " |")
    checked = [query["query"] for query in queries if query["kind"] in ("brief", "negative")]
    for label, field in (
        ("default threshold, GET /search", "search_default"),
        ("tuned threshold, the app's document query", "search_tuned"),
    ):
        lines += ["", f"## Documents returned at the {label}", ""]
        lines.append("| Query | " + " | ".join(run["name"] for run in runs) + " |")
        lines.append("|---" * (1 + len(runs)) + "|")
        for query in checked:
            cells = [" ".join(run[field][query]) or "none" for run in runs]
            lines.append(f"| {query} | " + " | ".join(cells) + " |")
    lines += ["", "## Errors", ""]
    for run, result in zip(runs, results, strict=True):
        tuned = result["tuned"]
        lines.append(
            f"- **{run['name']}** at {run['default_threshold']}: "
            + describe(result["default_errors"], titles)
        )
        lines.append(
            f"  - at the tuned {tuned.threshold}: "
            + describe(errors_at(result["pairs"], tuned.threshold), titles)
        )
        lines.append(
            f"  - new 20 at 0022's tuned {result['on_old'].threshold}: "
            + describe(result["transfer_errors"], titles)
        )
    uses_runs = [run for run in runs if run["uses_expansion"]]
    if uses_runs:
        lines += ["", "## Stored uses lines", ""]
        lines.append("| Document | " + " | ".join(run["name"] for run in uses_runs) + " |")
        lines.append("|---" * (1 + len(uses_runs)) + "|")
        for document in documents:
            cells = [str(run["stored"].get(document["key"], {}).get("uses")) for run in uses_runs]
            lines.append(f"| {document['key']} {document['title']} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(Path(sys.argv[1])))
