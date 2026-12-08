---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0057-quick-start-to-a-first-search (786a585...ca47ea7, 0054 merge excluded)"
pr_number: "0057"
pr_title: "Quick start to a first search, recaptured examples"
review_number: 1
verdict: COMMENT
lenses: [documentation, usability, correctness, brief-compliance]
status: complete
---

## Code Review: 0057 - Quick start to a first search, recaptured examples

**Verdict:** COMMENT

A reviewer can follow the Quick start cold on Linux or in WSL Ubuntu and
reach a first search. The requirements come before the first command, the
three commands chain together, and the key extraction works with what
`make env` writes (POSIX `grep`/`cut`, `.gitattributes` forces LF). Every
pasted response in `README.md` and `docs/examples.md` matches the validation
record field by field, apart from IDs and times. The code claims (Ollama not
published, the outcome-unknown log line, `409` on a re-run) hold. All three
lenses found the same weak point: the restart window. After `make down` and
then `make up` on existing data, `make up` and `/health` report ready while
the embedding model is still redeploying, so searches return `503` for about
30 s. This round fixed the two doc parts of it. The code cause is a `major`
finding left for the user. The rest are minor wording points and stay as
comments (lean mode).

### Cross-Cutting Themes

- **Restart window: health reads up while the model redeploys** (flagged by
  all three lenses). The README gave no warning, and `docs/operations.md`
  claimed "the api waits for it". Docs fixed here; the code cause is open
  (major 1).
- **The README's document `curl` after `make seed` stores a second bill**
  (flagged by: usability, correctness, brief-compliance). The pasted response
  is that second upload (`e2fe8b3a-…`, "April 15, 2026"), not the seeded bill
  (`989c5cf1-…`) that the search examples return. Left as a comment.
- **The fallback's "(else `make env`)" and `cp` overwriting `.env`**
  (flagged by: usability, correctness, brief-compliance). Left as a comment.

### Tradeoff Analysis

- **Warning the reader vs the 250-line cap.** The restart clause went into
  the Quick start paragraph, where `make down` is mentioned. To stay at 250
  lines, a Known limitations bullet was rewrapped from 4 lines to 3, with
  its wording unchanged.

### Strengths

- ✅ Requirements (Compose 2.24.4+, GNU make, disk, memory, `vm.max_map_count`, first-start time) come before the first command, and the Quick start ends with a concrete result: John Doe.
- ✅ The key extraction `$(grep API_KEYS .env | cut -d= -f2 | cut -d, -f1)` is sound. Only one `.env.example` line contains `API_KEYS`, the key is `token_hex(32)`, and it ran as written (validation sections 3 and 8).
- ✅ The fallback seed command is exactly the Makefile's `SEED_COMPOSE` line, and `docker-compose.seed.yml` puts `tools` on the `search` network.
- ✅ The `POST /clients` response matches `make seed`'s first line. The documents response matches validation section 4. All four searches match section 3 in content and order. The cosines 0.948 / 0.572 / 0.236 follow from section 5's scores via (1 + cos) / 2.
- ✅ The Ollama row now reads "Not published", and the `Document save outcome unknown; it may be stored` line matches `app/services/documents.py`.
- ✅ All README and docs anchors resolve.

### General Findings

- 🟡 **Correctness (major, open: code)**: the startup check and `/health` trust a stale persisted `model_state` after a restart (major 1 below).
- 🟡 **Documentation / correctness (major, fixed)**: `docs/operations.md` said the api waits for the redeploy (major 2).
- 🔵 **Brief compliance (minor)**: the ticket's fallback check ("a search with the placeholder key answers") was met only after the redeploy window. In section 6 the search got `503` and wasn't retried; in section 7 it answered about 30 s later.
- 🔵 **Correctness (minor)**: `docs/operations.md:14`, the `make up` row, implies that healthy means ready to search. The corrected Health section now explains the exception.
- 🔵 **Usability (suggestion)**: Quick start sits at line 79, below the design sections, and nothing at the top links to it.
- 🔵 **Brief compliance (suggestion)**: the README names no test command (`make check`, `make test-integration`); it only links to Operations. This predates 0057.

## Findings by severity

### Major 1 (open, code): stale `model_state` after a restart

**Severity**: major | **Confidence**: high | **Lens**: correctness (rated major by brief-compliance and documentation too)
**Files**: `app/services/health.py:22-24`, `app/bootstrap/steps/embedding_model.py:47-65` (not in the diff)

It's a bug, not a cache window: nothing in the app caches health. Each
`/health` call makes a live `ml.get_model` request, and `StartupContext`
holds only the model ID. The problem is what is read. Both checks read
`model_state` from the model's document in `.plugins-ml-model`, which is
persisted metadata, not the node's in-memory state. After a restart on
existing data, that document still says `DEPLOYED` from before the stop
until ML Commons' auto-redeploy sets it to `DEPLOYING`, and later back to
`DEPLOYED`. So the startup step logs "is deployed" and skips
`wait_for_model` (the state isn't in `SETTLING_STATES`), `/health` returns
`200`, the compose check passes, and `--wait` returns.

Evidence from validation section 7: "is deployed" at 21:26:14, a search gets
OpenSearch `400 illegal_argument_exception` (api `503`) at 21:26:18, and a
health check logs `embedding model DEPLOYING` at 21:26:23. About 30 s later
search works. Section 8 shows the same at 21:27:24 and 21:27:28. A fresh
first start isn't affected, because the startup step deploys the model
itself.

Impact: after every `make down` and `make up`, `GET /search` and
`POST /clients/{id}/documents` (whose ingest pipeline embeds) return `503`
for about 30 s while every health signal reads up.

Recommended fix (not made, because it is code):
- In `check_opensearch`, read runtime state from the ML Commons profile API,
  `GET /_plugins/_ml/profile/models/<id>`. Treat the dependency as up only
  when a node reports the model `DEPLOYED`. Alternatively, run a one-text
  `_predict` for `text_embedding`.
- Apply the same test in the startup step: when the document says
  `DEPLOYED`, poll the runtime state with `poll_until` within
  `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`, and don't issue its own deploy,
  so it doesn't race the auto-redeployer.

Fixing `/health` alone already stops `make up --wait` returning early.
Unit tests for the new health and startup cases come first.

### Major 2 (fixed): `docs/operations.md` says the api waits for the redeploy

**Severity**: major | **Confidence**: high | **Lens**: documentation, correctness
**File**: `docs/operations.md:142-143` (and `:80-82`)

Step 3 of the startup check said "ML Commons redeploys the model by itself
and the api waits for it". The logs show it doesn't. The Health section
said only that `/health` can read up, then `503` "for a few seconds". It
didn't say that searches and uploads fail for about 30 s.
**Fixed:** Health now explains the stale stored state, says that searches
and uploads return `503` for about 30 s, and says to retry. Step 3 now
says the api can start before the redeploy ends, and links to Health.

### Major 3 (fixed): the README gives no warning about the restart window

**Severity**: major (brief-compliance; minor for documentation and correctness) | **Confidence**: high | **Lens**: brief-compliance, documentation, correctness
**File**: `README.md:90-94`

The Quick start says that `make down` keeps the data, which invites a
later `make up` on that data. The documented search then returns `503`
while the stack reports healthy.
**Fixed:** the paragraph now says "after a later `make up`, searches can
return `503` for about 30 s ([why](docs/operations.md#health))". The README
stays at 250 lines.

### Minor

- `README.md:127-139`: running the document `curl` after `make seed` stores a second bill, and the later searches then list two bills. The pasted response is that second upload, not the seeded bill the searches return. (usability: suggestion; correctness: suggestion; brief-compliance: minor)
- `README.md:92-96`: in the fallback, "(else `make env`)" is odd for a reader without make, and `cp .env.example .env` silently overwrites an existing `.env`; `cp -n` would keep it. (usability: minor; correctness and brief-compliance: suggestion)
- `README.md:81-84`: "on Linux (tested on WSL Ubuntu)" no longer tells Windows readers to run the commands inside WSL, and doesn't say whether macOS with Docker Desktop is supported. It also gives no way to check `vm.max_map_count` or the Docker Desktop memory limit. (usability: minor; brief-compliance: suggestion)
- `README.md:90-91`: the Swagger route says "paste the key" but no longer shows how to print it (`grep API_KEYS .env`). (usability)
- `docs/operations.md:14`: the `make up` row implies that healthy means ready to search. (correctness)
- `meta/validations/2026-12-08-0057-quick-start-to-a-first-search.md:410-412`: the fallback search answered only after the window. (brief-compliance)

### Suggestion

- `README.md:189-191`: the README never shows the brief's headline example, "address proof", working, although this run returned the bill (`docs/examples.md`). (brief-compliance)
- `docs/examples.md:41-44`: "When the line names no 'proof of address', the bill isn't returned" generalises from two runs. (correctness)
- `README.md:79`: the Quick start is far down the page. (usability)
- The README names no test command. (brief-compliance)

## Per-Lens Results

### Documentation / usability

**Summary**: A cold reviewer on Linux or WSL Ubuntu reaches a first search
as written. Requirements come first, the commands chain together, the key
extraction is sound, and the anchors resolve. The gaps are the restart
window and the doc lines that misstate it, the Windows and macOS framing,
the no-make fallback wording, and the missing step for printing the key for
Swagger. On severity: the restart window doesn't block the cold path, so it
is minor for the README, but the false line in `docs/operations.md` is a
factual error (major).

### Correctness

**Summary**: All pasted responses match the validation record. The
commands, the key extraction, the seed fallback and the code claims are
correct. One real bug: readiness trusts the stale stored `model_state`
after a restart (major 1). That also made `docs/operations.md`'s "the api
waits for it" false (major 2).

### Brief compliance

**Summary**: The README now meets the brief. The Quick start ends on the
brief's own example (`NevisWealth` returns `john.doe@neviswealth.com`), the
`POST` examples show the brief's `201` shapes plus `summary`, Swagger is at
`/docs`, and every example is a real recapture. The acceptance criteria are
met, the fallback only after the wait, and the README is at exactly 250
lines. The main risk to the evaluation is the restart window: an evaluator
who restarts gets `503` from a stack that says it is healthy. This lens
rated it major.

---
*Review generated by /review-pr (lean mode, one round)*
