import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from app.config import Settings
from app.search.queries import document_query
from scripts.evaluation.report import DATA, labelled_pairs, tune

PAUSE_SECONDS = 15
ATTEMPTS = 3
RAW_K = 200
WARM_QUERY = "address proof"
WARM_RUNS = 10
THRESHOLDS = {
    "minilm": "search_document_min_similarity",
    "bge-m3": "search_document_min_similarity_bge_m3",
}


def pause(phases: dict[str, list[float]], name: str) -> None:
    start = time.time()
    time.sleep(PAUSE_SECONDS)
    phases[name] = [start, time.time()]


def upload(
    api: httpx.Client, client_id: str, document: dict[str, Any], uploads: list[dict[str, Any]]
) -> str | None:
    for attempt in range(1, ATTEMPTS + 1):
        request_id = f"eval-{document['key']}-{attempt}"
        began = time.perf_counter()
        try:
            reply = api.post(
                f"/clients/{client_id}/documents",
                json={"title": document["title"], "content": document["content"]},
                headers={"X-Request-ID": request_id},
            )
            status: int | None = reply.status_code
        except httpx.HTTPError as error:
            status = None
            print(document["key"], "attempt", attempt, "error", type(error).__name__)
        wall = round(time.perf_counter() - began, 3)
        uploads.append(
            {
                "key": document["key"],
                "request_id": request_id,
                "status": status,
                "wall_seconds": wall,
            }
        )
        print(document["key"], "attempt", attempt, "status", status, "wall", wall, flush=True)
        if status == 201:
            return str(reply.json()["id"])
    return None


def raw_cosines(
    opensearch: httpx.Client, query: str, keys_by_id: dict[str, str]
) -> dict[str, float]:
    body = {
        "size": 100,
        "_source": ["id"],
        "query": {
            "nested": {
                "path": "embedding_chunks_vector",
                "score_mode": "max",
                "query": {
                    "neural": {"embedding_chunks_vector.knn": {"query_text": query, "k": RAW_K}}
                },
            }
        },
    }
    answer = opensearch.post("/documents/_search", json=body)
    answer.raise_for_status()
    return {
        keys_by_id[hit["_source"]["id"]]: round(2 * hit["_score"] - 1, 6)
        for hit in answer.json()["hits"]["hits"]
    }


def main(out: Path, limit: int) -> None:
    model = os.environ["EMBEDDING_MODEL"]
    uses_expansion = os.environ["DOCUMENT_USES_EXPANSION"].strip().lower() == "true"
    dataset = json.loads((DATA / "documents.json").read_text())
    documents = dataset["documents"][:limit] if limit else dataset["documents"]
    queries = json.loads((DATA / "queries.json").read_text())["queries"]
    threshold = float(Settings.model_fields[THRESHOLDS[model]].default)
    api = httpx.Client(
        base_url=os.environ["EVAL_API_URL"],
        headers={"X-API-Key": os.environ["EVAL_API_KEY"]},
        timeout=300,
    )
    opensearch = httpx.Client(base_url=os.environ["OPENSEARCH_URL"], timeout=60)
    phases: dict[str, list[float]] = {}
    pause(phases, "idle")

    created = api.post("/clients", json=dataset["client"])
    created.raise_for_status()
    client_id = created.json()["id"]
    uploads: list[dict[str, Any]] = []
    ids: dict[str, str] = {}
    start = time.time()
    for document in documents:
        document_id = upload(api, client_id, document, uploads)
        if document_id is not None:
            ids[document["key"]] = document_id
    phases["ingest"] = [start, time.time()]
    pause(phases, "after_ingest")

    opensearch.post("/documents/_refresh").raise_for_status()
    index = sorted(opensearch.get("/_alias/documents").json())
    stored: dict[str, dict[str, Any]] = {}
    for key, document_id in ids.items():
        found = opensearch.get(
            f"/documents/_doc/{document_id}",
            params={"_source_includes": "uses,embedding_chunks,embedding_chunks_vector"},
        ).json()["_source"]
        stored[key] = {
            "uses": found.get("uses"),
            "chunks": len(found["embedding_chunks"]),
            "dimension": len(found["embedding_chunks_vector"][0]["knn"]),
        }
    keys_by_id = {document_id: key for key, document_id in ids.items()}
    cosines = {
        query["query"]: raw_cosines(opensearch, query["query"], keys_by_id) for query in queries
    }
    tuned = tune(labelled_pairs(queries, cosines, list(ids)))

    start = time.time()
    search_default: dict[str, list[str]] = {}
    clients_returned: dict[str, int] = {}
    for query in queries:
        answer = api.get("/search", params={"q": query["query"]})
        answer.raise_for_status()
        results = answer.json()
        search_default[query["query"]] = [
            keys_by_id[result["document"]["id"]]
            for result in results
            if result["type"] == "document"
        ]
        clients_returned[query["query"]] = sum(result["type"] == "client" for result in results)
    api.get("/search", params={"q": WARM_QUERY}).raise_for_status()
    warm: list[float] = []
    for _ in range(WARM_RUNS):
        began = time.perf_counter()
        api.get("/search", params={"q": WARM_QUERY}).raise_for_status()
        warm.append(round((time.perf_counter() - began) * 1000, 1))
    search_tuned: dict[str, list[str]] = {}
    for query in queries:
        answer = opensearch.post(
            "/documents/_search", json=document_query(query["query"], 10, tuned.threshold)
        )
        answer.raise_for_status()
        search_tuned[query["query"]] = [
            keys_by_id[hit["_source"]["id"]] for hit in answer.json()["hits"]["hits"]
        ]
    time.sleep(5)
    phases["search"] = [start, time.time()]

    result = {
        "embedding_model": model,
        "uses_expansion": uses_expansion,
        "default_threshold": threshold,
        "index": index,
        "phases": phases,
        "uploads": uploads,
        "stored": stored,
        "cosines": cosines,
        "tuned": {"threshold": tuned.threshold, "errors": tuned.errors, "margin": tuned.margin},
        "search_default": search_default,
        "clients_returned": clients_returned,
        "search_tuned": search_tuned,
        "warm_search_ms": warm,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
    print("index", index, "uploaded", len(ids), "of", len(documents))
    print("default threshold", threshold, "tuned", tuned)
    print("warm /search ms", warm, "median", statistics.median(warm))
    if len(ids) < len(documents):
        sys.exit(1)


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 0)
