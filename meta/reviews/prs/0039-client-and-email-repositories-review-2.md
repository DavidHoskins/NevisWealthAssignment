---
date: "2026-12-08T23:30:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0039-client-and-email-repositories"
pr_number: 0039
pr_title: "Client and Email Repositories"
review_number: 2
verdict: COMMENT
lenses: [correctness, security, test-coverage, code-quality, documentation]
status: complete
---

## Code Review: 0039 - Client and Email Repositories (round 2)

**Verdict:** COMMENT (no critical findings; 2 major, 10 minor, 7 suggestions)

All four of round 1's majors are resolved, and so are most of its minors. The outcome-unknown rule is correct. The resend fix works, and its guard test is sound for the installed aiohttp. The validation record now matches its runs. Two new majors need fixing before the merge:
- **Finding 1.** The widened email pattern backtracks cubically. One unauthenticated request with a path of about 3 KB blocks the event loop for about 9 s. I measured this.
- **Finding 2.** Design 6.5 still describes the old email pattern.

**Round 1's majors.**
- **Finding 1 (retyped blocks): resolved.** Block 57 now reads `7.89s` and block 59 reads `Error 1`, both matching their files. A comparison script (blocks 88 and 91) now checks every block 47–90 mechanically.
- **Finding 2 (a dropped write reported as "not written"): resolved.** A write's `ConnectionError` is `WriteOutcomeUnknown` unless nothing was sent. The fix also found and turned off aiohttp's silent resend, which on its own could have stored a write twice.
- **Finding 3 (IDN email unmasked): resolved.** `zo%C3%AB%40b%C3%BCcher.de` is masked as `z***@b%C3%BCcher.de`, both in the filter and in opensearch-py's failed-request line. The plan's "Logs." paragraph was corrected. The fix brought finding 1 of this round.
- **Finding 4 (ticket specified `release(key)`): resolved.** Ticket 0039 now specifies `release(key, client_id)` with its condition, and adds the `WriteOutcomeUnknown` requirement.

**Round 1's minors.**
- **Resolved:**
  - 5: block 90 is a full `make test-integration` on the final files, 55 passed;
  - 6: `/` in the raw path is now pinned;
  - 7 and 8: `mapping()`, `_primary_term`, the `_source` cases and a non-JSON `404`;
  - 12: 5.4 now names the benign `404`/`409`;
  - 13: the timeout is now 0.3 s against a 1 s sleep.
- **Not addressed, and not recorded as declined:**
  - 11: `self.client` clashes with the `client: Client` argument (suggestion S3);
  - 16 and 17: these can stay closed. The non-JSON-`404` and missing-index tests now pin the nesting, and `unexpected()` is typed `NoReturn`.
- **Deferred to 0040, still open as notes:** 9, 10, 14 and 15.

**The new `opensearch_errors` rule: correct, and complete on the safe side.**
- **`info` is always the aiohttp exception.** opensearch-py's `AIOHttpConnection` wraps every aiohttp exception as `ConnectionError("N/A", str(e), e)` or as `ConnectionTimeout`.
- **A `ClientConnectorError` means nothing was sent.** Its subclasses are raised only while connecting or during the TLS handshake, before any request byte is written: DNS, proxy, `ClientConnectorSSLError` and `ClientConnectorCertificateError` (probes 73 and 74).
- **The rule holds only because the resend is off.** Otherwise a refused reconnect after a sent first attempt would surface as `ClientConnectorError`. With `_retry_connection = False`, a connector error always belongs to the only attempt.
- **The one gap is conservative.** A connect that stalls until the total timeout is a `ConnectionTimeout` whose `info` is a timeout, not a connector error. On a write, that is outcome unknown although nothing was sent. 8.7's stale-address hang is this case. It keeps a reservation it could release, which is the safe error. The design's wording should say so (finding 3).
- **A malformed `2xx` on a write is a separate, contrived gap** (finding 7).

**`SingleAttemptConnection`.**
- **Effective.** aiohttp 3.14.5 reads `self._retry_connection` on every request (client.py:739–740). It retries `ClientOSError`/`ServerDisconnectedError` for idempotent methods (GET, PUT, DELETE) whether or not the connection was reused. `_retry_connection` is in `ClientSession.ATTRS`, so setting it raises no `DeprecationWarning`, and aiohttp's own `test_utils` sets it the same way. opensearch-py's session factory doesn't await, so no request can use the session before the flag is set.
- **Is the test sound? Yes, for the installed aiohttp.** In red run 81 the resent `PUT` was answered `created`, and the test failed with `DID NOT RAISE ConnectionError`. The test drops a request on a fresh connection. If a later aiohttp resends only on reused connections, the test would pass with or without the override (finding 9).
- **Is the trade-off stated? No.** A request on a pooled keep-alive connection that OpenSearch has just closed is no longer resent. A read becomes a `503`; a write becomes `WriteOutcomeUnknown`, which leaves a stray reservation. The design, plan and validation say nothing of this. The reliance on a private attribute appears only in the validation narrative (finding 4).
- **Is there a public alternative? None found.** aiohttp has no constructor or request option for this. Subclassing `ClientSession` is deprecated. `force_close` or `keepalive_timeout` would not help, because run 81 shows the resend on a fresh connection too. The private attribute, pinned by `uv.lock` and guarded by a test, is the right choice.

**Percent-encoded email masking (0026's code).**
- **Over-masking is cheap.** Only the local part is replaced; group 2, the domain, is copied back verbatim. Probed examples:
  - `GET /p?redirect=a%40b.c%2Fd` → `redirect=a***@b.c%2Fd`;
  - `id=abc%40def.%3D%3D` → `id=a***@def.%3D%3D`;
  - `doc-123%40v2.%20%20` → `d***@v2.%20%20`.

  These are non-emails that lose readability, never information. Ordinary IDs (UUIDs, request IDs) contain no `%40` and are untouched.
- **The real problem is performance** (finding 1).

**The new `mapping()` checks.** They are correct.
- Every answer is checked to be a dict before `.get` is used on it.
- `release` requires a dict `_source`, a string `client_id`, and integer `_seq_no` and `_primary_term`.
- A malformed reservation is now `unexpected response` (`503`). Before, it was "another client's" or an `AttributeError` (`500`).
- Ten parametrised cases pin these checks, among them a non-dict answer for each of the four calls.
- The name clashes with "index mapping" (suggestion S2).

**Validation blocks 73–91.**
- **Spot-checked against `scratchpad\laneA\out\`:**
  - 81: `17 failed, 718 passed`;
  - 83: `849 passed, 55 deselected in 43.86s`;
  - 84–86: 735 / 114 / 55 collected;
  - 90: `55 passed, 849 deselected in 86.80s`, including the 12 repository tests;
  - 91: the compare script.

  All match. The test-coverage lens compared every block 73–90 by hand and found no differences outside the marked trims. The compare script's runs 88 and 91 agree.
- **Counts reconcile.**
  - Unit: 715 → 735, which is +20 = 3 + 2 + 9 + 2 + 3 + 1. Of these, `test_repositories.py` gained 16 (53 → 69), `test_opensearch.py` 1 (4 → 5) and `test_redaction.py` 3.
  - Totals: component 114, integration 55, 849 = 735 + 114, 904 in all.
- **Red before green.** Red runs 76 and 81 used the old production code, and green run 83 came after the code. No test was lost or weakened.
- **One claim in the prose goes beyond its block** (finding 10).

### Cross-Cutting Themes

- **The cost and fragility of turning off the resend are undocumented** (flagged by: correctness, documentation, code-quality). The fix is right, but nothing in the design says that a stale pooled connection now fails the request, or that the fix depends on a private aiohttp name (finding 4).
- **"Never made" vs "timed out"** (flagged by: correctness, documentation). The code takes the safe side, but 3.1 and 5.4 overlap: a connect timeout is both (finding 3).
- **The redaction fix has knock-on effects** (flagged by: security, documentation). It brought a performance regression (finding 1) and left the design's pattern description stale (finding 2).

### Tradeoff Analysis

- **Masking reach vs cost.** Allowing `%XX` in the domain is what masks IDN keys. Allowing `%40` in particular adds nothing, because a domain never contains `@`, and it is what makes the pattern cubic. Excluding it (`%(?!40)`) keeps every masked case. I probed this: the two IDN cases and `jane.doe%40neviswealth.com` are still masked, and the cost returns to the pre-change quadratic.
- **Resend off vs resend on.** With the resend on, a dropped write can be stored twice, and the reservation exists to stop exactly that. With it off, a stale keep-alive race now and then gives a `503` or a stray reservation. Off is the safer error; it only needs writing down.

### Strengths

- ✅ The outcome-unknown rule is one expression, and both directions are tested. `test_a_refused_connection_is_unavailable` fails if the connector check is removed. `test_a_dropped_read_is_unavailable` fails if `write and` is removed.
- ✅ Round 1's fix uncovered aiohttp's silent resend of idempotent requests. That resend reproduced the duplicate-email path. It was fixed at the bootstrap, beside `max_retries=0`, so "one request per call" lives in one function.
- ✅ The drop tests check the request count before the error type, so a resend can't hide behind the right exception.
- ✅ `mapping()` and the `NoReturn` `unexpected()` keep every response-shape check to one line, and they all fail the same way.
- ✅ The record is now checked by a script. It discloses which new tests passed from the start because they pin existing behaviour.
- ✅ Ticket 0039, ticket 0040, the plan's "Logs." paragraph and 5.4 now match the code.

### General Findings

- 🟡 **Documentation, security**: Design 6.5 still describes the old email pattern (finding 2).
- 🔵 **Documentation**: 8.7 describes outcome unknown as timeout-only, and for reads too (finding 5).
- 🔵 **Documentation**: No document says what 0040 does when `reserve` itself is outcome unknown (finding 12).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `app/logging/redaction.py:36-41` — `%40` as a domain character makes `EMAIL` cubic; one unauthenticated request blocks the event loop for seconds
**Severity**: major | **Confidence**: high (measured) | **Lens**: security, performance

`DOMAIN_CHAR` accepts any `%XX`, `%40` included. On text such as `a%40a%40a%40…` with no TLD, the pattern backtracks in three nested ways:
- every `\b` is a possible start;
- from each start, the greedy local part backtracks to every `%40`;
- from each `%40`, `DOMAIN_CHAR+` now runs to the end of the text, where before it stopped at the next `%`.

| Input | old pattern | new pattern |
|---|---|---|
| `"a%40" * 250` (1 KB) | 0.006 s | 1.17 s |
| `"a%40" * 500` (2 KB) | 0.022 s | 9.1 s |
| `"a%40" * 1000` (4 KB) | 0.087 s | 72.5 s |

Probe output: `scratchpad\laneA\out\rv2-redos-2.txt`.

**This is reachable without authentication.** `RequestIdMiddleware` logs `"Request handled"` at INFO with `scope["path"]`, which is percent-decoded, for every request, `404`s and `401`s included. The JSON handler is a synchronous `StreamHandler`, so the filter runs on the event loop. A request for `GET /a%2540a%2540…` decodes to `/a%40a%40…`. Through the real `RedactionFilter` and `configure_logging("INFO", …)`, a path of 1.5 KB took 1.1 s, and one of 3 KB took 8.9 s (`out\rv2-path.txt`). uvicorn accepts request lines far longer than that. The old pattern was quadratic on the same input: 0.09 s at 4 KB.

**Suggestion:**
1. Exclude `%40` from the domain: `DOMAIN_CHAR = r"(?:[A-Za-z0-9-]|%(?!40)[0-9A-Fa-f]{2})"`, and the same in `TLD_CHAR`. Probed: `"a%40" * 4000` (16 KB) then takes 2.8 s, back to the old quadratic shape. Every masked case still masks.
2. Optionally, bound the repeats to make the pattern linear: a local part of `{0,63}` and labels of `{1,63}`. This also removes the quadratic behaviour 0026 already had.
3. Add a timing test, for example `scrub("a%40" * 2000)` under 0.5 s.

---

### 2. `meta/research/2026-12-01-search-api-architecture.md:1295-1297` (general) — Design 6.5 still describes the old email pattern
**Severity**: major | **Confidence**: high | **Lens**: documentation, security

6.5 says emails are masked with "a domain with a dot and a final label of two or more letters". After 697e5e4, every domain label and the TLD may also be `%XX` escapes. `a%40%D0%BF%D1%80.%D1%80%D1%84` is masked, and its final label has no letters. 6.5 is the specification of record for what the filter masks, and 0040's "no part of the email unmasked" criterion relies on it.

**Suggestion:** under rule 7, write: "a domain with a dot whose labels are ASCII letters, digits, `-` or `%XX` escapes (other than `%40`, if finding 1's fix is taken), ending in a label of two or more letters or escapes (an IDN domain as opensearch-py percent-encodes it, 0039)". The README bullet (around lines 142–143) can say the same.

---

### 3. `meta/research/2026-12-01-search-api-architecture.md:507-511` and `:1011-1013` — A connect timeout on a write is outcome unknown, although nothing was sent
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, documentation

3.1 says "a connection that was never made is not [outcome unknown]". 5.4 says "a write whose connection was never made (refused, or a DNS failure: aiohttp's `ClientConnectorError`)" is plain `DependencyUnavailable`. But opensearch-py sets only `ClientTimeout(total=…)`. A connect that stalls is a `ConnectionTimeout` whose `info` is a timeout, so on a write it is `WriteOutcomeUnknown`. 8.7's stale-address hang after OpenSearch stops is this case, and 0040 would keep a reservation it could release.

The code errs on the safe side, and 5.4 also says every timed-out write is unknown. So this is overlapping wording, not a bug. Also, the parenthetical is incomplete: `ClientConnectorError` covers proxy and TLS/certificate failures at connect as well.

**Suggestion:** write "a write that failed while connecting (aiohttp's `ClientConnectorError`: refused, DNS, proxy or TLS) is plain `DependencyUnavailable`; any timeout on a write, even while connecting, is `WriteOutcomeUnknown`, since the two can't be told apart". Make the matching change in 3.1.

---

### 4. `meta/research/2026-12-01-search-api-architecture.md:1161-1163` and `app/bootstrap/opensearch.py:11-14` — The cost of turning off the resend, and its dependence on a private attribute, aren't in the design
**Severity**: minor | **Confidence**: high | **Lens**: correctness, documentation, code-quality

6.2 says only that aiohttp's resend is turned off. It doesn't say what that costs: a request sent on a pooled connection that OpenSearch has just closed (an idle close, or a restart) now fails. A read becomes a `503`. A `save` or `reserve` becomes `WriteOutcomeUnknown`, which leaves a stray reservation. The race is rare: aiohttp discards connections whose FIN has already arrived, and OpenSearch has no idle close by default. Still, an occasional `503` after a restart would look unexplained.

The fix sets `ClientSession._retry_connection`, a private name. aiohttp is a transitive dependency, pinned only by `uv.lock`. If aiohttp renamed the attribute, the assignment would silently create an unused attribute. That reliance is recorded only in the validation (around line 1059), and the plan doesn't mention `SingleAttemptConnection` at all.

**Suggestion:** extend 6.2: "… turned off (0039) through aiohttp's private `ClientSession._retry_connection` (no public setting; `test_a_dropped_connection_is_not_resent` fails if an upgrade undoes it), so a request on a pooled connection OpenSearch has just closed fails (`503`, or outcome unknown for a write) instead of being sent twice". Add the matching limit to 8.7.

---

### 5. `meta/research/2026-12-01-search-api-architecture.md:1883-1892` (general) — 8.7 describes outcome unknown as timeout-only, and for reads too
**Severity**: minor | **Confidence**: high | **Lens**: documentation

There are two problems:
- 8.7 says "a client save that times out keeps its email reservation". Since round 1, a save that lost its connection after sending does too.
- It says "request-time code treats a `ConnectionTimeout` as 'outcome unknown'". That is true only for writes: a timed-out read is plain `DependencyUnavailable`.

**Suggestion:** write "a client save that times out or loses its connection after sending keeps its reservation", and "treats a timed-out or dropped write as outcome unknown".

---

### 6. `meta/plans/2026-12-08-0039-client-and-email-repositories.md:30-38` — The plan's Errors overview still equates outcome unknown with a timeout
**Severity**: minor | **Confidence**: high | **Lens**: documentation

The Errors bullet, the routine decision ("every write raises it on a timeout") and the sketch (`except ConnectionTimeout`) all predate round 1. The bullet lists a refused connection among "every other failure", which is still right, but it lists no dropped write. The "Logs." paragraph got a "Fixed in review round 1" note; these passages didn't.

**Suggestion:** add a matching one-line note to the Errors bullet. It should cover a dropped write as unknown, `ClientConnectorError` as nothing sent, and the resend turned off in `build_opensearch`.

---

### 7. `app/repositories/clients.py:34-35` and `app/repositories/emails.py:37-38` — A write answered `2xx` with a malformed body is reported as "not written"
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

In `save` and `reserve`, a `2xx` without `result: created`, or one whose body isn't a dict, goes to `unexpected()`, which raises plain `DependencyUnavailable`. A `2xx` whose body isn't valid JSON gives a `SerializationError`, which also becomes plain `DependencyUnavailable`. OpenSearch answered `2xx`, so the write was most likely applied, yet 0040 would release the reservation. Only a misbehaving proxy would cause this, so it is contrived.

**Suggestion:** either raise `WriteOutcomeUnknown` for a malformed `2xx` on a write (pass `write` to `unexpected`/`mapping`, and treat `SerializationError` as unknown when `write=True`), or state the limit in 5.4.

---

### 8. `app/logging/redaction.py:39` — `~` and `*` in a local part leave its prefix unmasked in opensearch-py's URL log
**Severity**: minor | **Confidence**: high | **Lens**: security

opensearch-py leaves `*` unencoded in a path segment, and `quote` never encodes `~`. email-validator accepts both, but the local class `[A-Za-z0-9._%+-]` excludes them. A taken `john.smith~work@gmail.com` is logged on the `409` as `john.smith~w***@gmail.com`. 6.5 already documents the local-part character set, so this is a known limit. What 0039 changes is that the key now routinely reaches a WARNING line.

**Suggestion:** add `~` and `*` to the local class, and add a test row for `GET /k/a~b%40x.com`.

---

### 9. `tests/unit/test_opensearch.py:68-83` — The resend guard relies on aiohttp resending on a fresh connection
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

The dropped `PUT` is the first request on a new connection. The test fails without the override (run 81) only because aiohttp 3.14.5 resends on any connection. If a later aiohttp resends only on reused connections, as RFC 9112's guidance suggests, the test would pass with or without the override. Pooled writes, the production case, would then be resent again unnoticed.

**Suggestion:** send a successful `GET` first, so that the dropped `PUT` reuses the pooled connection. Then assert `seen == ["GET", "PUT"]`.

---

### 10. `meta/validations/2026-12-08-0039-client-and-email-repositories.md:691-695` — The prose claims more than block 74 shows
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

The narrative says block 74 "shows that aiohttp raises the `ClientConnector*` errors only in `connector.py`". Block 74 greps `connector.py` alone, so it can't show the errors aren't raised anywhere else. The conclusion is right (the correctness lens checked it), but the cited block doesn't support "only".

**Suggestion:** reword it as "74 shows `connector.py` raises them while opening the connection", or record a package-wide grep as a new file.

---

### 11. `meta/validations/2026-12-08-0039-client-and-email-repositories.md:1047-1052` — The dropped-write tests never failed for their own reason
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

The dropped-write tests failed for other reasons in both red runs:
- in run 76, on a `500` caused by the resend;
- in run 81, on the request count.

`opensearch_errors` and `SingleAttemptConnection` then changed together. By reasoning the test catches a revert: with the resend off, the old code gives plain `DependencyUnavailable` and the `isinstance` check fails. But no run shows it. The record discloses the cases that passed from the start; this one isn't among them. It is the same kind of gap as round 1's finding 14.

**Suggestion:** state in the record or PR doc that the red reason was the resend.

---

### 12. `meta/tickets/0040-create-client-endpoint.md:99-103` (general) — No document says what 0040 does when `reserve` itself is outcome unknown
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

5.4 says `reserve` raises `WriteOutcomeUnknown`, but 3.1 and 0040 cover only an unknown-outcome save. If a `reserve` is applied and then dropped, a reservation holding this client ID may exist with no client.

**Suggestion:** add one line to 0040 and to 3.1 step 3. Either "release it (safe: conditional on this client ID) with the bounded retry, then `503`", or state that it is accepted as a stray reservation and logged.

---

### S1. `app/bootstrap/opensearch.py:14` — Replace `cast` with a narrowing `assert`
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

`assert self.session is not None; self.session._retry_connection = False` lets mypy check the type and drops two imports.

---

### S2. `app/repositories/opensearch.py:35-38` — `mapping()` clashes with "index mapping"
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

`MAPPINGS` and the design already use "mapping" for OpenSearch index mappings. **Suggestion:** rename the helper `json_object()` or `expect_dict()`.

---

### S3. `app/repositories/clients.py:23-31` — Round 1's finding 11 is still open: `self.client` beside `client: Client`
**Severity**: suggestion | **Confidence**: high | **Lens**: code-quality

**Suggestion:** rename it `self.opensearch` in both repositories, matching `StartupContext.opensearch`. Otherwise, record the decision to keep it.

---

### S4. `tests/unit/test_opensearch.py:68-76` — The socket-abort code is duplicated with `Loopback`'s `DROP`
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

**Suggestion:** add `drop(request)` to `tests/unit/loopback.py` and call it from both places.

---

### S5. `tests/unit/test_repositories.py:31-34` — `Reply = tuple[int, Any] | object` checks nothing
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

**Suggestion:** make `SLOW`/`DROP` members of an `Enum`, so that mypy checks the parametrised replies and the `isinstance` assertion goes away.

---

### S6. `tests/unit/test_repositories.py:56-59` — `without_source()` duplicates what `reservation()` could do, and two ids misdescribe their cases
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

The ids `release-no-seq-no` and `release-no-primary-term` set the value to `None`; they don't remove the key. **Suggestion:** rename them `…-null-…`, or give `reservation` a `drop=` argument and use it for all three missing-key cases.

---

### S7. General — Record the dispositions of round 1's findings 11, 16 and 17
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

The tests now pin 16, and 17 is moot because `unexpected()` is typed `NoReturn`. **Suggestion:** add a one-line "considered, not changed" entry for each to the round 2 fixes.

## Per-Lens Results

### Correctness

**Summary**: Both of round 1's correctness fixes are sound. Every `ClientConnectorError` subclass is raised before any request byte is written. `_retry_connection = False` is effective, and the guard test is real. What remains is on the safe side or contrived: a connect timeout counts as unknown, the resend trade-off isn't stated, and a malformed `2xx` on a write is reported as "not written".

**Strengths**: `info` is always the aiohttp exception; the connector rule depends on the resend being off, and the guard test pins that; the flag is set before any request; there is no public alternative; `mapping()` closes round 1's finding 7; the red counts reconcile (17 failures in run 81).

**Comments**: finding 3 (minor, merged), finding 4 (minor, merged), finding 7 (minor).

### Security

**Summary**: Round 1's leak is fixed. Over-masking costs little, because the domain is copied back verbatim. But `%40` as a domain character makes the pattern cubic, and one unauthenticated request can reach it through the request log. The local part still lacks `~` and `*`. The design's description of the pattern is stale.

**Strengths**: the greedy local part never swallows a later real address; hex escapes match in either case; an all-escape TLD is masked; the end-to-end test uses opensearch-py's real WARNING format; the key is still one opaque segment on a constant alias.

**Comments**: finding 1 (minor in the lens, raised to major after I measured it and confirmed the unauthenticated path), finding 8 (minor), finding 2 (major, merged).

### Test Coverage

**Summary**: No test was lost or weakened. Blocks 57, 59 and 73–90 match their files outside the marked trims. Counts reconcile: 715 → 735 unit, and 904 in all. Red run 81 proves that the resend guard works with aiohttp 3.14.5. The rest is minor: the guard depends on aiohttp resending on a fresh connection, and the dropped-write tests never failed for their own reason.

**Strengths**: blocks match; block 90 closes round 1's finding 5; the connector rule is tested both ways; the unexpected-answer cases kill round 1's mutants; the timeouts have a 0.7 s margin; each fix was red before green.

**Comments**: finding 9 (minor), finding 11 (minor).

### Code Quality

**Summary**: Clean. The outcome-unknown rule is one expression, `mapping()` makes every shape check fail the same way, and `SingleAttemptConnection` is the smallest available fix. The only points are small simplifications and naming.

**Strengths**: the override touches only the session factory; the whole "one request per call" policy sits in one function; `mapping()` and the `NoReturn` `unexpected()` work together; the `Loopback` sentinels keep the failure tests data-driven.

**Comments**: finding 4 (merged), S1–S7 (suggestions).

### Documentation

**Summary**: Round 1's documentation majors (3, 4) and minor 12 are resolved, and the round 1 narrative matches its blocks. Design 6.5 is stale. 3.1/5.4 overlap on connect timeouts. 8.7 and the plan's Errors bullet still describe a timeout-only rule. The resend's cost and its private-attribute dependency aren't in the design.

**Strengths**: ticket 0039 specifies `release(key, client_id)` and `WriteOutcomeUnknown`; the plan's "Logs." paragraph matches the code; 5.4 names the benign `404`/`409`; the resend discovery is well explained in the validation.

**Comments**: finding 3 (merged; major in the lens, recorded as minor because the code takes the safe side and 5.4 also says every timed-out write is unknown), finding 4 (merged), finding 6, finding 10, finding 12 (minor).

**General Findings**: finding 2 (major), finding 5 (minor).
