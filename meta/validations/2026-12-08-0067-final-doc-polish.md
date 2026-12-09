---
date: "2026-12-08"
type: validation
ticket: "0067"
plan: meta/plans/2026-12-08-0067-final-doc-polish.md
---

# 0067: Final Documentation Polish, validation

Documents only, so checked by commands. Every command ran in WSL Ubuntu
from `/mnt/f/Nevis - Backend Home Assignment`, through a script in the
session scratchpad. The STE and link checkers are the epic's
(`.../scratchpad/t60/checks`, mounted read-only into `tools`). No stack was
started or changed.

The checks ran twice: once after the first edits, and once after the fixes
from review 1. Both runs gave the same results (STE 0 blocking, 129 links
0 broken, 98 and 150 lines, `make check` 1276 passed, 100%; the first
`make check` ran without `pipefail`). The second run is below in full.

## Summary

| Check | Result |
|---|---|
| Hit-rate sources (plan phase 1) | 0045: 4 of 10 repeat probe calls (and 0 of 2 real uploads); 0047: 6 of 6 uploads; 0050: 2 of 3 uploads; seed loads: 0057 found the bill, 0066 section 3 did not, 0066 section 4.2 did (2 of 3) |
| STE, `README.md`, `QUICKSTART.md`, `docs/*.md` | 0 blocking; the non-blocking items are all in lines this ticket did not change |
| STE, explainer 3.5, 5.6, 6.8 | 0 blocking; one `-ing` item ("billing", a quoted uses line) |
| Links | 129 checked, 0 broken, 0 pending |
| `wc -l` | `QUICKSTART.md` 98, `README.md` 150 |
| Leftovers grep | No "first 8 s" without "about", no "150-word", no "Fix the cause", no "It also makes". "CJK" stays only where it describes the character cap |
| Terms grep | No hits |
| Ticket numbers in user-facing documents (outside `meta/` links) | No hits |
| `make check` (with `pipefail`) | exit 0, 1276 passed, 100% coverage |

How the README states the rates: "In a first probe, the summary model
named it for the bill in 4 of 10 tries. It named it in 6 of 6 and 2 of 3
uploads in two evaluations, and in 2 of 3 seed loads." The 0045 figure
counts probe calls, not uploads (review 1, finding 2). The seed-load
figure counts 0057 and both seed loads in 0066 (review 1, finding 1).

## Output

```text
## Hit-rate sources

$ sed -n '15,17p;296p' meta/notes/2026-12-08-0045-uses-expansion-probe.md
doesn't hold up. The few-shot prompt gave "proof of address" for the bill
in 3 of 3 probe runs, but then in 0 of 2 real uploads in the integration
run and 4 of 10 repeat runs, and never with greedy decoding (see
4 of 10 name "proof of address". With temperature 0 (greedy), the bill gets
(exit 0)

$ sed -n '70,72p' meta/notes/2026-12-08-0047-evaluation.md
     tax bill 0.638. The uses lines named "proof of address" for the
     electricity bill in 6 of 6 uploads across all uses-on runs; 0045 saw 4 of
     10.
(exit 0)

$ sed -n '36p;45,47p' meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
| address proof → electricity bill | 0.4783, 0.5579, 0.6099 | 0.9476, **0.2766**, 0.9476 |
Run 2's electricity bill line was "Record of electricity usage, billing
details, payment method", with no "proof of address", so the bill missed
"address proof" in that run (0.2766). With per-phrase chunks the result
(exit 0)

$ sed -n '306p;383p' meta/validations/2026-12-08-0057-quick-start-to-a-first-search.md
08 is the Quick start command as written in the README. "address proof" returned the bill this time.
The bill's uses line this time: "Proof of payment, proof of address, bill summary". Each probe returns each document's best chunk score, `(1 + cosine) / 2`: "address proof" 0.97379 (cosine 0.948) for the bill; "utility bill" 0.78625 (0.572) for the bill, the next 0.62398 (0.248); "holiday in Portugal" at most 0.61778 (0.236), below 0.56.
(exit 0)

$ sed -n '617p' meta/validations/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md
[{"type":"client","client":{"id":"6cdc515b-1cac-4732-8484-ae62110ecbd3","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}}]
(exit 0)

$ sed -n '1360p;1367p' meta/validations/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md | cut -c1-400
[{"type":"client","client":{"id":"ddd5fb3e-3fb6-40b7-9853-a1490e01d033","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"cb937d68-11a0-4920-a31a-fdf191042e45","client_id":"240f75e1-8a2f-48b9-81d0-9d4f0c0b2b19","title":"Electricity bill, March 2026","creat
{"hits":{"hits":[{"_source":{"uses":["Proof of payment","proof of address","billing information"],"title":"Electricity bill, March 2026"}},{"_source":{"uses":["Identification","travel authorization","document validity"],"title":"Passport scan"}},{"_source":{"uses":["Financial report","investment strategy adjustment","performance analysis"],"title":"Portfolio review, first quarter 2026"}},{"_source
(exit 0)

## Checks

$ git status --short
 M QUICKSTART.md
 M README.md
 M docs/api.md
 M docs/operations.md
 M docs/trade-offs-and-next-steps.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/research/2026-12-08-system-explainer.md
 M meta/tickets/0060-documentation-pass-epic.md
?? meta/plans/2026-12-08-0067-final-doc-polish.md
?? meta/tickets/0067-final-doc-polish.md
(exit 0)

$ git diff --stat
 QUICKSTART.md                                      |  2 +-
 README.md                                          | 13 ++++++-----
 docs/api.md                                        |  5 +++--
 docs/operations.md                                 | 20 ++++++++---------
 docs/trade-offs-and-next-steps.md                  | 13 +++++------
 .../research/2026-12-01-search-api-architecture.md | 23 ++++++++++---------
 meta/research/2026-12-08-system-explainer.md       | 26 +++++++++++++---------
 meta/tickets/0060-documentation-pass-epic.md       |  1 +
 8 files changed, 55 insertions(+), 48 deletions(-)
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md
README.md: clean
QUICKSTART.md: clean
docs/api.md: clean
docs/configuration.md: PHRASAL [start in] The API does not start in these conditions:
docs/configuration.md: PASSIVE [are malformed] Examples are malformed JSON and invalid UTF-8.
docs/configuration.md: PASSIVE 1, PHRASAL 1
docs/development.md: PHRASAL [end through] In a Claude Code session, CODE runs the next ticket from start to end through agents.
docs/development.md: PHRASAL 1
docs/evaluation.md: clean
docs/examples.md: ING [billing] In this run, the uses line was "Record of payment, billing information, utility usage".
docs/examples.md: ING 1
docs/operations.md: PASSIVE [are versioned] Both pipelines are versioned files in CODE.
docs/operations.md: PASSIVE 1
docs/trade-offs-and-next-steps.md: ING [mining] The negative queries are "NevisWealth", "cryptocurrency mining rig" and "holiday in Portugal".
docs/trade-offs-and-next-steps.md: ING 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l67:/l67:ro tools python /checks/ste_check.py /l67/sections/explainer-3.5.md /l67/sections/explainer-5.6.md /l67/sections/explainer-6.8.md
/l67/sections/explainer-3.5.md: clean
/l67/sections/explainer-5.6.md: clean
/l67/sections/explainer-6.8.md: ING [billing] In the run recorded in CODE (0066), the summary model gave the bill "Record of payment, billing information, utility usage".
/l67/sections/explainer-6.8.md: ING 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/link_check.py README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md | tail -n 1
links checked: 129, broken: 0, pending: 0
(exit 0)

$ wc -l QUICKSTART.md README.md
   98 QUICKSTART.md
  150 README.md
  248 total
(exit 0)

$ grep -nE 'CJK|first 8 s|150-word|Fix the cause|It also makes' README.md QUICKSTART.md docs/api.md docs/configuration.md docs/development.md docs/evaluation.md docs/examples.md docs/operations.md docs/trade-offs-and-next-steps.md meta/research/2026-12-08-system-explainer.md meta/research/2026-12-01-search-api-architecture.md
docs/operations.md:90:about 17 s after OpenSearch answered. For about the first 8 s of the load,
docs/trade-offs-and-next-steps.md:280:  digits, CJK or emoji can exceed the summary model's context of 8192
docs/trade-offs-and-next-steps.md:284:  at most 100 chunks. For CJK or emoji content near the cap, about 40% of
meta/research/2026-12-08-system-explainer.md:590:OpenSearch answered. For about the first 8 s of the load, the record still
meta/research/2026-12-08-system-explainer.md:1128:CJK text and emoji give one token for each character. Thus 200 + 20000
meta/research/2026-12-01-search-api-architecture.md:378:  character (CJK, emoji), so `title` and `content` at their maximums are
meta/research/2026-12-01-search-api-architecture.md:483:character for CJK ideographs and emoji, against one per two characters for
meta/research/2026-12-01-search-api-architecture.md:485:tokens, and a limit of 20000 refuses CJK at the cap (`500`
meta/research/2026-12-01-search-api-architecture.md:496:- CJK or emoji at the cap is stored in 100 chunks, the last one 8,320
meta/research/2026-12-01-search-api-architecture.md:2096:  its start. CJK or emoji at the 20,000-character cap is stored in 100
meta/research/2026-12-01-search-api-architecture.md:2130:  state read `DEPLOYED` for about its first 8 s; a restart of OpenSearch alone
(exit 0)

$ grep -nwE 'the LLM|lexical|full-text|spin up|wipe' README.md QUICKSTART.md docs/api.md docs/operations.md docs/trade-offs-and-next-steps.md
(exit 1)

$ grep -nE '\b00[0-9]{2}\b' README.md QUICKSTART.md docs/*.md | grep -v 'ADR-' | grep -v 'meta/' | grep -v '(\.\./meta'
(exit 1)

$ set -o pipefail; make check 2>&1 | tail -n 8

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1570      0    276      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1276 passed, 82 deselected in 75.32s (0:01:15) ================
(exit 0)
```

The two greps with `(exit 1)` found nothing, which is the expected result.

## Plan checks

| Plan check | Run? | Where | Result |
|---|---|---|---|
| 1. Hit-rate sources | Yes | Output, "Hit-rate sources" | All figures confirmed; README wording fixed after review 1 |
| 2. Edits | Yes | `git diff --stat` | 8 files changed, plus the new ticket and plan |
| 3. STE | Yes | Output | 0 blocking |
| 3. Links | Yes | Output | 129, 0 broken |
| 3. `wc -l` | Yes | Output | 98 and 150 |
| 3. Leftovers grep | Yes | Output | Only the character-cap "CJK" uses stay |
| 3. `make check` | Yes | Output | exit 0, 1276 passed, 100% |
