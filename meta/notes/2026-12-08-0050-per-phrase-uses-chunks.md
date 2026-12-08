---
date: "2026-12-08"
type: note
ticket: "0050"
---

# 0050: Per-Phrase Uses Chunks, Evaluation

Three `make eval DOCUMENT_USES_EXPANSION=true` runs with each uses phrase
embedded as its own chunk (ingest pipeline v3), written to
`meta/evaluation/0050/minilm-uses-true-run{1,2,3}/`. They are compared with
0047's three MiniLM uses-on runs (`meta/evaluation/0047/minilm-uses-true-run{1,2,3}/`,
whole line as one chunk), on the same labelled set (25 documents, 22
queries, 526 judged pairs) and the same harness. The runs used the
threshold of the time, 0.45; the user then set 0.56 (Decision). Every command and output is in
`meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md` (sections 4
and 5).

## Summary

**Per-phrase chunks fix the dilution but let generic phrases in.** When
the uses line names "proof of address", "address proof" now scores the
document 0.9476 instead of 0.48–0.61. But every short "proof of …" phrase
now stands on its own, so a wrong or loosely related use counts in full:
the gym membership scores 1.0 for "proof of address", the mortgage offer
and pension statement 1.0 for "proof of income", and "proof of employment"
alone reaches 0.45–0.55 for "address proof" and "proof of residence".

| Measure (three runs each) | 0047, whole line | 0050, per phrase |
|---|---|---|
| Errors at 0.45 (of 526), missed / false | 34 (16/18), 33 (24/9), 34 (24/10) | **62 (10/52), 66 (11/55), 60 (10/50)** |
| Errors at 0.50 | 33, 34, 36 | 47, 52, 49 |
| Errors at 0.55 | 40, 39, 41 | 40, 42, 42 |
| Tuned threshold (errors, margin) | 0.4653 (28, 0.0084), 0.4642 (32, 0.011), 0.464 (32, 0.0108) | 0.564 (33, 0.0053), 0.564 (36, 0.0053), 0.569 (35, 0.0003) |
| Brief-example errors at 0.45 (of 45) | 3, 4, 4 | 4, 5, 4 |
| address proof → electricity bill | 0.4783, 0.5579, 0.6099 | 0.9476, **0.2766**, 0.9476 |
| address proof → council tax bill | 0.6375 × 3 | 0.9476 × 3 |
| utility bill → electricity / gas bill | 0.5787 / 0.4772 × 3 | same |
| Highest negative cosine (NevisWealth, crypto rig, holiday) | 0.2259, 0.2303, 0.1759 | 0.2299, 0.2472, 0.2399 |
| Negatives returning a document at 0.45 | none | none |
| Uses chunks per document | 1 | 1–5 |
| Upload wall median, warm `/search` median | 6.0 s, 23.9–25.1 ms | 6.0 s, 24.5–25.2 ms |
| OpenSearch memory after ingest | 3,202–3,303 MiB | 3,197–3,249 MiB |

Run 2's electricity bill line was "Record of electricity usage, billing
details, payment method", with no "proof of address", so the bill missed
"address proof" in that run (0.2766). With per-phrase chunks the result
depends only on whether the model names the use: 0.95 if it does, under
0.35 if it doesn't.

## Where the errors come from

- **Missed pairs fall** from 16–24 to 10–11 at 0.45. The address documents
  whose line names "proof of address" are now found (council tax, bank
  statement, HMRC letter, gas bill in runs 1 and 2), and the bill is found
  whenever its line names it.
- **False hits rise** from 9–18 to 50–55 at 0.45:
  - wrong uses from the model now score 1.0: gym membership "proof of
    address" (3 of 3 runs), mortgage offer and pension statement "proof of
    income" (3 of 3), "proof of identity" on the bank statement, HMRC
    letter, council tax bill, tenancy agreement and mortgage offer;
  - "proof of X" phrases match other "proof of Y" queries at 0.45–0.65: for
    example "proof of employment" (P60, pension statement) gives 0.4541 for
    "address proof" and 0.5505 for "proof of residence", and "proof of
    payment" gives 0.6497 for "proof of income";
  - generic phrases such as "Record of transactions" or "proof of payment"
    reach 0.49–0.57 for "bank statement" on most bills and receipts.
- The negatives are unaffected: no phrase reaches 0.25 for "NevisWealth",
  "cryptocurrency mining rig" or "holiday in Portugal".

## Was 0.45 still the right threshold?

No, not with per-phrase chunks. At 0.45 the errors nearly double (60–66
against 33–34). The tuned threshold moves to 0.564–0.569 with 33–36
errors, about what 0047 had at 0.45, but with margins of 0.005 or less.
0.55 gives 40–42. Raising it costs the gas bill for "utility bill" (0.4772,
a content match, relevant), and removes nothing that scores 1.0 (the
gym's "proof of address").

## Recommendation

Written before the decision below, when the threshold was still 0.45.

1. **If per-phrase chunks stay, raise `SEARCH_DOCUMENT_MIN_SIMILARITY` to
   about 0.56.** That matches 0047's error count at 0.45 (33–36 against
   33–34), keeps the negatives empty, and keeps the bill for "address
   proof" whenever the model names its use (0.9476). The margin is 0.005
   or less, the same fragility as 0047's 0.45, and "utility bill" loses
   the gas bill.
2. **Otherwise, revert to the whole line (0047) at 0.45.** It has fewer
   errors at its best threshold (28–32 against 33–36), and a wrong use is
   diluted by the line's other phrases. But it misses the bill when the
   line names "proof of address" among several other uses, as in 0049's
   smoke test (0.396).

My recommendation is option 1, because 0050's purpose is the brief's
"address proof" example and per-phrase chunks make it depend on one thing
(the model naming the use) rather than two (naming it, and the rest of the
line not diluting it). Its cost is precision on "proof of …" queries,
which the uses line was already weak on. A larger labelled set would be
needed to tell the two options apart with confidence: their best error
counts are 1–5 apart on 526 pairs, with margins of 0.011 or less.

## Decision

The user chose option 1 after reading this report: per-phrase uses chunks
ship, and `SEARCH_DOCUMENT_MIN_SIMILARITY` goes from 0.45 to **0.56**
(`app/config.py`, `.env.example`, README, design 4.4, 6.7 and 8.7,
ADR-0004). The trade-offs, stated in the README's Known limitations:

- a wrongly generated use matches in full: the gym membership scores 1.0
  for "proof of address" at any threshold;
- "utility bill" no longer finds the gas bill. It doesn't say "utility",
  so the keywords miss it, and its best chunk scores 0.4772 (corrected
  2026-12-08: keyword matches are returned at any threshold; the gas bill
  has no keyword match): at 0.564 the app's document query
  returned only the electricity bill for "utility bill" in all three runs
  (`make eval-report`, "Documents returned at the tuned threshold");
- whether a document is found by its use depends on the model naming it.

The change and its test runs are in
`meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md`, section
"Threshold 0.56".

## Caveats

- Same small, single-labeller set as 0047; three runs show the spread of
  the sampled uses lines, not their distribution.
- 0047's and 0050's runs used different samples of the uses lines, so part
  of each difference is sampling (for example run 2's bill line).
- The cosines here are from the `neural` query on the stored chunks
  (cosine = 2 × score − 1), as in 0047.

## Commands

Run in WSL from
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\t50\`:
`s07-eval.sh` (three `make eval` runs, `make eval-report`), and
`s10-compare.sh`, which pipes `compare.py` (scratch, uses
`scripts/evaluation/report.py`'s functions on the saved `run.json` files
of both folders) into `docker compose run --rm -T tools python -`. The
outputs are in the validation record.
