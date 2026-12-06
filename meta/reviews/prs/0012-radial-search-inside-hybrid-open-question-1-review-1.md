---
date: "2026-12-06"
type: pr-review
skill: review-pr
target: "ticket/0012-radial-search-inside-hybrid-open-question-1"
pr_number: "0012"
pr_title: "Radial Search Inside Hybrid (Open Question 1)"
review_number: 1
verdict: COMMENT
lenses: [correctness, documentation, architecture, standards]
status: complete
---

## Code Review: 0012 - Radial Search Inside Hybrid (Open Question 1)

**Verdict:** COMMENT (no critical findings; 3 major)

The spike is sound and well recorded. The numbers support the conclusions:
the Lucene/cosine conversions, the 0.52/0.547 controls either side of the
bill's 0.5464, the hybrid scores 0.7 and 0.0007 from min_max with weights
[0.3, 0.7], the 1 and 3 chunk counts, and the claim that no threshold
separates 0.093 from 0.226. Open question 1 is resolved correctly. The
problems are in the follow-up documents. The amended 0021 test can't work as
written. 0022 has framing problems. Several design and ADR statements now
disagree with the measured data.

### Cross-Cutting Themes

- **0021's "electricity bill" query matches lexically** (flagged by:
  correctness, documentation, architecture). The 4.3 `multi_match` sub-query
  matches the bill's title, so the radial threshold control can't return "no
  documents". This undoes the plan's own rule that the pair must be kept
  apart from the lexical sub-query.
- **The design and ADRs still say the brief's example works**
  (architecture, documentation). See the 4.4 bands, the Summary, ADR-0003
  and ADR-0004.
- **The plan and ticket 0012 don't record the final state and scope**
  (documentation, standards).
- **Commands aren't recorded as they were run** (standards, documentation):
  the `MODEL` lookup and the placeholder request bodies.

### Strengths

- ✅ The controls tell the causes apart. `search_pipeline=_none` fails with
  "model_id must be provided". `k: 10` lets the garden notes back in. 0.52
  and 0.547 bracket the bill's measured score.
- ✅ "address proof" shares no words with the bill, so only the neural
  sub-query can return it: a clean test of radial search.
- ✅ The verdict keeps the mechanism (question 1, works) apart from model
  quality (question 2). The unmet plan criterion is left unticked.
- ✅ The definitions that worked are given in full with `<MODEL>`, for
  0017/0018. Scratch names keep the real names free.
- ✅ The validation records the same before and after commands. Front
  matter, file names and the "Resolved (NNNN)" style follow the conventions.
  The plan was committed on its own first.
- ✅ Splitting the mechanism test (0021) from the brief's example (0022)
  gives each ticket one concern.

## Findings by Severity

### Major

1. **`meta/tickets/0021-radial-search-integration-test.md:37-41`: "electricity bill" matches lexically, so the threshold control can't pass and the test doesn't isolate radial search**
   **Severity**: major | **Confidence**: high | **Lens**: correctness, documentation, architecture

   The bill's title is "Electricity bill, March 2026", and its content has
   "Electricity" and "Billing" (which stems to "bill"). So the `multi_match`
   sub-query (`2<75%`) matches, and the hybrid query returns the bill
   whatever `min_score` is: with `min_score` above 0.814 the bill still
   comes back, at about 0.3. The positive case doesn't prove the neural path
   either, and the acceptance criterion "fails if the threshold is set far
   above" can't hold. The quoted 0.63/0.814 are neural-only scores: 0012
   never ran a hybrid query for "electricity bill".
   **Suggestion**: use "utility bill". It's already measured: cosine 0.579
   (Lucene 0.7893) for the bill and 0.0072 for the garden notes, and
   "utility" isn't in the bill, so the lexical side is kept out. Put the
   control just above 0.7894. Or run the control on the neural sub-query
   alone. Say the quoted numbers are neural-only.

2. **`meta/tickets/0022-brief-address-proof-example.md:42-43`: the fixed 0.35 threshold rules out candidates 2 and 3**
   **Severity**: major | **Confidence**: high | **Lens**: architecture, correctness

   Radial search at 0.35 drops the bill (cosine 0.093) before a search
   pipeline re-ranker runs, so option D can't bring it back. A different
   model (candidate 2) has a different cosine distribution, and 0.35 is
   MiniLM-specific. The acceptance criterion ("at the 0.35 threshold") and
   the Assumptions make both candidates fail by construction. A working D
   would also reopen 4.4 and ADR-0003.
   **Suggestion**: say candidate 3 replaces or lowers the radial cut and
   puts the absolute check on the re-rank score, and candidate 2 brings its
   own threshold. Limit the 0.35 assumption to candidate 1.

3. **`meta/tickets/0022-brief-address-proof-example.md:80-81`: the "v2, not an edit in place" note contradicts design 1.2, and 0022 comes last in the order**
   **Severity**: major | **Confidence**: high | **Lens**: architecture

   Design 1.2 (line 179) and Future Work (line 1379) say that during
   development everything stays at v1 and the cluster is wiped. 0022 is
   also listed last in epic 0011, after 0016–0018 and 0021, but every
   candidate changes what those tickets build: the ingest script, the model
   and its 384 dimension, the search pipeline. The design's rule is that
   open questions are answered before code depends on them.
   **Suggestion**: replace the note with the design's v1-and-wipe rule, and
   move 0022 next to 0012/0013 in the epic order. Or raise a change to 1.2.

### Minor

4. **`meta/research/2026-12-01-search-api-architecture.md:1090-1093`: the 7.3 pair rule leaves out lexical isolation**
   **Severity**: minor | **Confidence**: high | **Lens**: correctness

   "Pairs well clear of the threshold" isn't enough: a pair that also
   matches `multi_match` passes whatever `min_score` is.
   **Suggestion**: add "and share no lexical match with the document (so
   `2<75%` fails)".

5. **`meta/research/2026-12-01-search-api-architecture.md:571` (and 48, 1406; ADR-0003:102; ADR-0004:39): statements that the brief's example works now disagree with the data**
   **Severity**: minor | **Confidence**: medium | **Lens**: documentation, architecture

   4.4's bands say "below about 0.2 for unrelated text", but "NevisWealth"
   scored 0.226 and the related "address proof" 0.093. The Summary, ADR-0003
   ("both brief examples are handled by design") and ADR-0004 ("Good enough
   to connect 'address proof' with 'utility bill'") still claim success.
   Only the open question 2 row has the evidence.
   **Suggestion**: add a short qualifier pointing to open question 2 / 0022
   in the Summary and 4.4, and note on the ADRs that 0022 is reviewing the
   claim (rule 7, raise with the user).

6. **`meta/research/2026-12-01-search-api-architecture.md:564-568`: the 4.4 heading and ADR-0003 still treat B as the live fallback**
   **Severity**: minor | **Confidence**: medium | **Lens**: architecture

   Line 555 still reads "Decision: A, … with B as the fallback". ADR-0003's
   "Absolute relevance check" doesn't mention that 0012 confirmed A.
   **Suggestion**: change the heading to "Decision: A, radial search in the
   engine (confirmed 0012)", and add a one-line note to ADR-0003.

7. **`meta/tickets/0022-brief-address-proof-example.md:53-54`: "an unrelated document return no documents" is ambiguous**
   **Severity**: minor | **Confidence**: medium | **Lens**: correctness

   It mixes up queries and documents.
   **Suggestion**: split it: (a) "NevisWealth" returns no documents;
   (b) "address proof" returns the bill and not the garden notes.

8. **`meta/tickets/0022-brief-address-proof-example.md:39-41`: embedding the LLM summary makes search depend on the LLM, and the costs leave this out**
   **Severity**: minor | **Confidence**: medium | **Lens**: architecture

   Candidate 1 contradicts 2.2 ("summary … not searched"), makes ranking
   depend on qwen's output, and widens the 4.1 prompt-injection risk. Only
   memory, ingest time and search delay are costed.
   **Suggestion**: add to the evaluation which sections and ADRs each
   candidate touches (2.2/2.4/4.1/ADR-0006; 2.2/ADR-0004; 4.4/ADR-0003).

9. **`meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:6`: the plan's status and Phase 4 checks aren't final**
   **Severity**: minor | **Confidence**: medium | **Lens**: documentation

   `status: approved`, the Phase 4 manual checks are unticked, and there's
   no `simplify` item, whereas the 0009 plan is `complete`.
   **Suggestion**: set `status: complete` and tick the checks at close, as
   in 0009.

10. **`meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:421-422` (Phase 4 `git status` criterion): the plan doesn't record the extra scope**
    **Severity**: minor | **Confidence**: medium | **Lens**: documentation, standards

    The branch also changes 0011 and 0021 and adds 0022, decided with the
    user. The plan's ticked `git status` check lists only the design, the
    notes and the validation.
    **Suggestion**: add a line to Phase 4 recording these changes, and
    update the criterion.

11. **`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:120-139, 166-176, 260-271`: request bodies are placeholders, and `<radial>` doesn't substitute into valid JSON**
    **Severity**: minor | **Confidence**: high | **Lens**: standards, documentation

    The header says the bodies are named files, but section 3 uses
    `@<Q(...)>` and section 4 reduces three commands to
    `<neural-only query, …>`. `{"query_text": …, <radial>}` with
    `{"min_score": 0.675}` gives nested braces, which is invalid JSON.
    **Suggestion**: define `<radial>` as a bare member (`"min_score": 0.675`)
    and write calls as `Q("address proof", "min_score": 0.675)`, as the plan
    does. Use one naming style, or reword the header sentence.

12. **`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:81-93`: `doc-1.json`/`doc-2.json` aren't shown, and it's unclear whether `id` was set**
    **Severity**: minor | **Confidence**: medium | **Lens**: documentation

    The garden repeat separator isn't given either, and it affects the
    chunk count. 0021 and 0022 are told to reuse these documents as the
    baseline.
    **Suggestion**: show the bill's JSON body, add one line on how the
    garden content was built, and say whether `id` was set.

13. **`meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:18-19` (and 64-65): the `MODEL` lookup isn't recorded, and `echo $MODEL` has no `(exit N)`**
    **Severity**: minor | **Confidence**: high | **Lens**: standards, documentation

    Rule 3 and the plan ask for every command with its output and
    `(exit N)`.
    **Suggestion**: record the actual lookup command, its output and
    `(exit 0)`.

14. **Ticket 0012 (`meta/tickets/0012-radial-search-inside-hybrid-open-question-1.md`, not in the diff): not updated**
    **Severity**: minor | **Confidence**: medium | **Lens**: documentation

    It's still `status: draft` with the criteria unticked, and "Blocks:
    0013, 0017, 0018" (line 69) leaves out 0022, which says "Blocked by:
    0012".
    **Suggestion**: at close, set it to done, tick the criteria, and add
    0022 to Blocks.

15. **Epic 0011 (`meta/tickets/0011-step-1-search-engine-foundations.md:22, 33, 58`, outside the hunks): the scope still says step 1 answers only questions 1 and 3**
    **Severity**: minor | **Confidence**: medium | **Lens**: architecture

    0022 brings part of question 2 into step 1.
    **Suggestion**: update the Summary and Context to say 0022 spikes the
    brief's example in step 1, and that calibration stays in a later step.

16. **Design 4.4 (`meta/research/2026-12-01-search-api-architecture.md:579`, outside the hunks): option D is "not planned work", but 0022 plans to try it**
    **Severity**: minor | **Confidence**: medium | **Lens**: documentation

    **Suggestion**: change it to "(a candidate in 0022)", raised with the
    user first (rule 7).

### Suggestion

17. **`meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:8`: the title drops "(Open Question 1)"**
    **Severity**: suggestion | **Confidence**: medium | **Lens**: standards

    Use the full ticket title, as the notes and plan do.

18. **`meta/tickets/0011-step-1-search-engine-foundations.md:120`: References → Notes lists only 0009's notes**
    **Severity**: suggestion | **Confidence**: low | **Lens**: standards

    Add the 0012 notes.

19. **`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:97-99`: section 2's positive half rests on a query with no hits**
    **Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

    Point to section 3's `k: 10` and 0.52 hits, which also name no pipeline
    and no `model_id`, as the positive proof.

20. **`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md:184-185`: 0017's search pipeline `version` assumption isn't answered**
    **Severity**: suggestion | **Confidence**: low | **Lens**: documentation

    Say whether a GET returned `version: 1`, or say that only the PUT was
    checked.

---
*Review generated by /review-pr*
