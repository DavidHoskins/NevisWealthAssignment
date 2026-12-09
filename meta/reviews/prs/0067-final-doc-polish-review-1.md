---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0067-final-doc-polish (a2f3843, working tree)"
pr_number: 0067
pr_title: "Final Documentation Polish"
review_number: 1
verdict: COMMENT
lenses: [correctness, documentation]
status: complete
---

## Code Review: 0067 - Final Documentation Polish

**Verdict:** COMMENT

One `accelerator:reviewer` agent, correctness and documentation lenses, on
`git diff master` plus the new ticket and plan. No `critical` or `major`
finding. All nine ticket items were done; items 3 and 6 only in part. Two
README hit-rate figures did not match their sources exactly. Both errors
made the result look worse than the record, not better.

### Strengths

- The README gives the measured rates in Key limitations, inside 150 lines,
  and "([how often](#key-limitations))" fits the new content.
- The token definition claims no more than was checked: "Chinese" replaces
  the unexplained "CJK", and the explainer says what `_simulate` covered.
- "about the first 8 s" matches the 2-3 s polling of 0059 in all three
  places.
- Terms: "The ingest pipeline also makes" in `docs/api.md`, "embedding
  model" in operations, "summary model" in explainer 6.8.
- The QUICKSTART hint now points to the create command's `detail`.

### Checks the reviewer made

- 0047 6 of 6 (note 70-71) and 0050 2 of 3 (note 36, 45-49): correct, and
  both are uploads.
- 0045 4 of 10 (note 296): right figure, but repeat probe calls, not
  uploads; 0045's real uploads gave 0 of 2.
- 0057 found the bill (validation 306, 317, 383); 0066 section 3 did not
  (line 617); 0066 section 4.2 reseeded and found the bill (1333-1367).
- Token definition: accurate for the standard tokenizer (UAX #29). Hyphens
  and slashes split; commas and periods between digits do not, so "about
  one English word" is the right hedge. Han characters are single tokens;
  kana and Hangul are not always, so "Chinese" is more accurate than
  "CJK". 0066 3.8 supports the English and Chinese parts.
- STE: no contraction in the changed lines; every new sentence is within
  the limits (the longest is about 22 words).

## Findings

| # | Severity | Lens | File:line | Finding | Fixed |
|---|---|---|---|---|---|
| 1 | minor | correctness | `README.md:127-128`, explainer 6.8 | "1 of 2 runs after `make seed`" leaves out the 0066 section 4.2 seed load, which found the bill: it is 2 of 3 | Yes: "in 2 of 3 seed loads"; explainer names 0057 and 0066 4.2 |
| 2 | minor | correctness | `README.md:126-127`, `docs/trade-offs-and-next-steps.md:182` | 0045's 4 of 10 were probe calls, not uploads; the three ratios had no labels | Yes: "4 of 10 tries" in a first probe; "6 of 6 and 2 of 3 uploads in two evaluations" |
| 3 | minor | documentation, correctness | `docs/operations.md:182-183` | "and" for "or"; the hyphen and slash part missing | Yes |
| 4 | minor | correctness | design 2.4 (`:458-459`) | Old token definition with "one per CJK character" | Yes: same wording as explainer 5.6 |
| 5 | suggestion | documentation | design `:46-52` | Overlong lines after the item 1 edit | Yes: re-wrapped; "the model" there became "the summary model" |
| 6 | suggestion | documentation | `docs/trade-offs-and-next-steps.md:185-186` | Cost bullet still ragged | Yes: re-wrapped |
| 7 | suggestion | documentation | epic terms table | The "token" row gives one meaning; the docs also use "token" for summary model and MiniLM subword tokens | Yes: the row names the qualified uses |
| 8 | minor | documentation (process) | `meta/validations/` | The validation record was not written yet at review time | Yes: `meta/validations/2026-12-08-0067-final-doc-polish.md` |

## Left as is

- "the model" alone in explainer 3.5 (589, 591): the embedding model is
  clear from the section.
- Explainer 5.6 line 1128 and design 2.4 (483-496) keep "CJK text and
  emoji give one token for each character" for the character cap. That
  claim came from an earlier ticket's test, not from 0066; this ticket
  changed only the token definitions.

## Fixes in this round

All eight findings were fixed (lean mode requires only critical and major;
these were cheap and clearly right). The checks ran again after the fixes:
STE 0 blocking, 129 links 0 broken, `README.md` 150 and `QUICKSTART.md` 98
lines, `make check` exit 0.
