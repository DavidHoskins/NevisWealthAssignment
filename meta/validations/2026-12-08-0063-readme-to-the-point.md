---
date: "2026-12-08"
type: validation
ticket: "0063"
---

# 0063: README cut to the point (validation)

Every command run for ticket 0063, with its full output and exit code, in
order. They ran in WSL Ubuntu, in the lane A worktree
(`/mnt/f/Nevis-lanes/lane-a`) on branch `ticket/0063-readme-to-the-point`
from `8affc01` (master, with 0061 and 0062 merged). No stack was used:
Docker ran only one-off `tools` containers and `make check`. The check
scripts are the epic's, in the session scratchpad
(`.../scratchpad/t60/checks`), mounted read-only at `/checks`. They are
unchanged since the 0061 validation record, which holds their source.

## 1. Baseline

The branch is on master. The old README has 250 lines, 16 headings and 21
blocking STE findings (12 `LENGTH`, 9 `CONTRACTION`), the same as the
0061 baseline. `QUICKSTART.md` is clean at 97 lines.

```text
$ git log --oneline -6
8affc01 Complete ticket 0061
a37a07a Add review and PR doc for ticket 0061 and close it
74581e5 Complete ticket 0062
a5bdb53 Add review and PR doc for ticket 0062 and close it
9b64ecd Add short quick start guide (ticket 0061)
ac0870d Add trade-offs and next steps document (ticket 0062)
(exit 0)

$ git log --oneline -3 master
8affc01 Complete ticket 0061
a37a07a Add review and PR doc for ticket 0061 and close it
74581e5 Complete ticket 0062
(exit 0)

$ git merge-base --is-ancestor master HEAD && echo master-is-ancestor
master-is-ancestor
(exit 0)

$ git log -1 --oneline && git branch --show-current && git status --short
8affc01 Complete ticket 0061
ticket/0063-readme-to-the-point
(exit 0)

$ wc -l README.md QUICKSTART.md
  250 README.md
   97 QUICKSTART.md
  347 total
(exit 0)

$ grep -n '^#' README.md
1:# Nevis Search API
13:## How it works
46:## Trade-offs
61:## Where to look in the code
71:## Deliberate extras beyond the brief
79:## Quick start
99:## Authentication
106:## Clients
126:## Documents
150:## Search
177:### Example queries
194:## Errors
212:## Health
218:## Known limitations
236:## Future work
246:## More documentation
(exit 0)

$ docker compose run --rm -v "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro" tools python /checks/ste_check.py README.md
README.md: ING [matching] Documents are summarised on upload by a local LLM (Ollama), and search combines keyword and semantic matching.
README.md: PASSIVE [are summarised] Documents are summarised on upload by a local LLM (Ollama), and search combines keyword and semantic matching.
README.md: PASSIVE [is summarised] Add a document to a client; it is summarised on upload
README.md: LENGTH [descriptive 41>25] Upload: validate → check the client exists → Ollama writes a 2–3 sentence summary, then a "uses" line ("proof of payment, proof of address, …") → save through t
README.md: CONTRACTION [doesn't] MiniLM is small and general: it doesn't know what documents are used for. bge-m3 lost the evaluation (ADR-0010, withdrawn)
README.md: PASSIVE [are used] MiniLM is small and general: it doesn't know what documents are used for. bge-m3 lost the evaluation (ADR-0010, withdrawn)
README.md: LENGTH [descriptive 30>25] Log redaction; a startup check that creates what's missing and stops on a mismatch; body and content limits; problem+json errors; request IDs; CODE; the uses li
README.md: CONTRACTION [what's] Log redaction; a startup check that creates what's missing and stops on a mismatch; body and content limits; problem+json errors; request IDs; CODE; the uses li
README.md: CONTRACTION [can't] Not there: no CODE, update or delete endpoints, so a document's CODE can't be read back after the upload; no pagination.
README.md: LENGTH [descriptive 39>25] You need Docker with Compose 2.24.4 or later and GNU make, on Linux (tested on WSL Ubuntu); about 4.5 GB of images (about 7 GB on disk), about 6 GB of Docker me
README.md: ING [including] The first start takes a few minutes, including a ~1 GB model download.
README.md: PASSIVE [is redeployed] CODE stops the stack and keeps the data; a later CODE also waits until the embedding model is redeployed (how).
README.md: CONTRACTION [don't] Business endpoints need CODE; CODE, CODE and CODE don't.
README.md: LENGTH [descriptive 27>25] The email is stored as sent but unique in any case: after CODE, this request, or one with CODE, gets CODE CODE, with no email or ID.
README.md: PASSIVE [is stored] The email is stored as sent but unique in any case: after CODE, this request, or one with CODE, gets CODE CODE, with no email or ID.
README.md: LENGTH [descriptive 40>25] The summary is made during the request, so an upload takes seconds: about 5–8 s for a one-page bill, up to about 50 s at the full context, plus any wait behind 
README.md: PASSIVE [are embedded] The uses line's phrases (up to 5) are embedded but never returned.
README.md: CONTRACTION [isn't] A client ID that isn't a known client, or isn't a lowercase UUID with hyphens, gets CODE CODE.
README.md: CONTRACTION [isn't] A client ID that isn't a known client, or isn't a lowercase UUID with hyphens, gets CODE CODE.
README.md: PASSIVE [is stored] If a model call fails, nothing is stored (statuses, limits).
README.md: PASSIVE [are returned] Documents found by keywords or by meaning are returned.
README.md: LENGTH [descriptive 39>25] Keywords: the title or the content holds the query's words, not counting stopwords such as "in": all of them for a query of one or two words, three quarters (ro
README.md: ING [counting] Keywords: the title or the content holds the query's words, not counting stopwords such as "in": all of them for a query of one or two words, three quarters (ro
README.md: LENGTH [descriptive 49>25] Meaning: one of its chunks (its title and content in pieces, plus one per uses phrase) reaches a cosine similarity of CODE (0.56) with CODE; the threshold appli
README.md: PASSIVE [was tuned] Meaning: one of its chunks (its title and content in pieces, plus one per uses phrase) reaches a cosine similarity of CODE (0.56) with CODE; the threshold appli
README.md: PASSIVE [are normalised] To rank the documents, the two scores are normalised and combined, 0.3 keywords and 0.7 meaning.
README.md: LENGTH [descriptive 31>25] Up to CODE (10) clients and CODE (10) documents are merged by reciprocal rank fusion (CODE, 60): the two lists alternate, a client first on a tie, cut to CODE (
README.md: PASSIVE [are merged] Up to CODE (10) clients and CODE (10) documents are merged by reciprocal rank fusion (CODE, 60): the two lists alternate, a client first on a tie, cut to CODE (
README.md: LENGTH [descriptive 30>25] Mary matches on her description's words, the bill by meaning (it never says "utility"); CODE finds John Doe by his email's domain (all four searches, on the dat
README.md: ING [echoing] Every error is CODE (RFC 9457): CODE (CODE), CODE (the RFC 9110 phrase), CODE and CODE, never echoing submitted values (details).
README.md: CONTRACTION [isn't] The body isn't valid JSON
README.md: CONTRACTION [isn't] The body's CODE is missing or isn't CODE (or CODE)
README.md: CONTRACTION [isn't] The brief's "address proof" example isn't met reliably.
README.md: LENGTH [descriptive 36>25] The uses line finds the bill only when CODE names the use (about 0.95; otherwise usually under 0.35): 4 times in 10 in a first probe, 6 of 6 and 2 of 3 in two e
README.md: LENGTH [descriptive 43>25] Dense content (digits, CJK, emoji) can exceed the summary's 8192-token context (CODE, nothing stored), and near the content cap about 40% of it is folded into t
README.md: PASSIVE [is folded] Dense content (digits, CJK, emoji) can exceed the summary's 8192-token context (CODE, nothing stored), and near the content cap about 40% of it is folded into t
README.md: PASSIVE [be stored] A save that timed out may still be stored; a retry can store it twice.
README.md: LENGTH [descriptive 30>25] Better semantic matching: a stronger embedding model (bge-m3 lost on our evaluation); query-time expansion with the LLM; a cross-encoder re-rank on a larger mod
README.md: ING [matching] Better semantic matching: a stronger embedding model (bge-m3 lost on our evaluation); query-time expansion with the LLM; a cross-encoder re-rank on a larger mod
README.md: CONTRACTION 9, ING 5, LENGTH 12, PASSIVE 13
blocking findings (LENGTH, CONTRACTION): 21

(exit 1)

$ docker compose run --rm -v "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro" tools python /checks/ste_check.py QUICKSTART.md
QUICKSTART.md: clean
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)
```

## 2. Fact check: the client input rules and the quick start changes

Each client input rule in `docs/api.md` maps to a line in
`app/schemas/clients.py`:

| Rule in `docs/api.md` | Schema |
|---|---|
| Spaces at the start and the end removed | `strip_whitespace=True` on `Name` (69), `Description` (74), `Email` (78), `Link` (83) |
| `first_name`, `last_name`: 1 to 100 characters, no control characters | `Name` (67-72): `min_length=1, max_length=100`; `_check_name` (24) |
| `email`: valid, at most 254 characters, no domain check | `Email` (76-81): `max_length=254`, `_check_email` (30); `check_deliverability=False` in `email_key` (62) |
| `description`: optional, at most 2000, empty becomes `null` | `Description` (73-75); `_blank_as_none` (58, 93) |
| `social_links`: at most 10; `http` or `https` URL with a host, at most 2048; no spaces, backslashes, control or invisible characters | `max_length=10` (94); `Link` (82-85); `_check_link` (51-55) |
| Any other field: not permitted | `extra="forbid"` (88) |

The `404` for a client ID that is not a lowercase UUID is
`is_canonical_uuid(client_id)` in `app/services/documents.py:35`. The item
shape (`type` and a field with the same name) is `app/schemas/search.py:23,30`.

The quick start checks, in the `tools` container:

- The step 6 body with a `date +%s` email is valid for `ClientCreate`.
- `CLIENT` comes out of a response with the `-w '\n%{http_code}\n'`
  status line after it. A `401` body gives an empty `CLIENT`, as the text
  says.
- `@johndoe` in `social_links` and an extra field both fail validation
  (`422` in the API). Spaces are removed and `""` becomes `None`.
- `docker compose up` has `--build`.

```text
$ grep -nE 'min_length=1, max_length=100|max_length=2000|max_length=254|max_length=2048|max_length=10\)|extra="forbid"|_blank_as_none|is_control\(char\) or is_invisible|must be an http' app/schemas/clients.py
52:    unsafe = any(char == "\\" or is_control(char) or is_invisible(char) for char in value)
54:        raise ValueError("must be an http(s) URL with a host")
58:def _blank_as_none(value: str | None) -> str | None:
69:    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
74:    str, StringConstraints(strip_whitespace=True, max_length=2000), BeforeValidator(nfc_text)
78:    StringConstraints(strip_whitespace=True, max_length=254),
83:    str, StringConstraints(strip_whitespace=True, max_length=2048), AfterValidator(_check_link)
88:    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
93:    description: Annotated[Description | None, AfterValidator(_blank_as_none)] = None
94:    social_links: list[Link] = Field(default_factory=list, max_length=10)
98:    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=True)
(exit 0)

$ grep -nE 'CLIENT_NOT_FOUND =|is_canonical_uuid\(client_id\)' app/services/documents.py
12:CLIENT_NOT_FOUND = "Client not found"
35:    if not is_canonical_uuid(client_id) or not await clients.exists(client_id):
(exit 0)

$ grep -nE 'type: Literal' app/schemas/search.py
23:    type: Literal["client"] = "client"
30:    type: Literal["document"] = "document"
(exit 0)

$ docker compose run --rm -T -v "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l63:/l63:ro" tools bash /l63/p3-inner.sh
$ EMAIL="tomasz.nowak.$(date +%s)@example.com"; BODY="{\"first_name\": \"Tomasz\", \"last_name\": \"Nowak\", \"email\": \"$EMAIL\"}"; echo "$BODY"; python -c "import sys; from app.schemas.clients import ClientCreate; print(ClientCreate.model_validate_json(sys.argv[1]))" "$BODY"
{"first_name": "Tomasz", "last_name": "Nowak", "email": "tomasz.nowak.1796770420@example.com"}
first_name='Tomasz' last_name='Nowak' email='tomasz.nowak.1796770420@example.com' description=None social_links=[]
(exit 0)

$ RESPONSE=$(printf '%s\n%s\n' '{"id":"5b0c1e2a-6f1d-4c55-9a0e-2f8f6f0b8d11","first_name":"Tomasz","last_name":"Nowak","email":"tomasz.nowak.1765000000@example.com","description":null,"social_links":[]}' 201); echo "$RESPONSE"; CLIENT=$(echo "$RESPONSE" | grep -o '"id":"[^"]*"' | cut -d'"' -f4); echo "CLIENT=$CLIENT"
{"id":"5b0c1e2a-6f1d-4c55-9a0e-2f8f6f0b8d11","first_name":"Tomasz","last_name":"Nowak","email":"tomasz.nowak.1765000000@example.com","description":null,"social_links":[]}
201
CLIENT=5b0c1e2a-6f1d-4c55-9a0e-2f8f6f0b8d11
(exit 0)

$ RESPONSE=$(printf '%s\n%s\n' '{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Missing or invalid API key"}' 401); CLIENT=$(echo "$RESPONSE" | grep -o '"id":"[^"]*"' | cut -d'"' -f4); echo "CLIENT=[$CLIENT]"
CLIENT=[]
(exit 0)

$ python -c 'from app.schemas.clients import ClientCreate; ClientCreate.model_validate({"first_name": "A", "last_name": "B", "email": "a@example.com", "social_links": ["@johndoe"]})'
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/opt/venv/lib/python3.12/site-packages/pydantic/main.py", line 792, in model_validate
    return cls.__pydantic_validator__.validate_python(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
pydantic_core._pydantic_core.ValidationError: 1 validation error for ClientCreate
social_links.0
  Value error, must be an http(s) URL with a host [type=value_error]
    For further information visit https://errors.pydantic.dev/2.14/v/value_error
(exit 1)

$ python -c 'from app.schemas.clients import ClientCreate; ClientCreate.model_validate({"first_name": "A", "last_name": "B", "email": "a@example.com", "extra": 1})'
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/opt/venv/lib/python3.12/site-packages/pydantic/main.py", line 792, in model_validate
    return cls.__pydantic_validator__.validate_python(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
pydantic_core._pydantic_core.ValidationError: 1 validation error for ClientCreate
extra
  Extra inputs are not permitted [type=extra_forbidden]
    For further information visit https://errors.pydantic.dev/2.14/v/extra_forbidden
(exit 1)

$ python -c 'from app.schemas.clients import ClientCreate; print(ClientCreate.model_validate({"first_name": "  A  ", "last_name": "B", "email": " a@example.com ", "description": ""}))'
first_name='A' last_name='B' email='a@example.com' description=None social_links=[]
(exit 0)

(exit 0)

$ docker compose up --help | grep -E -- '--build|--wait '
      --build                        Build images before starting containers
      --wait                         Wait for services to be
(exit 0)
```

## 3. Section map: old README to new place

Old line numbers are from the README at `8affc01`. "README" is the new
README.

| Old heading (lines) | Fact group | New place |
|---|---|---|
| Title and intro (1-5) | What it is: FastAPI, OpenSearch, summaries at upload, keyword and semantic search | README title and two sentences; keyword and semantic search in "How it works" |
| Endpoint table (7-11) | The three business endpoints | README endpoint table, links now to `docs/api.md`; `GET /health` and `/docs` added |
| How it works (13-44) | Diagram; only the API on both networks | README "How it works", unchanged diagram |
| | Upload flow (summary, uses line, 150-word chunks, one chunk per uses phrase, `201`) | README "How it works"; detail in `docs/api.md#documents` |
| | Search flow (parallel searches, email analysers, BM25 and similarity, RRF) | README "How it works"; clients now match on name, email and description (0056 minor); detail in `docs/api.md#search` |
| Trade-offs (46-59) | Eight decisions with reason and cost; links to the design and the ADRs | `docs/trade-offs-and-next-steps.md#trade-offs`; design and ADR links in README "More documentation" |
| Where to look in the code (61-69) | Code map | `QUICKSTART.md#where-to-look-in-the-code`, linked from README "More documentation" |
| Deliberate extras beyond the brief (71-77) | The extras list; no read, update or delete, no pagination | `docs/trade-offs-and-next-steps.md`, "The scope: three endpoints and some extras"; README "Key limitations", last bullet, with "no endpoint reads, changes or deletes one client or document" instead of "no `GET`" (0056 minor); stricter client validation in `docs/api.md#clients` |
| Quick start (79-97) | Requirements (Compose 2.24.4, make, Linux or WSL Ubuntu, 6 GB, `vm.max_map_count`) | README "Run it" (one line); `QUICKSTART.md#requirements` |
| | 4.5 GB images, about 1 GB models; 7 GB on disk | README "Run it"; 7 GB in `QUICKSTART.md#requirements` |
| | `make up`, `make seed`, the `NevisWealth` search, Swagger **Authorize** | README "Run it" (`make up`, `make seed`); `QUICKSTART.md` steps 1-5 |
| | `make down` keeps data; the next `make up` waits for the embedding model | README "Run it" (`make down`); `QUICKSTART.md` step 8 |
| | Without make; `replace-with-a-random-key` for local use only | `QUICKSTART.md#without-make` |
| | "(else `make env`)" | Removed: `make up` creates `.env`, and `make env` is in `docs/operations.md#developer-workflow` |
| Authentication (99-104) | Header, keys without it, `API_KEYS`, `401` | `docs/api.md#authentication`; the header in README "API at a glance" |
| Clients (106-124) | Request, response, `409` in any case, `503` and a stray reservation | `docs/api.md#clients`, with the input rules from `app/schemas/clients.py` added (full-codebase review minor); one line in README "API at a glance" |
| Documents (126-148) | Request, response, upload time, uses phrases not returned, `404`, nothing stored on a failure | `docs/api.md#documents`, with "after `make seed`, this request stores a second copy" (0057 minor); one line in README "API at a glance" |
| Search (150-175) | `q` rules, client matching, document selection and ranking, the threshold, the limits, RRF, `503` | `docs/api.md#search`; short form in README "How it works" and "API at a glance" |
| Example queries (177-192) | `utility bill` request and response | README "API at a glance", same recorded response; explanation from `docs/examples.md` (best chunk 0.572) |
| | `NevisWealth` and the other searches | `docs/examples.md`, linked from README and `docs/api.md` |
| Errors (194-210) | problem+json fields, table of statuses | `docs/api.md#errors`; one sentence in README "API at a glance" |
| Health (212-216) | `GET /health`, `200` and `503` | `docs/api.md#health`; one line in README "API at a glance" |
| Known limitations (218-234) | "address proof", wrong uses line, small threshold set | README "Key limitations" (3 of 5 bullets); full text in `docs/trade-offs-and-next-steps.md#known-limitations` |
| | Figures 0.093, 0.226, 4 in 10, 6 of 6, 2 of 3 | `docs/trade-offs-and-next-steps.md#evaluation-evidence` and its uses-line trade-off |
| | Prompt injection in the uses line and the summary | `docs/trade-offs-and-next-steps.md#known-limitations`, second bullet |
| | Dense content: context limit and chunk loss | `docs/trade-offs-and-next-steps.md#known-limitations`; there, "digits" applies only to the context limit (0056 minor) |
| | A timed-out save may be stored | `docs/trade-offs-and-next-steps.md#known-limitations` |
| Future work (236-244) | Search quality, labelled set, deployment security, highlights, pagination | `docs/trade-offs-and-next-steps.md#next-steps` (items 1-5, 8, 15) |
| More documentation (246-250) | Links to the five `docs/` files | README "More documentation", with `docs/api.md`, the trade-offs document, the code map, the design and the ADRs added. The short notes on what each file holds are removed: the link names say it |

New in the README, from other documents: "Tests" (the `make` targets in
`docs/operations.md`), the local-only note (`docs/operations.md#running-the-stack`),
"Uploads are slow" (`docs/trade-offs-and-next-steps.md#known-limitations`).

## 4. STE exceptions

- `ingest pipeline` (README lines 33 and 43, `docs/api.md` line 78): the
  name of the OpenSearch pipeline type. The terms table bans "ingest" as a
  word for an upload; here it is a technical name.
- `app/bootstrap/resources/` (`QUICKSTART.md` line 91): a path, code.
- The STE check lists no `-ing`, phrasal or passive finding in the three
  files, so there is nothing else to read through.

## 5. Checks

- `wc -l`: README 148 (at most 150), `QUICKSTART.md` 98 (at most 100),
  `docs/api.md` 166.
- STE: 0 blocking findings in the three files.
- Links: 125 checked, 0 pending. 3 broken, all three in lane B's "Links
  that move" in the epic: `docs/configuration.md:125` to
  `../README.md#documents`, `docs/examples.md:10` to `../README.md#search`
  and `docs/examples.md:45` to `../README.md#known-limitations`. 0064
  changes them to `api.md#documents`, `api.md#search` and
  `trade-offs-and-next-steps.md#known-limitations`. Every link from the
  README, `QUICKSTART.md` and `docs/api.md` is `ok`.
- Ticket numbers and `meta/(tickets|plans|validations)` paths: none
  (`grep` exit 1: no match).
- Terms: the four hits are the exceptions in section 4.
- `make check`: passes (1276 tests, 100% coverage).

The checks ran three times:

1. A draft run, without `make check` (output below in full): the README
   had 152 lines, and one `PHRASAL` finding ("Where to look in").
2. A first full run, after a cut to 148 lines: one `LENGTH` finding, the
   README requirements line at 26 words. The rest was as in run 3, and
   `make check` passed. Its output file was overwritten by run 3.
3. The final full run, after the requirements line was shortened (output
   below in full).

### Run 1 (draft)



```text
$ wc -l README.md QUICKSTART.md docs/api.md
  152 README.md
   98 QUICKSTART.md
  166 docs/api.md
  416 total
(exit 0)

$ grep -n '^#' README.md docs/api.md
README.md:1:# Nevis Search API
README.md:19:## How it works
README.md:56:## Run it
README.md:75:## Tests
README.md:86:## API at a glance
README.md:123:## Key limitations
README.md:141:## More documentation
docs/api.md:1:# API
docs/api.md:8:## Authentication
docs/api.md:16:## Clients
docs/api.md:50:## Documents
docs/api.md:93:## Search
docs/api.md:141:## Errors
docs/api.md:160:## Health
(exit 0)

$ docker compose run --rm -v "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro" tools python /checks/ste_check.py README.md docs/api.md QUICKSTART.md
README.md: PHRASAL [look in] Where to look in the code: the main files for search, upload and the summary model.
README.md: PHRASAL 1
docs/api.md: clean
QUICKSTART.md: clean
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -v "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro" tools python /checks/link_check.py --pending=/checks/pending.txt README.md QUICKSTART.md docs/*.md
ok: README.md:7 -> QUICKSTART.md
ok: README.md:7 -> docs/api.md
ok: README.md:8 -> docs/trade-offs-and-next-steps.md
ok: README.md:9 -> docs/configuration.md
ok: README.md:9 -> docs/operations.md
ok: README.md:13 -> docs/api.md#clients
ok: README.md:14 -> docs/api.md#documents
ok: README.md:15 -> docs/api.md#search
ok: README.md:16 -> docs/api.md#health
ok: README.md:67 -> QUICKSTART.md
ok: README.md:68 -> docs/operations.md
ok: README.md:73 -> docs/trade-offs-and-next-steps.md#deployment
ok: README.md:83 -> docs/evaluation.md
ok: README.md:89 -> QUICKSTART.md#3-get-the-api-key
ok: README.md:116 -> docs/examples.md
ok: README.md:120 -> docs/api.md
ok: README.md:139 -> docs/trade-offs-and-next-steps.md#known-limitations
ok: README.md:143 -> QUICKSTART.md#where-to-look-in-the-code
ok: README.md:145 -> docs/trade-offs-and-next-steps.md
ok: README.md:148 -> docs/api.md
ok: README.md:148 -> docs/examples.md
ok: README.md:149 -> docs/configuration.md
ok: README.md:149 -> docs/operations.md
ok: README.md:150 -> docs/evaluation.md
ok: README.md:150 -> docs/development.md
ok: README.md:151 -> meta/research/2026-12-01-search-api-architecture.md
ok: README.md:152 -> meta/decisions/
ok: QUICKSTART.md:3 -> README.md
ok: QUICKSTART.md:3 -> docs/api.md
ok: QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md
ok: QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md#deployment
ok: QUICKSTART.md:35 -> docs/examples.md
ok: QUICKSTART.md:45 -> docs/examples.md
ok: QUICKSTART.md:96 -> docs/operations.md#health
ok: QUICKSTART.md:96 -> docs/operations.md#startup-check
ok: QUICKSTART.md:96 -> docs/operations.md#logs
ok: QUICKSTART.md:98 -> #requirements
ok: docs/api.md:6 -> ../QUICKSTART.md
ok: docs/api.md:14 -> configuration.md#authentication
ok: docs/api.md:48 -> operations.md#logs
ok: docs/api.md:81 -> configuration.md#the-uses-line
ok: docs/api.md:91 -> #errors
ok: docs/api.md:91 -> configuration.md#document-limits
ok: docs/api.md:127 -> evaluation.md#the-similarity-threshold
ok: docs/api.md:137 -> ../README.md#api-at-a-glance
ok: docs/api.md:138 -> examples.md
ok: docs/api.md:146 -> operations.md#errors-in-detail
ok: docs/api.md:151 -> #authentication
ok: docs/api.md:166 -> operations.md#health
ok: docs/configuration.md:23 -> operations.md#logs
BROKEN: docs/configuration.md:125 -> ../README.md#documents
ok: docs/configuration.md:140 -> operations.md#errors-in-detail
ok: docs/configuration.md:156 -> #redaction
ok: docs/development.md:5 -> ../CLAUDE.md
ok: docs/development.md:9 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/development.md:10 -> ../meta/decisions/
ok: docs/development.md:20 -> ../.claude/skills/orchestrate/SKILL.md
ok: docs/evaluation.md:17 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/evaluation.md:36 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
BROKEN: docs/examples.md:10 -> ../README.md#search
BROKEN: docs/examples.md:45 -> ../README.md#known-limitations
ok: docs/operations.md:14 -> #health
ok: docs/operations.md:14 -> #startup-check
ok: docs/operations.md:29 -> evaluation.md
ok: docs/operations.md:96 -> #logs
ok: docs/operations.md:147 -> #health
ok: docs/operations.md:174 -> ../meta/research/2026-12-01-search-api-architecture.md#21-clients
ok: docs/operations.md:215 -> configuration.md#logging
ok: docs/trade-offs-and-next-steps.md:5 -> #trade-offs
ok: docs/trade-offs-and-next-steps.md:5 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:6 -> #known-limitations
ok: docs/trade-offs-and-next-steps.md:6 -> #next-steps
ok: docs/trade-offs-and-next-steps.md:7 -> ../QUICKSTART.md
ok: docs/trade-offs-and-next-steps.md:8 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/trade-offs-and-next-steps.md:9 -> ../meta/decisions/
ok: docs/trade-offs-and-next-steps.md:28 -> ../meta/decisions/ADR-0001-python-fastapi-stack.md
ok: docs/trade-offs-and-next-steps.md:44 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:45 -> ../meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: docs/trade-offs-and-next-steps.md:65 -> ../meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: docs/trade-offs-and-next-steps.md:81 -> ../meta/decisions/ADR-0004-local-embedding-model.md
ok: docs/trade-offs-and-next-steps.md:83 -> ../meta/notes/2026-12-06-0022-brief-address-proof-example.md
ok: docs/trade-offs-and-next-steps.md:86 -> ../meta/notes/2026-12-08-0045-embedding-model-probe.md
ok: docs/trade-offs-and-next-steps.md:88 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:89 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:101 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:116 -> ../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: docs/trade-offs-and-next-steps.md:117 -> ../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md
ok: docs/trade-offs-and-next-steps.md:118 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:134 -> ../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: docs/trade-offs-and-next-steps.md:135 -> operations.md#startup-check
ok: docs/trade-offs-and-next-steps.md:148 -> ../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: docs/trade-offs-and-next-steps.md:149 -> configuration.md#authentication
ok: docs/trade-offs-and-next-steps.md:165 -> ../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check
ok: docs/trade-offs-and-next-steps.md:166 -> ../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
ok: docs/trade-offs-and-next-steps.md:186 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:187 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:188 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:189 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:190 -> configuration.md#the-uses-line
ok: docs/trade-offs-and-next-steps.md:204 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:207 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:225 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:226 -> api.md
ok: docs/trade-offs-and-next-steps.md:236 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:237 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:238 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:239 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:240 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:241 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:242 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:243 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:262 -> evaluation.md
ok: docs/trade-offs-and-next-steps.md:277 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:281 -> configuration.md#document-limits
ok: docs/trade-offs-and-next-steps.md:291 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:305 -> operations.md#health
ok: docs/trade-offs-and-next-steps.md:312 -> operations.md#startup-check
links checked: 125, broken: 3, pending: 0

(exit 1)

$ grep -nP '\b00[0-9]{2}\b' README.md docs/api.md QUICKSTART.md | grep -v 'ADR-'; grep -nE 'meta/(tickets|plans|validations)' README.md docs/api.md QUICKSTART.md
(exit 1)

$ grep -niE "\b(the app|the service|add|adds|added|register|ingest|lexical|full-text|by meaning|vector search|closeness|cut-off|cutoff|minimum score|the LLM|the model|uses expansion|environment|launch|bring up|spin up|shut down|wipe|bootstrap|token)\b" README.md docs/api.md QUICKSTART.md
README.md:34:|  ingest pipeline: chunk, embed    |
README.md:44:uses line ("proof of payment, proof of address, …"). The ingest pipeline
docs/api.md:78:The ingest pipeline divides the title and the content into chunks of 150
QUICKSTART.md:91:| `app/bootstrap/resources/` | The index mappings and the two pipelines |
(exit 0)
```

### Run 3 (final)

```text
$ wc -l README.md QUICKSTART.md docs/api.md
  148 README.md
   98 QUICKSTART.md
  166 docs/api.md
  412 total
(exit 0)

$ grep -n '^#' README.md docs/api.md
README.md:1:# Nevis Search API
README.md:18:## How it works
README.md:55:## Run it
README.md:74:## Tests
README.md:84:## API at a glance
README.md:121:## Key limitations
README.md:138:## More documentation
docs/api.md:1:# API
docs/api.md:8:## Authentication
docs/api.md:16:## Clients
docs/api.md:50:## Documents
docs/api.md:93:## Search
docs/api.md:141:## Errors
docs/api.md:160:## Health
(exit 0)

$ docker compose run --rm -v "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro" tools python /checks/ste_check.py README.md docs/api.md QUICKSTART.md
README.md: clean
docs/api.md: clean
QUICKSTART.md: clean
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -v "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro" tools python /checks/link_check.py --pending=/checks/pending.txt README.md QUICKSTART.md docs/*.md
ok: README.md:7 -> QUICKSTART.md
ok: README.md:7 -> docs/api.md
ok: README.md:7 -> docs/trade-offs-and-next-steps.md
ok: README.md:8 -> docs/configuration.md
ok: README.md:8 -> docs/operations.md
ok: README.md:12 -> docs/api.md#clients
ok: README.md:13 -> docs/api.md#documents
ok: README.md:14 -> docs/api.md#search
ok: README.md:15 -> docs/api.md#health
ok: README.md:66 -> QUICKSTART.md
ok: README.md:67 -> docs/operations.md
ok: README.md:72 -> docs/trade-offs-and-next-steps.md#deployment
ok: README.md:82 -> docs/evaluation.md
ok: README.md:87 -> QUICKSTART.md#3-get-the-api-key
ok: README.md:114 -> docs/examples.md
ok: README.md:118 -> docs/api.md
ok: README.md:136 -> docs/trade-offs-and-next-steps.md#known-limitations
ok: README.md:140 -> QUICKSTART.md#where-to-look-in-the-code
ok: README.md:141 -> docs/trade-offs-and-next-steps.md
ok: README.md:144 -> docs/api.md
ok: README.md:144 -> docs/examples.md
ok: README.md:145 -> docs/configuration.md
ok: README.md:145 -> docs/operations.md
ok: README.md:146 -> docs/evaluation.md
ok: README.md:146 -> docs/development.md
ok: README.md:147 -> meta/research/2026-12-01-search-api-architecture.md
ok: README.md:148 -> meta/decisions/
ok: QUICKSTART.md:3 -> README.md
ok: QUICKSTART.md:3 -> docs/api.md
ok: QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md
ok: QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md#deployment
ok: QUICKSTART.md:35 -> docs/examples.md
ok: QUICKSTART.md:45 -> docs/examples.md
ok: QUICKSTART.md:96 -> docs/operations.md#health
ok: QUICKSTART.md:96 -> docs/operations.md#startup-check
ok: QUICKSTART.md:96 -> docs/operations.md#logs
ok: QUICKSTART.md:98 -> #requirements
ok: docs/api.md:6 -> ../QUICKSTART.md
ok: docs/api.md:14 -> configuration.md#authentication
ok: docs/api.md:48 -> operations.md#logs
ok: docs/api.md:81 -> configuration.md#the-uses-line
ok: docs/api.md:91 -> #errors
ok: docs/api.md:91 -> configuration.md#document-limits
ok: docs/api.md:127 -> evaluation.md#the-similarity-threshold
ok: docs/api.md:137 -> ../README.md#api-at-a-glance
ok: docs/api.md:138 -> examples.md
ok: docs/api.md:146 -> operations.md#errors-in-detail
ok: docs/api.md:151 -> #authentication
ok: docs/api.md:166 -> operations.md#health
ok: docs/configuration.md:23 -> operations.md#logs
BROKEN: docs/configuration.md:125 -> ../README.md#documents
ok: docs/configuration.md:140 -> operations.md#errors-in-detail
ok: docs/configuration.md:156 -> #redaction
ok: docs/development.md:5 -> ../CLAUDE.md
ok: docs/development.md:9 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/development.md:10 -> ../meta/decisions/
ok: docs/development.md:20 -> ../.claude/skills/orchestrate/SKILL.md
ok: docs/evaluation.md:17 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/evaluation.md:36 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
BROKEN: docs/examples.md:10 -> ../README.md#search
BROKEN: docs/examples.md:45 -> ../README.md#known-limitations
ok: docs/operations.md:14 -> #health
ok: docs/operations.md:14 -> #startup-check
ok: docs/operations.md:29 -> evaluation.md
ok: docs/operations.md:96 -> #logs
ok: docs/operations.md:147 -> #health
ok: docs/operations.md:174 -> ../meta/research/2026-12-01-search-api-architecture.md#21-clients
ok: docs/operations.md:215 -> configuration.md#logging
ok: docs/trade-offs-and-next-steps.md:5 -> #trade-offs
ok: docs/trade-offs-and-next-steps.md:5 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:6 -> #known-limitations
ok: docs/trade-offs-and-next-steps.md:6 -> #next-steps
ok: docs/trade-offs-and-next-steps.md:7 -> ../QUICKSTART.md
ok: docs/trade-offs-and-next-steps.md:8 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/trade-offs-and-next-steps.md:9 -> ../meta/decisions/
ok: docs/trade-offs-and-next-steps.md:28 -> ../meta/decisions/ADR-0001-python-fastapi-stack.md
ok: docs/trade-offs-and-next-steps.md:44 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:45 -> ../meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: docs/trade-offs-and-next-steps.md:65 -> ../meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: docs/trade-offs-and-next-steps.md:81 -> ../meta/decisions/ADR-0004-local-embedding-model.md
ok: docs/trade-offs-and-next-steps.md:83 -> ../meta/notes/2026-12-06-0022-brief-address-proof-example.md
ok: docs/trade-offs-and-next-steps.md:86 -> ../meta/notes/2026-12-08-0045-embedding-model-probe.md
ok: docs/trade-offs-and-next-steps.md:88 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:89 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:101 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:116 -> ../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: docs/trade-offs-and-next-steps.md:117 -> ../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md
ok: docs/trade-offs-and-next-steps.md:118 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:134 -> ../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: docs/trade-offs-and-next-steps.md:135 -> operations.md#startup-check
ok: docs/trade-offs-and-next-steps.md:148 -> ../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: docs/trade-offs-and-next-steps.md:149 -> configuration.md#authentication
ok: docs/trade-offs-and-next-steps.md:165 -> ../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check
ok: docs/trade-offs-and-next-steps.md:166 -> ../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
ok: docs/trade-offs-and-next-steps.md:186 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:187 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:188 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:189 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:190 -> configuration.md#the-uses-line
ok: docs/trade-offs-and-next-steps.md:204 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:207 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:225 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:226 -> api.md
ok: docs/trade-offs-and-next-steps.md:236 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:237 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:238 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:239 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:240 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:241 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:242 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:243 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:262 -> evaluation.md
ok: docs/trade-offs-and-next-steps.md:277 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:281 -> configuration.md#document-limits
ok: docs/trade-offs-and-next-steps.md:291 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:305 -> operations.md#health
ok: docs/trade-offs-and-next-steps.md:312 -> operations.md#startup-check
links checked: 125, broken: 3, pending: 0

(exit 1)

$ grep -nP '\b00[0-9]{2}\b' README.md docs/api.md QUICKSTART.md | grep -v 'ADR-'; grep -nE 'meta/(tickets|plans|validations)' README.md docs/api.md QUICKSTART.md
(exit 1)

$ grep -niE "\b(the app|the service|add|adds|added|register|ingest|lexical|full-text|by meaning|vector search|closeness|cut-off|cutoff|minimum score|the LLM|the model|uses expansion|environment|launch|bring up|spin up|shut down|wipe|bootstrap|token)\b" README.md docs/api.md QUICKSTART.md
README.md:33:|  ingest pipeline: chunk, embed    |
README.md:43:uses line ("proof of payment, proof of address, …"). The ingest pipeline
docs/api.md:78:The ingest pipeline divides the title and the content into chunks of 150
QUICKSTART.md:91:| `app/bootstrap/resources/` | The index mappings and the two pipelines |
(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
135 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 130 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1358 items / 82 deselected / 1276 selected

tests/component/test_app.py ........                                     [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ................                       [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ............                              [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ...........................     [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 22%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 47%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 51%]
tests/unit/test_document_service.py .....................                [ 53%]
tests/unit/test_documents_repository.py ...........................      [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ........................                       [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 85%]
tests/unit/test_search_queries.py .............                          [ 86%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_seed.py .........                                        [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1570      0    276      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1276 passed, 82 deselected in 46.62s =====================
(exit 0)

$ git status --short
 M QUICKSTART.md
 M README.md
 M meta/plans/2026-12-08-0063-readme-to-the-point.md
 M meta/tickets/0063-readme-to-the-point.md
?? docs/api.md
(exit 0)
```
