from collections.abc import Sequence


def merge[C, D](clients: Sequence[C], documents: Sequence[D], k: int, limit: int) -> list[C | D]:
    ranked: list[tuple[float, int, int, C | D]] = [
        (-1 / (k + rank), 0, rank, client) for rank, client in enumerate(clients, start=1)
    ]
    ranked += [
        (-1 / (k + rank), 1, rank, document) for rank, document in enumerate(documents, start=1)
    ]
    ranked.sort(key=lambda entry: entry[:3])
    return [item for *_, item in ranked[:limit]]
