import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx


class SeedError(Exception):
    pass


def post(api: httpx.Client, url: str, body: dict[str, Any], name: str) -> str:
    reply = api.post(url, json=body)
    if reply.status_code == 409 and url == "/clients":
        raise SeedError(
            f"{name}: 409. The stack already holds the seed data; "
            "`make clean` deletes it, then `make up` and `make seed` start again."
        )
    if reply.status_code != 201:
        raise SeedError(f"{name}: {reply.status_code}")
    created = {key: value for key, value in reply.json().items() if key != "content"}
    print(json.dumps(created, ensure_ascii=False), flush=True)
    return str(created["id"])


def seed(api: httpx.Client, clients: list[dict[str, Any]]) -> None:
    created = []
    for client in clients:
        body = {key: value for key, value in client.items() if key != "documents"}
        name = f"Client {client['first_name']} {client['last_name']}"
        created.append((post(api, "/clients", body, name), client.get("documents", [])))
    for client_id, documents in created:
        for document in documents:
            name = f"Document {document['title']!r}"
            post(api, f"/clients/{client_id}/documents", document, name)


def main(
    path: Path, api_url: str, api_keys: str, transport: httpx.BaseTransport | None = None
) -> int:
    clients = json.loads(path.read_text())["clients"]
    key = api_keys.split(",")[0].strip()
    with httpx.Client(
        base_url=api_url, headers={"X-API-Key": key}, timeout=300, transport=transport
    ) as api:
        try:
            seed(api, clients)
        except SeedError as error:
            print(error, file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), os.environ["SEED_API_URL"], os.environ["API_KEYS"]))
