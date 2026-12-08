---
date: "2026-12-08T20:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0039-client-and-email-repositories"
pr_number: 0039
pr_title: "Client and Email Repositories"
review_number: 1
verdict: COMMENT
lenses: [correctness, test-coverage, code-quality, architecture, documentation, security]
status: complete
---

## Code Review: 0039 - Client and Email Repositories

**Verdict:** COMMENT (no critical findings; 4 major, 11 minor, 2 suggestions)

The repositories are small, and every OpenSearch error is translated in one place (`opensearch_errors`). The conditional `release` is correct. Every acceptance criterion has a test that would fail if the behaviour broke. The design edits match the code. There are four major problems:
- two validation blocks don't match their output files (finding 1);
- a connection lost after a write was sent is reported as "not written" (finding 2);
- a taken email with an internationalised domain is logged unmasked, and the plan states otherwise (finding 3);
- ticket 0039 still specifies the unconditional `release(key)` (finding 4).

**The conditional `release`.**
- **Races and retries.** The `GET` is real time. The `DELETE` carries the `_seq_no` and `_primary_term` just read, so a reservation that is deleted and made again between the two calls has a new `_seq_no`. The `DELETE` then answers `409`, which `release` treats as "already released". A retry after a timed-out `DELETE` reads the reservation again: if another request now holds it, the client IDs differ and nothing is deleted. Retries are safe because the client is built with `max_retries=0` and `retry_on_timeout=False`, so each call sends exactly one request.
- **Another client's reservation.** It can't be deleted. A reservation is deleted only when it holds this client ID and is unchanged since the read. No route exposes `release`, and client IDs are UUIDs the server generates.
- **Version conflict.** A `409` on the `DELETE` returns normally. So does a document-level `404`. An index-level `404` is a `503`.
- **One gap.** A `_source` that is missing or malformed counts as "another client's" and is left in place, or it fails as a `500` (finding 7). This can't happen with the current mapping.

**Error translation.**
- Every `OpenSearchException` is `DependencyUnavailable("opensearch")` raised `from` the library's exception. This includes a `SerializationError` and a `409` on `clients/_create`. `EmailTaken` is not an `OpenSearchException`, so it passes through untranslated. That makes `clients`' `409` a `503` and never `EmailTaken`.
- `ConnectionTimeout` is caught first, so a timed-out write is `WriteOutcomeUnknown`. A timed-out read (`exists`, `release`'s `GET`) stays plain `DependencyUnavailable`.
- `is_missing_document` tells `found: false` and `result: not_found` apart from `index_not_found_exception`, so a missing index is a `503`. Without that, `exists` would report "no such client".
- The gap is a `ConnectionError` raised after the request was sent (finding 2).

**The opaque key as `_id`.** opensearch-py percent-encodes every character except `,` and `*`. So `/`, `?`, `#`, `%`, `\` and space are escaped, and the key is always one path segment on a constant alias. Every key contains `%40`, so it can never be `.` or `..`. The integration test shows `/`, `?` and `#` stored as exactly that `_id`, with the key cut at the special character absent. The unit test doesn't pin the encoding of `/` (finding 6).

**Real time.** `save` uses `refresh=wait_for`. The integration test finds the client with a `term` search straight after `save` returns, with no explicit refresh. `exists` and `release` use `GET`, which is real time by default; neither passes `realtime=false`. `reserve` needs no refresh, because `_create`'s conflict check is real time.

**The fakes.** On every shared scenario, the fakes match the repositories:
- re-reserving with the same client ID or another raises `EmailTaken`;
- a released key can be reserved again;
- `release` for another client leaves the reservation;
- releasing a missing key twice is not an error;
- opaque keys;
- `exists`;
- a duplicate `save` raises `DependencyUnavailable`.

The scenarios cannot show two things:
- the read-then-delete race, since the fake's `release` is atomic (finding 15);
- a write that fails but is applied, since `fail_if_set` raises before storing (finding 9).

Neither is a bug today. Both matter to 0040.

**The integration test edited after simplify.** The simplify commit changed two things in `tests/integration/test_repositories.py`:
- It imports `CLIENTS` and `CLIENT_EMAILS` in place of the equal literals.
- It builds `saved` from `tests.integration.helpers.client()`. That dict has a UUID id and non-empty `description`/`social_links`, and the strict `clients` mapping already accepts it in `test_client_mapping.py` and `test_indices.py`.

Neither edit can plausibly break the 12 tests. Still, the ticket's criterion "`make test-integration` passes" is shown only for the earlier file (run 69), and the record says the final file was not run (block 72). Collecting it is not enough evidence for the file being merged. `make test-integration` needs running again once the stack is free, recorded as a new file. I did not run it (finding 5).

**Validation record, blocks 47–72.**
- I compared these against their files: 59, 57, 69, the 72 note, and the summary lines of 53–56.
- Block 69 (`55 passed, 829 deselected in 87.08s`) matches file 69.
- Blocks 59 and 57 do not match (finding 1).
- The counts reconcile:
  - baseline 646/113/43 (48–50);
  - red unit 629 = 646 − 9 − 8, red component 102 = 113 − 11 (54, 56);
  - green 715/114/55 (62–64), where 715 is the plan's 714 plus the added, disclosed index-level-`404`-on-`DELETE` test;
  - 829 = 715 + 114.
- No test was lost: `test_opensearch.py` has the same 4 tests before (51) and after (61).

### Cross-Cutting Themes

- **The fakes can't express what 0040 must test** (flagged by: correctness, architecture, test-coverage). Two cases are missing: "applied, then `WriteOutcomeUnknown`", and a failure that clears on retry. Both are 0040's main compensation paths (findings 9, 15).
- **What "outcome unknown" covers** (flagged by: correctness, documentation). The code, 5.4 and the plan all equate "outcome unknown" with "timed out". The real condition is "the request may have reached OpenSearch" (finding 2).
- **Raw path encoding is proved only by the integration run** (flagged by: test-coverage, security) (finding 6).
- **Response shape checks use `.get` on what may not be a dict** (flagged by: correctness, code-quality) (finding 7).

### Tradeoff Analysis

- **Stray reservation vs duplicate email.** If every non-connect `ConnectionError` on a write counts as outcome unknown, a few more failures keep their reservation, so an email can stay blocked until someone cleans it up. Design 3.1 already accepts that cost. Treating such errors as "not written" risks a duplicate email, which the reservation exists to prevent. The first is the safer error.
- **Mask in the filter vs don't log the URL.** Extending `EMAIL` to percent-encoded domains fixes every logger. Raising the `opensearch` logger's cap hides the URL for every failure, and that loses useful diagnostics. The first is better.

### Strengths

- ✅ One translation point. `ConnectionTimeout` is caught before `OpenSearchException`, so the outcome-unknown rule is one line, and every method chains the library's cause.
- ✅ `WriteOutcomeUnknown(DependencyUnavailable)` needs no new handler. It is still a `503`, and 0040 can catch it first. Design 5.4 foresaw exactly this.
- ✅ The conditional `release` closes the unsafe "retry an unconditional delete" path the plan found. The ticket 0040 note now reads correctly.
- ✅ The two kinds of `404` are told apart, so a missing index is a `503`, not "no such client".
- ✅ The dependencies return the protocols, and the import test now covers `app.repositories`, so no repository can pull in FastAPI.
- ✅ One `SCENARIOS` tuple runs on the fakes and on `nevis-test`.
- ✅ The loopback tests are tight. They check the method, the decoded path, the exact query and the JSON body. Each error branch is checked by exception type, by `not isinstance(..., WriteOutcomeUnknown)` and by the class and status of `__cause__`.
- ✅ The implementer added and disclosed the index-level `404` on `release`'s `DELETE`, which the plan's matrix had missed.
- ✅ The design edits (2.3, 3.1 step 5, 5.4, 6.1, 6.2) match the code.

### General Findings

- 🟡 **Documentation**: Ticket 0039 still specifies `release(key)` (finding 4).
- 🔵 **Test Coverage**: Every red run was a collection failure. One test never ran red (finding 14).
- 🔵 **Correctness**: The shared scenarios can't exercise `release`'s race on the fakes (finding 15).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `meta/validations/2026-12-08-0039-client-and-email-repositories.md:356` and `:265` — Two blocks don't match their output files
**Severity**: major | **Confidence**: high (compared) | **Lens**: test-coverage

| Block | Record | File |
|---|---|---|
| 59 (`make typecheck` red), line 356 | `make: *** [Makefile:65: typecheck] Error 2` | `Error 1` (file line 23) |
| 57 (integration collection red), line 265 | `... 6 errors in 7.88s` | `... 6 errors in 7.89s` (file line 115) |

Neither line is marked as trimmed, and the recording rule says blocks are pasted unchanged. The figures don't affect any conclusion, but the record no longer matches its runs, and the differences show the lines were retyped. **Suggestion:** paste both lines again from files 59 and 57. Compare every block with its file mechanically before committing the record.

---

### 2. `app/repositories/opensearch.py:16-19` — A connection lost after a write was sent is reported as plain `DependencyUnavailable`
**Severity**: major | **Confidence**: medium | **Lens**: correctness

Only `ConnectionTimeout` becomes `WriteOutcomeUnknown`. opensearch-py's aiohttp connection turns every other transport failure into `ConnectionError`. That includes `ServerDisconnectedError` and a reset after the body was sent, for example when OpenSearch restarts mid-request or closes an idle keep-alive socket. Such a write may have been applied. 0040 compensates on every failure except outcome unknown, so the sequence is:
1. A `save` whose connection drops after OpenSearch stored the client gets a plain `DependencyUnavailable`.
2. 0040 releases the reservation.
3. The client is stored but has no reservation.
4. The next `POST` with that email gets a `201`: a duplicate email.

A stray reservation is the accepted worst case (3.1); a duplicate is not. **Suggestion:** on `write=True`, treat a `ConnectionError` as `WriteOutcomeUnknown` unless nothing was sent. A connect-phase failure, such as `error.info` being an `aiohttp.ClientConnectorError`, means nothing was sent. Alternatively, treat every non-timeout `ConnectionError` on a write as outcome unknown; a refused connection then only keeps a reservation. Add a loopback case that closes the socket after reading a write. In 5.4, write "a write whose outcome is unknown" rather than "a timed-out write".

---

### 3. `app/repositories/emails.py:27-29` and `meta/plans/2026-12-08-0039-client-and-email-repositories.md:158-161` — A taken email with an internationalised domain is logged unmasked
**Severity**: major | **Confidence**: high (regex read; not probed) | **Lens**: security, documentation

opensearch-py logs every failed request at `WARNING` with its URL. That includes the normal `409` on a taken email and the `404` on `release`'s `GET`. `email_key` keeps an IDN domain in Unicode (3.1), so the URL holds, for example, `/client-emails/_create/zo%C3%AB%40b%C3%BCcher.de`.

`EMAIL` in `app/logging/redaction.py:36-39` allows `%` only in the local part. Its domain is `[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}`, and `b%C3%BCcher.de` can't match it. `USERINFO` needs a literal `@`. So the whole address reaches the log in a form anyone can decode. A Unicode local part with an ASCII domain is masked.

The plan's "Logs." paragraph says every key "is ASCII with `%40`, which the redaction filter's email pattern masks … Nothing new to add". That is false, and 0040's "no part of the email unmasked" criterion relies on it. **Suggestion:** let each domain label in `EMAIL` contain `%XX` escapes, for example `(?:[A-Za-z0-9-]|%[0-9A-Fa-f]{2})+`. Add a redaction test for `zo%C3%AB%40b%C3%BCcher.de` and for opensearch-py's failed-request line. Correct the plan paragraph. If this is left to a follow-up, the plan must say so, and so must 0040.

---

### 4. `meta/tickets/0039-client-and-email-repositories.md:45` (general) — The ticket still specifies the unconditional `release(key)`
**Severity**: major | **Confidence**: high | **Lens**: documentation

The ticket says "`release(key)`: deletes the reservation; a missing one isn't an error". The plan changed the interface on purpose to `release(key, client_id)`, which deletes only while the reservation holds that client ID and treats a `409` as already released. The code, design 2.3 and ticket 0040 were all updated; this ticket was not. It is the requirement of record that 0040 cites, and as written it describes the unsafe retry. **Suggestion:** under rule 7, update the requirement to `release(key, client_id)` with its condition. Add one line saying a timed-out write raises `WriteOutcomeUnknown`, a `DependencyUnavailable`. List the change in the end summary.

---

### 5. `tests/integration/test_repositories.py:49` and `meta/validations/...:659` — The integration file was changed after its only run
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage, documentation

Simplify replaced the literals with `CLIENTS`/`CLIENT_EMAILS` and built `saved` from `helpers.client()`. The final file was only collected (72). The Phase 2 statement "All 55 integration tests pass" and run 69 describe the earlier version. The edits are low risk (see the summary), but collecting the file doesn't show that the acceptance criterion holds for the file being merged. **Suggestion:** run `make test-integration` again once the stack is free and record it as file 73. Until then, note on block 69 that it predates the simplify edits.

---

### 6. `tests/unit/test_repositories.py:161-165` — The test doesn't prove that `/` is encoded in the raw path
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage, security

The test compares `unquote(raw_path)` with `/client-emails/_create/{key}` and checks that the raw path has no `?` or `#`. An unencoded `/client-emails/_create/a/b@x.com` unquotes to the same string, so a regression in the encoding of `/` passes the unit suite. **Suggestion:** also assert that `raw_path.removeprefix("/client-emails/_create/")` contains no `/`.

---

### 7. `app/repositories/emails.py:43-47` — A malformed `_source` or answer is "another client's" or a `500`, not `unexpected response`
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, code-quality

`found.get("_source", {}).get("client_id")` treats a missing `_source` or `client_id` as held by another client. `release` then returns while the reservation may still be this client's, and 0040 won't log a stray reservation. A `_source` of `null`, or an answer that isn't a dict, raises `AttributeError`, an unlogged `500`. The checks beside it call `unexpected()` (`503`). This is contrived with the current mapping. **Suggestion:** require `_source` to be a dict with a string `client_id`, and otherwise call `unexpected()`.

---

### 8. `tests/unit/test_repositories.py:313` — A missing `_primary_term` and a non-JSON `404` are untested
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

The unexpected-answer case drops only `_seq_no`, so removing `or not isinstance(term, int)` survives every test. Removing the `isinstance(info, dict)` guard in `is_missing_document` survives too. Coverage shows 100% because short-circuit operands aren't branches. **Suggestion:** add `_primary_term=None` to the parametrised cases. Optionally add a text-body `404` on `exists` that expects `DependencyUnavailable`.

---

### 9. `tests/fakes.py:68-94` — The fakes fail only permanently, and only before storing
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, architecture, test-coverage

`fail_if_set` raises on every call and before any state changes. The fakes can't express a write that is applied and then raises `WriteOutcomeUnknown` (0032 found such a create stored 2 s later). They also can't express a `release` that fails once and then succeeds. 0040's outcome-unknown and bounded-retry paths need both. **Suggestion:** when 0040 needs it, accept a sequence per method (reusing `Script`) and an "applied, then raise" option. Otherwise, note in 0040's plan that it extends the fakes.

---

### 10. `app/repositories/opensearch.py:7` — Repositories import from `app.services`, which 6.2's layer diagram doesn't show
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

6.2 draws `routes → services → repositories`. Once 0040's service imports `EmailTaken`, the two packages depend on each other. There is no cycle today because `errors.py` is a leaf, but nothing keeps it a leaf. **Suggestion:** state in 6.2 that `app/services/errors.py` is a shared leaf any layer may import.

---

### 11. `app/repositories/clients.py:19-26` — `self.client` (`AsyncOpenSearch`) clashes with the `client: Client` argument
**Severity**: minor | **Confidence**: high | **Lens**: code-quality

`self.client.create(..., id=client.id, body=client.model_dump())` uses one name for the connection and for the record. **Suggestion:** rename the attribute to `self.opensearch`, matching `StartupContext.opensearch`, and update `test_the_repositories_use_the_startup_client`.

---

### 12. `meta/research/2026-12-01-search-api-architecture.md:1000-1006` — 5.4 doesn't mention the benign `404`s and `409`
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

5.4 says every OpenSearch failure is `DependencyUnavailable` except the reservation's `ConflictError`. Three error answers are in fact normal returns:
- a document-level `404` on `exists`, which returns `False`;
- a document-level `404` on `release`;
- a `409` on `release`'s conditional delete.

**Suggestion:** add: "`exists` and `release` treat a missing document's `404`, and `release` a `409` on its conditional delete, as not there or already released (2.3)."

---

### 13. `tests/unit/test_repositories.py:270` — The timed-out-delete case needs the `GET` to finish within 0.1 s
**Severity**: minor | **Confidence**: low | **Lens**: test-coverage

The whole client runs with a 0.1 s timeout, so the first `GET`, on a fresh connection, must answer in time. Only then does the slow `DELETE` give `WriteOutcomeUnknown`. On a loaded host the `GET` gives plain `DependencyUnavailable` and the test fails. **Suggestion:** raise the timeout (for example 0.3 s) and keep only the `DELETE` well beyond it.

---

### 14. General — Every red run was a collection failure, and one test never ran red
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

Runs 53–59 fail at import or collection, as the plan expected, so no new test was seen failing on an assertion. `test_a_missing_index_on_release_s_delete_is_unavailable` was added after the red run and never ran red. The validation discloses this. **Suggestion:** name the exception in the PR doc's list of failing tests.

---

### 15. General — The shared scenarios can't exercise `release`'s race on the fakes
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

The fake's `release` is one atomic check. The real `GET`-then-conditional-`DELETE` race, answered with a `409`, is covered only by the loopback unit test. The effect is the same, so this is not a bug. But "the fakes behave like the repositories" holds for sequential use only, and 0040's parallel test on the fakes won't reach this path. **Suggestion:** say so in 0040's plan.

---

### 16. `app/repositories/clients.py:32-41` — A bare `raise` relies on the surrounding `with` to become a `503`
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

In `exists` and twice in `release`, a non-document `NotFoundError` is re-raised and only translated because the `try` sits inside `opensearch_errors`. If a later edit swaps the nesting, these become `500`s. **Suggestion:** optionally, give `app/repositories/opensearch.py` one helper that owns the `with`/`try`/`is_missing_document` pattern.

---

### 17. `app/repositories/opensearch.py:29-30` — `unexpected()` hides that it raises
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

**Suggestion:** have it return the exception, and write `raise unexpected_response()` at each call site.

## Per-Lens Results

### Correctness

**Summary**: The conditional `release` is sound under races and retries and can't delete another client's reservation. Only a timeout counts as outcome unknown, so a connection lost after a write was sent is misreported. The fakes match the repositories on every scenario but can't model a write that is applied and then fails.

**Strengths**: real-time `GET` and conditional `DELETE`; a `409` or missing document means already released; the two kinds of `404` are told apart; `EmailTaken` passes through the translation, and a `409` on `clients` is a `503`; `wait_for` and the `GET`s are real time; one request per call.

**Comments**: finding 2 (major), finding 7 (minor, merged), finding 9 (minor, merged).

**General Findings**: finding 15 (minor).

### Test Coverage

**Summary**: Every acceptance criterion has a test that would fail if the behaviour broke, and few mutants survive. The validation record has two retyped lines. Smaller gaps: the encoding of `/`, a missing `_primary_term`, and the integration file that was only collected after simplify.

**Strengths**: the criteria map one to one to tests; tight request assertions; error branches checked by type and cause; an added test for the index-level `404` on the `DELETE`; no test lost in the helper move; the counts reconcile.

**Comments**: finding 1 (major), finding 5 (minor, merged), finding 6 (minor, merged), finding 8 (minor), finding 13 (minor), finding 9 (merged; suggestion in this lens).

**General Findings**: finding 14 (minor).

### Code Quality

**Summary**: No bugs. One clear translation point. The naming clash and some implicit control flow are the only points.

**Strengths**: one translation module; `NoReturn` lets mypy see `unexpected()`; small methods.

**Comments**: finding 11 (minor), finding 7 (minor, merged), finding 16 (suggestion), finding 17 (suggestion).

### Architecture

**Summary**: Clean protocol boundary. The dependencies return protocols, so `app/api/dependencies.py` is the composition root. The repositories import from `app.services.errors`, which the 6.2 diagram doesn't show. The fakes will need extending for 0040.

**Strengths**: `WriteOutcomeUnknown` is the planned extension point; `EmailTaken` lives with its protocol; the import test now covers `app.repositories`; the shared scenarios.

**Comments**: finding 10 (minor), finding 9 (minor, merged).

### Documentation

**Summary**: The design and ticket 0040 edits match the code, and the record's counts reconcile. Ticket 0039 is stale, and the plan's logging claim is false. 5.4 doesn't mention the benign `404`/`409`, and the Phase 2 integration statement covers an earlier file.

**Strengths**: 2.3, 3.1, 5.4, 6.1 and 6.2 describe the code exactly; ticket 0040's false "idempotent" note was fixed; the record says openly that the final integration file was not run.

**Comments**: finding 3 (major, merged), finding 5 (minor, merged), finding 12 (minor).

**General Findings**: finding 4 (major).

### Security

**Summary**: The key is always one path segment on a constant alias, and `release` can't be abused. A taken email with an IDN domain reaches the `WARNING` log unmasked.

**Strengths**: percent-encoding of every special character; constant aliases checked against `MAPPINGS`; `release` is internal, and its condition holds; client IDs are UUIDs the server generates.

**Comments**: finding 3 (major, merged), finding 6 (minor, merged).
