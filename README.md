# Nevis Search API

A search API over clients and their documents, built with FastAPI and
OpenSearch.

## Developer workflow

Everything runs in Docker through `make`, on Linux (on Windows, inside WSL
Ubuntu). The host needs only Docker with Compose v2 and GNU make.

| Target | What it does |
|---|---|
| `make` / `make help` | List the targets |
| `make build` | Build the `dev` and `runtime` images |
| `make shell` | Shell in the `tools` container |
| `make lint` | `ruff check` and `ruff format --check` |
| `make format` | `ruff format` |
| `make typecheck` | `mypy` in strict mode |
| `make test-unit` | Unit tests |
| `make test-component` | Component tests |
| `make check` | Lint, type check, unit and component tests, with a 90% coverage minimum. Run before committing |
| `make lock` | Regenerate `uv.lock` after changing `pyproject.toml` |

Run `make build` after changing dependencies: the other targets use the
existing `dev` image.
