---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0062-trade-offs-and-next-steps (f3c7989...HEAD)"
pr_number: 0062
pr_title: "Trade-offs and Next Steps Document"
review_number: 1
verdict: COMMENT
lenses: [correctness, documentation, brief-compliance]
status: complete
---

## Code Review: 0062 - Trade-offs and Next Steps Document

**Verdict:** COMMENT

The document is accurate, clear and meets the brief's "decision-making
tradeoffs" test. The correctness lens checked 40 of the 51 fact-table rows
against their source lines, every Decision against its ADR, and ten code
claims: all agree, with one minor miscount ("five larger models"). The
documentation and brief lenses found no gap that misleads a reviewer;
their findings are clarity, emphasis and STE slips. No `critical` or
`major` findings, so nothing is fixed in this lean round.

**Length.** 380 lines against the plan's 250-350. Accepted: every fact has
a source and nothing is padding. The documentation lens counts about 25-35
lines of repeated figures between Trade-offs, Evaluation evidence and Known
limitations; trimming them is optional.

### Cross-Cutting Themes

- **Unexplained evaluation figures** (correctness, documentation): ranges,
  "10th", "margin" and the "uses line on" row need a word of context to be
  read without the notes (lines 236-242).
- **Reasons that are thin or do not fit their row** (documentation, brief
  compliance): next step 4 (synonym list), 12 (idempotency key) and the
  deployment cut (lines 333, 351, 357-361).

### Strengths

- ✅ Every trade-off has the same Decision / Why / Cost / Evidence shape,
  and each cost is concrete and honest (the summary gates the required
  upload; gym membership at 1.0; the gas bill lost at 0.56).
- ✅ All figures checked trace to the cited note, ADR or code line;
  ADR-0002 is shown as replaced and ADR-0010 as withdrawn.
- ✅ Code claims hold: `/health` outside the key router, `client-emails`
  `_create` with a bounded release retry, no `Location` header, scores only
  in the `DEBUG` log, threshold default 0.56.
- ✅ The brief's own example is stated openly as not met reliably, the
  extras are weighed against "simplicity", and the missing deployment is
  explained against the brief's plus.
- ✅ All ticket requirements are met: five sections and contract anchors,
  twelve trade-offs, the evaluation table with caveats, the design 8.7
  items, 25 next steps with "Why not now", no ticket numbers in prose.
- ✅ The epic's terms table is followed.

### General Findings

- 🔵 **Documentation** (suggestion): length is acceptable; about 25-35
  lines repeat facts across sections (gym 1.0, gas bill, stray
  reservation, global uniqueness, one node, no read endpoints, slow
  uploads, 0.093/0.948, 4 of 10 / 6 of 6 / 2 of 3). Keep Known limitations
  complete and link from Trade-offs Cost if trimmed.
- 🔵 **Documentation** (suggestion): three limitations have no next step
  and no "accepted" statement: prompt injection (272-274), the 10 s wait
  (306), duplicate registration (308-312); the circuit breaker (297-300)
  is only partly covered by row 12.
- 🔵 **Brief compliance** (suggestion): ticket requirements verified as
  met (checklist in the per-lens results).

## Inline Comments

### `docs/trade-offs-and-next-steps.md:84-85` — "Five larger models" counts MiniLM itself
**Severity**: minor | **Confidence**: high | **Lens**: correctness

The probe tested five Ollama models, but one was `all-minilm`, the MiniLM
baseline; only four were larger. Write "Of four larger models in Ollama
(and MiniLM as a baseline)" or "Of five models in Ollama".

### `docs/trade-offs-and-next-steps.md:236-242` — Evaluation table ranges and ranks are not explained
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

Ranges ("35–63", "33–34", "0.564–0.569") and "(10th)" are not explained.
Add "A range gives the lowest and the highest result of three runs" and
"10th of 25 documents"; say what the ends of 35–63 are.

### `docs/trade-offs-and-next-steps.md:242` — "Margin" has two meanings and no definition
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

Line 85 uses margin for the gap between relevant and irrelevant pairs;
lines 242, 259 and 330 use it for threshold stability. Define it once and
use "gap" at line 85.

### `docs/trade-offs-and-next-steps.md:180-185` — Per-phrase chunk cost leaves out the error-count trade-off
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

At its best threshold the whole line had slightly fewer errors (28–32
against 33–36, 0050 note); false matches at 0.45 rose from 9–18 to
50–55. Add one sentence: per-phrase chunks trade a little precision for
the brief's example.

### `docs/trade-offs-and-next-steps.md:351` — Row 12 "Why not now" does not cover the idempotency key
**Severity**: minor | **Confidence**: high | **Lens**: documentation

"The brief has no load target" explains the concurrency limit, not the
idempotency key, which fixes a correctness risk (line 286). Give a reason
for each item or split the row.

### `docs/trade-offs-and-next-steps.md:333` — The cheap fix for the brief's own example is deferred with a thin reason
**Severity**: minor | **Confidence**: medium | **Lens**: brief-compliance

The synonym list is "cheap and predictable" and would make the brief's
example deterministic; the stated reason (narrow, needs upkeep) argues
against relying on it alone, not against adding it. State the real
reason (for example, fitting the test to the brief's example).

### `docs/trade-offs-and-next-steps.md:357-361` — The reason for skipping the deployment plus could be firmer
**Severity**: minor | **Confidence**: medium | **Lens**: brief-compliance

API keys already guard the endpoints and option A opens only 443, so
"security first" reads as circular. State the deciding factor (time
budget, cost of a 6 GB instance, client-data risk).

### `docs/trade-offs-and-next-steps.md:240` — "Uses line on" row reflects the old whole-line pipeline
**Severity**: suggestion | **Confidence**: medium | **Lens**: correctness

"On: 33–34 errors at 0.45" is the whole-line pipeline. Write "On (whole
line as one chunk)".

### `docs/trade-offs-and-next-steps.md:124-127` — Startup check list leaves out the summary model
**Severity**: suggestion | **Confidence**: medium | **Lens**: correctness

ADR-0008 and the code also check Ollama and its summary model. Add "the
summary model in Ollama".

### `docs/trade-offs-and-next-steps.md:309-310` — Duplicate-registration window is approximate in the source
**Severity**: suggestion | **Confidence**: low | **Lens**: correctness

The design says "~2 s ... before its document exists". Write "in the
first 2 s or so ..., before the model's record exists".

### `docs/trade-offs-and-next-steps.md:105-108` — "Uses line" is used before it is defined
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

First use at line 107, definition at line 170. Add a short gloss or a
link.

### `docs/trade-offs-and-next-steps.md:270-274` — Two limitations in one bullet; the prompt-injection sentence is unclear
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

Give content that steers the summary model its own bullet and rewrite
"got its fixed reply as the summary".

### `docs/trade-offs-and-next-steps.md:306-307` — The 10-second wait limitation is unclear
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

The two sentences repeat each other and do not give the cause or the
status code at the end. Use one sentence with both.

### `docs/trade-offs-and-next-steps.md:374-380` — Vague words in the Data and operations rows
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

"advisor scope", "edge cases in time", "firms", "tenants" are not
explained; row 25 ("tests only 3.12 and lower") and line 24 ("supports
3.12 at most") word one fact two ways.

### `docs/trade-offs-and-next-steps.md:342` — STE slips the checker does not catch
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

Phrasal verbs: "page through" (342), "keep it up to date" (333), "move
out of" (368), "goes into" (284, 367), "lost to" (87). Passive: "is not
built" (147, 359), "is not met" (266). Other: "missing" (120, 126);
"circuit breaker trips" (297) and "min-max normalisation" (159) not
explained; "cluster" (368) against "single node"; "the models" (368).

### `docs/trade-offs-and-next-steps.md:17-27` — Rejected alternatives are often only implied
**Severity**: suggestion | **Confidence**: medium | **Lens**: brief-compliance

Python against Java/Kotlin, local Ollama against a hosted LLM API, the
reservation index against other uniqueness methods: add a short "instead
of" clause where the alternative is not named.

### `docs/trade-offs-and-next-steps.md:217-222` — Simplicity is weighed for the extras but not for the stack's weight
**Severity**: suggestion | **Confidence**: medium | **Lens**: brief-compliance

Three services, an in-cluster model, two summary-model calls per upload
and about 6 GB are the main simplicity cost; name them in the scope
subsection.

## Per-Lens Results

### Correctness

**Summary**: No critical or major errors. Spot-check log (40 rows, all
agree with the cited file and line): Python 3.12 (design 1373/1375);
400/415 (ADR-0001 64-65); 10-14 h (ADR-0001 22); 384-dim MiniLM (ADR-0004
54); 150 tokens (`documents-ingest.v3.json` 14); 0.3/0.7 (ADR-0003 83);
five models, margin 0.011 (probe 24-28; count includes `all-minilm`);
bge-m3 lost on every measure (ADR-0010 17-19); 6.0 s (0050 note 42);
about 50 s (0033 note 43-44); 502/503/504 (ADR-0008 46-47); 6 GB (ADR-0008
68); 9200 on 127.0.0.1 (ADR-0009 56-57, `docker-compose.yml` 48); 0.56
(`.env.example` 26, `app/config.py` 140); min-max 1.0 (design 875-877);
five phrases (`app/repositories/documents.py` 11); 0.948 (0050 note
23/36); 0.093, 10th (0047 note 66/202); 4 of 10, 6 of 6, 2 of 3 (0045
uses note 17, 0047 note 70-71, 0050 note 36); gym 1.0 (0050 note 25); gas
bill 0.477 (0050 note 38/114); about 2 s (0047 note 264); 409 (design
539); 25/22/526 (0050 note 13-14); 0.226 (0047 note 202); 35-63 and
250-407 (ADR-0010 19-20); 28-35 and 38-46 (ADR-0010 20-21); off 35 (0047
note 179); 33-34 against 60-66 (0050 note 31); 0.564-0.569, 33-36, 0.005
(0050 note 34, 74-75); negatives under 0.25 (0050 note 39-40); 4.0/6.0 s
(0047 note 32-33); 24.5-25.2 ms and 48.5-53.8 ms; 3,197-3,249 MiB and
1,670 MiB; 50 pairs, 2% (0047 note 91-92); 0.95/0.35 (0050 note 48-49);
6 of 6 injection (design 2080-2082); 8192 and 20,000 (`.env.example`
14/18); 100 chunks, 40% (design 2089-2094); 85% of 2 GiB (design
2097-2100); 15-20 s, 10 s, 2 s (design 2122-2148); EC2/Terraform/Caddy/443
(design 2041/2049). Code claims verified: RRF (`app/search/rrf.py`),
`X-API-Key`, `/health` outside the key router, `client-emails` `_create`,
bounded release retry, casefold + NFKC key, no `Location`, `DEBUG`-only
scores, `social_links` in the clients mapping. ADR statuses agree.

**Comments**: lines 84-85 (minor), 240, 124-127, 309-310 (suggestions),
above.

### Documentation

**Summary**: Clear and easy to move through; nothing misleads a reviewer.
Next-steps order is sound. Length acceptable; an optional trim of 25-35
repeated lines would reach the target.

**Comments**: lines 236-242, 242, 180-185, 351 (minor); 105-108, 270-274,
306-307, 374-380, 342 (suggestions), above. General findings: length;
limitations with no next step.

### Brief compliance

**Summary**: Meets the brief's "decision-making tradeoffs" test and the
ticket's structure. Claims about the brief are accurate (Python allowed,
summary optional, array response, three endpoints, no load target,
deployment a plus, `summary` the one added field). Gaps are emphasis only.

**Comments**: lines 333, 357-361 (minor); 17-27, 217-222 (suggestions),
above. General finding: ticket checklist met.

---
*Review generated by /review-pr (lean mode: one round, blockers only)*
