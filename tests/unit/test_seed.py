import json
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from scripts.seed import main

SEED = {
    "clients": [
        {"first_name": "Ann", "last_name": "Lee"},
        {
            "first_name": "Bob",
            "last_name": "Ray",
            "documents": [
                {"title": "Bill", "content": "secret bill text"},
                {"title": "Notes", "content": "secret notes text"},
            ],
        },
    ]
}

Responder = Callable[[httpx.Request], httpx.Response]


def created(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    if request.url.path == "/clients":
        return httpx.Response(201, json={"id": f"id-{body['first_name']}", **body})
    return httpx.Response(201, json={"id": f"doc-{body['title']}", **body})


@pytest.fixture
def seed_file(tmp_path: Path) -> Path:
    path = tmp_path / "seed.json"
    path.write_text(json.dumps(SEED))
    return path


def seed(path: Path, respond: Responder) -> tuple[int, list[httpx.Request]]:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return respond(request)

    code = main(path, "http://api:8000", "first-key, second-key", httpx.MockTransport(handler))
    return code, requests


def test_clients_are_posted_in_file_order_then_documents_to_the_returned_ids(
    seed_file: Path,
) -> None:
    code, requests = seed(seed_file, created)

    assert code == 0
    assert [(r.method, str(r.url)) for r in requests] == [
        ("POST", "http://api:8000/clients"),
        ("POST", "http://api:8000/clients"),
        ("POST", "http://api:8000/clients/id-Bob/documents"),
        ("POST", "http://api:8000/clients/id-Bob/documents"),
    ]
    assert [json.loads(r.content) for r in requests] == [
        {"first_name": "Ann", "last_name": "Lee"},
        {"first_name": "Bob", "last_name": "Ray"},
        {"title": "Bill", "content": "secret bill text"},
        {"title": "Notes", "content": "secret notes text"},
    ]


def test_every_request_carries_the_first_api_key(seed_file: Path) -> None:
    _, requests = seed(seed_file, created)

    assert {r.headers["X-API-Key"] for r in requests} == {"first-key"}


def test_each_created_body_is_printed_as_one_json_line(
    seed_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seed(seed_file, created)

    lines = capsys.readouterr().out.splitlines()
    assert [json.loads(line)["id"] for line in lines] == [
        "id-Ann",
        "id-Bob",
        "doc-Bill",
        "doc-Notes",
    ]
    assert json.loads(lines[2]) == {"id": "doc-Bill", "title": "Bill"}


def conflict_on_bob(request: httpx.Request) -> httpx.Response:
    if b"Bob" in request.content:
        return httpx.Response(409, json={"detail": "exists"})
    return created(request)


def bad_gateway_on_notes(request: httpx.Request) -> httpx.Response:
    if b"secret notes text" in request.content:
        return httpx.Response(502, json={"detail": "summary failed"})
    return created(request)


@pytest.mark.parametrize("respond", [created, conflict_on_bob, bad_gateway_on_notes])
def test_no_output_holds_an_api_key_or_document_content(
    seed_file: Path, capsys: pytest.CaptureFixture[str], respond: Responder
) -> None:
    seed(seed_file, respond)

    output = capsys.readouterr()
    printed = output.out + output.err
    for secret in ("first-key", "second-key", "secret bill text", "secret notes text"):
        assert secret not in printed


def test_a_conflict_on_a_client_stops_before_any_document(
    seed_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, requests = seed(seed_file, conflict_on_bob)

    assert code == 1
    assert [r.url.path for r in requests] == ["/clients", "/clients"]
    error = capsys.readouterr().err
    assert "already holds the seed data" in error
    assert "make clean" in error


def test_a_failed_document_names_its_title_and_status_without_its_content(
    seed_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def bad_gateway_on_bill(request: httpx.Request) -> httpx.Response:
        if b"secret bill text" in request.content:
            return httpx.Response(502, json={"detail": "summary failed"})
        return created(request)

    code, requests = seed(seed_file, bad_gateway_on_bill)

    assert code == 1
    assert len(requests) == 3
    output = capsys.readouterr()
    assert "Bill" in output.err
    assert "502" in output.err
    assert "secret bill text" not in output.out + output.err


def test_the_seed_file_holds_what_the_readme_examples_need() -> None:
    clients = json.loads(Path("data/seed.json").read_text())["clients"]
    by_name = {client["first_name"]: client for client in clients}

    assert [client["first_name"] for client in clients] == ["John", "Anika", "Mary"]
    assert by_name["John"]["email"] == "john.doe@neviswealth.com"
    assert by_name["John"]["description"] == "Advisor at Nevis Wealth"
    assert by_name["John"]["social_links"] == ["https://www.linkedin.com/in/johndoe"]
    assert by_name["Mary"]["description"] == "Sent a utility bill as proof of her new address"
    assert [document["title"] for document in by_name["Anika"]["documents"]] == [
        "Electricity bill, March 2026",
        "Passport scan",
        "Portfolio review, first quarter 2026",
        "Garden maintenance notes",
    ]
