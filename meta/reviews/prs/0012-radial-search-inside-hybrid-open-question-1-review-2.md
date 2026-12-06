---
date: "2026-12-06T00:00:00Z"
type: pr-review
skill: review-pr
target: "ticket/0012-radial-search-inside-hybrid-open-question-1"
pr_number: 0012
pr_title: "Radial Search Inside Hybrid (Open Question 1)"
review_number: 2
verdict: COMMENT
lenses: [correctness, documentation, architecture, standards]
status: complete
---

## Code Review: 0012 - Radial Search Inside Hybrid (Open Question 1), round 2

**Verdict:** COMMENT

The round 1 fixes are mostly correct and complete. All four lenses confirmed majors 1–3: 0021 now uses "utility bill", checks lexical isolation first and labels its numbers as neural-only; each 0022 candidate has its own threshold logic; 0022 follows the v1-and-wipe rule and comes before 0016–0018, with symmetric Blocks/Blocked-by links. Minors 4, 5, 6, 7, 8, 11, 12, 17, 19 and 20 are applied correctly. Two fixes are only partly done: 13 (the After re-lookup of `MODEL` is described but not recorded) and 16 (only the 4.4 option D heading changed). Moving 0022 earlier and the new per-candidate thresholds leave a few small new loose ends. Nothing is critical or major.

Lenses run: correctness, documentation, architecture, standards. Skipped because the diff is Markdown only: code quality, test coverage, security, performance, database, compatibility, portability, safety, usability.

### Status of round 1 fixes

- Correct and complete: 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 17, 19, 20.
- Partial: 13 (finding 2 below) and 16 (finding 1 below).
- Deferred to the PR walkthrough and still open, as expected:
  - 9: the plan is still `status: approved` and its Phase 4 manual checks are unticked.
  - 10: the plan's `git status` criterion (line 421) and follow-ups (line 466) don't record the 0011, 0016–0018, 0021, 0022 and ADR-0004 changes.
  - 14: ticket 0012 is still `draft`, and its Blocks line (69) still reads "0013, 0017, 0018", without 0022.
  - 15: epic 0011's Summary (22), Context (33-34) and criterion (58) still say step 1 answers only questions 1 and 3. Now that 0022 blocks 0016–0018, this contradiction is sharper.
  - 18: epic 0011's References → Notes (121) still lists only 0009's notes.

### Cross-Cutting Themes

- **Design 4.4 option D is out of step with 0022** (flagged by documentation, correctness, architecture). Only D's heading was changed. Its body still assumes D runs on top of A and B, with the threshold in the API. 0022 says D has to replace or lower the radial cut.
- **The After `MODEL` re-lookup is stated but not recorded** (flagged by documentation, standards, correctness). Fix 13 covers Before only.
- **Section 3 of the notes may show rebuilt commands rather than the commands as run** (flagged by standards, documentation).

### Strengths

- ✅ 0021 now really isolates radial search. "utility" (stemmed "util") isn't in the bill, so `2<75%` fails. The test runs `multi_match` alone first to prove it. Both directions of the threshold check hold: 0.675 leaves out the garden notes, and 0.80 is above the bill's 0.7893.
- ✅ Each 0022 candidate has its own threshold logic, and D's ordering problem (the radial cut comes before the re-rank) is stated.
- ✅ The dependency graph has no cycles and its links are symmetric. The epic order and the reason for it are recorded in both 0011 and 0022.
- ✅ The notes now show real request bodies (valid JSON, balanced braces) and give the documents in full. The figures check out: 44 and 330 words, 1 and 3 chunks, and 0.58–0.63 from 0.5787/0.6278.
- ✅ Design 4.3, 4.4 and 7.3, the Summary, ADR-0003 and ADR-0004 now agree with the measured data.
- ✅ Ticket 0022 matches its peer tickets' front matter, sections and reference style.

## Findings by Severity

### Major

None.

### Minor

1. **`meta/research/2026-12-01-search-api-architecture.md:572, 582-589`: the 4.4 option D body wasn't updated (round 1 fix 16 is partial)** (documentation, correctness, architecture)
   Only the heading gained "(a candidate in 0022)". The body still says "if A and B show relevance problems", "the threshold filter probably still in the API" and "Only worth doing if testing shows A/B aren't good enough". Line 572 still says "A and B use the same variable". B is now "not needed", and 0022 candidate 3 says D must replace or lower the radial cut and put the absolute check on the re-rank score, because the 0.35 cut drops the bill (cosine 0.093) before any re-rank. If D is built as 4.4 describes it, the brief's example still fails. Suggestion (raise with the user first, rule 7): refer only to A, add the ordering constraint or point to 0022 for it, and drop or qualify the line 572 sentence.

2. **`meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:49-51, 66-68`: the After re-lookup of `MODEL` is stated in prose but not recorded (round 1 fix 13 is partial)** (documentation, standards, correctness)
   After says "`MODEL` was looked up again, with the Before command", but the block shows only `echo $MODEL`. That shows the shell variable, not a fresh lookup. Rule 3 asks for each command and its output. Suggestion: start After with the same `MODEL=$(...); echo $MODEL` line, its output and `(exit 0)`, and drop the sentence.

3. **`meta/tickets/0022-brief-address-proof-example.md:45-48`: choosing candidate D would reverse decision A, ADR-0003 and 0021's premise, but no ticket says so** (architecture)
   D replaces or lowers the radial cut. That reopens design 4.4's "Decision: A ... (confirmed in 0012)" and ADR-0003's absolute check, both changed in this PR, and changes what 0021 tests. 0021's re-check note only covers "the model or the threshold". Round 1 major 2 said this, but it didn't get into the ticket. Suggestion: add "Choosing D reopens 4.4's decision A and ADR-0003, and changes what 0021 tests" to candidate 3. In 0021, change the note to "the model, the threshold or the absolute-check mechanism".

4. **`meta/tickets/0022-brief-address-proof-example.md:71-77`: the open question about deferring the fix conflicts with 0022 blocking 0016–0018** (architecture)
   If the fix is deferred to document search (a later step), 0016–0018 still wait on 0022, but then build today's MiniLM and 0.35 cut. Suggestion: say that 0022 blocks 0016–0018 on the user's choice of candidate. If the fix is deferred, they build the current design, and the later step changes it under the v1-and-wipe rule (1.2).

5. **`meta/tickets/0014-settings-and-configuration-validation.md:59, 76` (not in the diff): 0014 isn't blocked by 0022, and its note says "both spikes"** (architecture)
   The epic order now puts 0022 before 0014, but 0014's Blocked by still lists only 0013. 0014 also sets the `EMBEDDING_MODEL_NAME`/`EMBEDDING_MODEL_VERSION` defaults (line 34), which candidate 2 would change. Its drafting note "so that both spikes come first" is out of date, since there are now three spikes. Suggestion (rule 7): add 0022 to 0014's Blocked by and 0014 to 0022's Blocks, and change the note to "the spikes (0012, 0013, 0022)". Alternatively, say in 0014 that only its model defaults depend on 0022.

6. **`meta/tickets/0022-brief-address-proof-example.md:42-48`: candidates 2 and 3 set their threshold on the same pairs the acceptance criteria are judged on** (correctness)
   A threshold can always be placed between bill/"address proof" and bill/"NevisWealth", however small the gap, so the criteria at lines 59-62 can't fail. Suggestion: require a minimum margin on both sides of the threshold, and check it against the other pairs 0012 measured ("utility bill", "electricity bill" and "proof of address" come back, and the garden notes stay out).

7. **`meta/tickets/0021-radial-search-integration-test.md:37-40` and `meta/research/2026-12-01-search-api-architecture.md:1096-1097`: "shares no lexical match" isn't literally true for "utility bill"** (correctness)
   "bill" is in the title, and "Billing" stems to "bill". The lexical side fails only because `2<75%` needs every term when a query has two or fewer, and "utility" isn't in the bill. A three-term variant such as "monthly utility bill" could match lexically again. Suggestion: reword it as "the lexical sub-query doesn't match (`2<75%` needs both terms, and 'utility' isn't in the bill)", and name the `multi_match`-alone precheck in 7.3 as the guard.

8. **`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:30-31` and `meta/tickets/0022-brief-address-proof-example.md:28-29`: "a bill that doesn't mention an address" is wrong** (correctness)
   The bill gives a full supply address ("Supply at 14 Elm Street, Leeds LS6 2QT", notes line 88). What's missing is the word "address". This matters for how 0022 reasons about its candidates. Suggestion: "a bill that never uses the word 'address' (it gives the supply address)".

9. **`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:124-127`: the section 3 inline bodies look rebuilt rather than as run** (standards, documentation)
   Section 2 sends the 0.675 "address proof" query as `-d @q-ap-0675.json`. Section 3 sends the same body inline. Before round 1, section 3 used `@<Q(...)>`, which suggests the runs used files. Suggestion: use `@q-ap-0675.json` for the first command. If the other runs used files, name them, or add one line saying the bodies are written out from the files that were used.

### Suggestion

10. **`meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:18-20`: the recorded exit codes are the filter's, not curl's** (standards)
    In `MODEL=$(curl ... | python3 ...); echo $MODEL` the `(exit 0)` belongs to `echo`, and in the other pipelines it belongs to python. The 0008 validation states `pipefail` in its header. Suggestion: state `pipefail` if it was used, or note that the code is the filter's. The lookup's python filter is also only described (`'<print the IDs ...>'`). That follows the convention the 0009 notes use, but it means the lookup that fix 13 adds can't be re-run exactly.

11. **`meta/tickets/0021-radial-search-integration-test.md:90`: it refers to "0012's notes" by name** (standards)
    0022 and the epic give the full path. Suggestion: give `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`.

12. **`meta/decisions/ADR-0003-hybrid-search-strategy.md:88, 103` and `meta/decisions/ADR-0004-local-embedding-model.md:39`: ADRs now cite tickets by bare number** (standards)
    This is the first time an ADR cites a ticket. A bare "0012" can be misread as an ADR number, and neither ADR's References lists the 0012 notes. Suggestion (rule 7): write "ticket 0012"/"ticket 0022" and add the notes path to References.

13. **`meta/decisions/ADR-0003-hybrid-search-strategy.md:103`: the amended Positive bullet contradicts itself** (documentation)
    "both brief examples are handled by design, though 0012 found MiniLM alone doesn't pass 'address proof'". Suggestion: "the design covers both brief examples; 0022 is reviewing 'address proof', which MiniLM alone didn't pass in 0012".

14. **`meta/tickets/0022-brief-address-proof-example.md:52-55`: candidate 1's prompt-injection risk is stated backwards** (correctness)
    Document content already steers the ranking through BM25 and the embeddings. What's new is that an injected or misleading LLM summary (4.1) would steer the ranking too. Suggestion: "since an injected or misleading summary (4.1) would then also affect the ranking, not just what's shown".

## Per-Lens Results

### Correctness
**Summary**: Fixes mostly correct. "utility bill" isolation holds, the numbers match the notes, and the inline bodies are valid JSON. Two fixes bring small new problems: 0022's thresholds are circular (6), and "shares no lexical match" is wrong (7). Fix 13 is partial (2). The bill does contain an address (8). Deferred items 9, 10, 14, 15 and 18 are still open.
**Findings**: 2, 6, 7, 8, 14; general: 1.

### Documentation
**Summary**: Fixes almost all correct. The document word counts were checked (44/330). Left: the 4.4 option D body (1), the After `MODEL` re-lookup (2) and ADR-0003's self-contradicting bullet (13). The section 3 bodies may be rebuilt (9). Deferred items are still open.
**Findings**: 1, 2, 9, 13.

### Architecture
**Summary**: Majors 1–3 and minors 4, 5, 6, 8 and 16 confirmed; fix 16 has residual drift. Moving 0022 earlier leaves loose ends: 0014 isn't blocked by it (5), the deferral question conflicts with its blocking role (4), and D's effect on decision A isn't flagged (3). Deferred items are still open.
**Findings**: 1, 3, 4, 5.

### Standards
**Summary**: Fixes 11, 13 (Before) and 17 confirmed. 0022 matches its peers' conventions. Small gaps in how commands are recorded (2, 9, 10) and two cross-reference style points (11, 12). Deferred items are still open.
**Findings**: 2, 9, 10, 11, 12.
