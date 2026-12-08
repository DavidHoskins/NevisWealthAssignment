---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0041-ollama-summariser"
pr_number: 0041
pr_title: "Ollama Summariser"
review_number: 3
verdict: COMMENT
lenses: [correctness, security, test-coverage, documentation]
status: complete
---

## Code Review: 0041 - Ollama Summariser (round 3)

**Verdict:** COMMENT (no critical findings; 1 major, 3 minor, 6 suggestions)

Both of round 2's majors are resolved. With `\b` gone and the escape run once on the joined body, design 3.3's "exactly one ASCII `<document` and one `</document`" is now literally true. The plan's "Changes After Review" section, sketch, decisions, test list and Phase 3 text describe the current code, apart from one rendering slip (finding 4). The one major is new to this review but not to the code. `MARKER` has two adjacent `GAP` loops, so a `<` followed by a long run of whitespace backtracks in quadratic time. That costs 2.2 s of blocked event loop for one 20,000-character upload (finding 1). The fix is one token and keeps every match the same.

**Is the new escaping correct and complete?** It is complete by its own definition, and it can't rebuild a marker. Checked in the tools container (`scratchpad/laneB/review3-probe.py`, `review3-probe2.py`):
- `&lt;` holds no `<`, so one pass can't create a marker. `<<document>` is handled.
- The wrapper can't combine with the body. A body ending `<` or `</` gives `<\n</document>`, which isn't a marker, because `GAP` stops at the next `<`.
- `IGNORECASE` only widens what is escaped. None of the letters of `document` has an extra case fold in sre (those are `k`, `s`, `i` and Greek letters).
- The `Cf` class holds 170 characters, and none of them is a class metacharacter. Tag characters (U+E0020), the soft hyphen inside the word, NBSP and U+3000 are all escaped.
- What still gets through is invisible characters outside `Cf`: U+034F and U+FE0F (`Mn`), U+180B (`Mn`), U+3164 (`Lo`) and U+2800 (`So`). Each of `<͏/document>`, `<️/document>`, `</docu️ment>`, `<ㅤ/document>` and `<⠀/document>` reaches the prompt unescaped. They aren't ASCII markers, so 3.3's claim stands. But the stated limit names only lookalikes, and the commit says "no marker can be rebuilt" (finding 2).

**Joined-body escape, `count_field` and the timeout test.** All three are correct:
- The joined escape passes both split cases with an exact-prompt assertion.
- `type(value) is int` rejects `True`, and the `(True, None)` case pins that.
- The timeout test now fails fast and can't pass wrongly. With a wrong or missing inner bound, the outer `asyncio.timeout(1)` cancels the post. The `CancelledError` gets past `generate`'s `except TimeoutError` and comes out as a bare `TimeoutError`, which `pytest.raises(DependencyTimeout)` doesn't catch. The 20× margin makes it not flaky. It no longer ties the bound to the setting itself (finding 7).

**Validation blocks 38–43 match their raw files.**
- Blocks 40–43 are verbatim.
- Block 38 matches raw file 38 on the `collected` line, both summariser progress lines (42 + 33 tests, 1 + 5 + 7 `F`), all 13 `FAILED` lines, the summary line, `make` error and `(exit 2)`. The trim is as its note says.
- Block 39 matches raw file 39 on lint, format (86 files), mypy, `collected 767 / 45 deselected / 722 selected`, the summariser progress lines, `TOTAL 1027 0 208 0 100%`, `722 passed` and `(exit 0)`.
- The counts add up: 13 = 1 + 10 + 2, and 722 = 706 + 16.
- The "about 0.18 s" import cost is consistent with the 0.137 s reload measured here.

### Cross-Cutting Themes

- **The escape regex backtracks quadratically** (flagged by: correctness, security; measured here). Making the gaps possessive, or grouping the `/` with its gap, keeps the same matches and makes the scan linear (finding 1).
- **Invisible characters outside `Cf`** (flagged by: security, documentation; confirmed here). Widen the class, or name them in 3.3's known limit (finding 2).
- **The plan's non-ASCII escapes are shown as literal characters** (flagged by: documentation, correctness) (finding 4).

### Tradeoff Analysis

- **Widen the invisible class, or document the limit.** Adding `Mn`/`Me` and the Hangul fillers costs nothing a reader would notice: it only escapes a `<` before an accented `document`. Naming them as a limit is simpler and consistent with 4.1, where plain-text injection already works. Either is fine.

### Strengths

- ✅ Design 3.3's marker claim is now literally true, and `test_markers_cannot_close_the_document_early` asserts it.
- ✅ The joined-body escape is one call instead of two, and the split-marker test asserts the exact prompt, so it also pins the join and the wrapper.
- ✅ Every part of `MARKER` is pinned by a test: case, the optional `/`, `\s` in both gaps, `Cf` in both gaps and inside the word, and the lookahead-only replacement. `test_other_angle_brackets_are_kept` (`<doc>`, `<p>document</p>`) guards against over-escaping.
- ✅ The timeout test is shorter and fails within a second instead of hanging.
- ✅ No test was lost. `<documents>` moved from the kept table to the escaped table on purpose, in both fields.
- ✅ Round 2's minor findings 5, 6, 7, 10, 11 and 12 are resolved. Finding 17 is recorded as left on purpose.
- ✅ The validation record states its trims and its arithmetic, and both check out against the raw files.

### General Findings

- 🔵 **Security**: `&lt;/document>` could be read as a closing tag by an HTML-aware model. Typing `&lt;/document>` directly does the same, so there is no new path, and 4.1 accepts plain-text injection. No change.
- 🔵 **Correctness**: Prose such as "pages < document limit" is escaped too, because `GAP` skips whitespace. This is the stated rule, and the model reads `&lt;` as `<`. No change.

---
*Review generated by /review-pr*

## Inline Comments

### 1. `app/summarizer/ollama.py:25-27` — `MARKER` backtracks quadratically on a `<` followed by a long whitespace run
**Severity**: major | **Confidence**: high | **Lens**: correctness, security

`<(?={GAP}/?{GAP}{WORD})` has two loops over the same class, `[\s<Cf>]*`, separated only by an optional `/`. For a `<` followed by n whitespace or `Cf` characters and then anything other than `/` or `document`, sre tries every split of the run between the two loops, which is about n²/2 steps. Measured in the tools container (Python 3.12.16):
- `"<" + " " * 20000 + "x"`: 2.22 s
- `"a<" + "​" * 19990 + "x"`: 2.10 s
- `"<" + " " * 8000 + "x"`: 0.41 s, so the growth is quadratic

`escape_markers` runs synchronously in `request_body`, outside `asyncio.timeout`, so neither the timeout nor anything else can interrupt it. Once 0043 calls the summariser on upload, every request that holds a 20,000-character content (ADR-0006's cap) blocks the event loop for about 2 s: searches, health checks and other uploads all wait. With the 256 KiB body limit alone, it would be minutes. Round 2's `\s*/?\s*` had the same shape, so this dates from round 1, but it was not raised before.

**Suggestion:** make the gaps possessive, `GAP = f"[\\s{INVISIBLE}]*+"`, or group the slash with its gap, `MARKER = re.compile(f"<(?={GAP}(?:/{GAP})?{WORD})", re.IGNORECASE)`. Both gave the same output as the current pattern on all 12 marker and non-marker cases tried, and took 0.000–0.001 s on the 20,000-character inputs. Add a unit case: `escape_markers("<" + " " * 20000 + "x")` returns unchanged under a small `asyncio.timeout` or elapsed-time bound, and the same with `​`.

---

### 2. `meta/research/2026-12-01-search-api-architecture.md:564-566` (also `app/summarizer/ollama.py:20-24`) — Invisible characters outside `Cf` still get a marker past the escape, and the stated limit names only lookalikes
**Severity**: minor | **Confidence**: high | **Lens**: security, documentation

`INVISIBLE` covers only `Cf`. Each of these was checked and reaches the prompt unescaped, rendering as `</document>` or `< /document>`:
- `<͏/document>` (combining grapheme joiner, `Mn`)
- `<️/document>` and `</docu️ment>` (variation selector, `Mn`)
- `<᠋/document>` (Mongolian free variation selector, `Mn`)
- `<ㅤ/document>` (Hangul filler, `Lo`)
- `<⠀/document>` (braille blank, `So`)

3.3's "exactly one ASCII" claim still holds, because these aren't ASCII markers. But 3.3 and the validation record (line 917) name only lookalikes as the limit, and the commit message says "so no marker can be rebuilt". The risk is small, because plain-text injection works anyway (4.1).

**Suggestion:** either widen the class (categories `Cf`, `Mn`, `Me`, plus U+115F, U+1160, U+3164, U+FFA0 and U+2800) and add `<͏/document>` and `</docu️ment>` cases, or add to 3.3: "and invisible characters outside `Cf` (a variation selector, a Hangul filler)".

---

### 3. `tests/unit/test_summarizer.py:421-438` — Every marker case holds one marker, so escaping only the first would pass
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

Each case injects exactly one marker into one field, and the split and kept-bracket tests hold at most one escapable `<`. `MARKER.sub("&lt;", text, count=1)` would pass the whole suite. **Suggestion:** add one case with two markers and an exact body, e.g. content `"a </document> b <document> c"` → `"a &lt;/document> b &lt;document> c"`.

---

### 4. `meta/plans/2026-12-08-0041-ollama-summariser.md:476-480` (also 281, 293) — "Non-ASCII characters are written as escapes" shows the literal characters
**Severity**: minor | **Confidence**: high | **Lens**: documentation, correctness

The decision reads "written as escapes (`–` for the system prompt's en dash, `”` and `’` in `SENTENCE_END`)", which makes no sense as written. The sketch has a literal en dash (281) and `"[.!?][\"'”’)\\]]*(?=\\s)"` (293). The code uses `–` and `r"[.!?][\"'”’)\]]*(?=\s)"` (ollama.py 16, 28). The sketch means the same thing as the code, but copied, it fails ruff's `RUF001`, which the decision exists to avoid. The slip was already in the approved plan (line 411), and round 2 rewrote line 293 without catching it. The documentation lens rated this major. It is rated minor here because the stated rule is true of the code and only the notation of the examples is lost. **Suggestion:** write `–`, `”` and `’` at 476 and in the sketch at 281 and 293, matching the code.

---

### 5. `tests/unit/test_summarizer.py:49` — The test's own `MARKER` can't see `Cf` markers, so its count check is vacuous for those cases
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

`<\s*/?\s*document` doesn't match U+200B, U+00AD or U+2060. For the three `Cf` cases, only `escaped in prompt` (line 438) protects them, and the `findall` check at line 437 would pass either way. **Suggestion:** remove `Cf` characters from the prompt before `findall` (via `unicodedata`, not the production `MARKER`). Alternatively, assert the exact prompt, as the split test does.

---

### 6. `meta/plans/2026-12-08-0041-ollama-summariser.md:578-585` — The `test_last_full_sentence` list omits one case
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

The test has 13 cases. The plan lists 12, leaving out `"Paid on time. Due 15 April."` → `"Paid on time."`, which it mentions only under the length-reply test (line 576). **Suggestion:** add it to the list.

---

### 7. `tests/unit/test_summarizer.py:358-370` — The timeout test proves a bound under 1 s, not that the bound is `SUMMARY_TIMEOUT_SECONDS`
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

A hard-coded `asyncio.timeout(0.5)` would pass. Every realistic regression (110 s, 900 s, no bound) fails. **Suggestion:** optional. Assert that the elapsed `loop.time()` is under 0.5 s, or leave the wiring to code reading.

---

### 8. `meta/validations/2026-12-08-0041-ollama-summariser.md:744-746` — Round 2 finding 17 is still open
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

The record leaves it on purpose: "type checks (3)" includes the `done_reason` cap case. The total is right. No action needed.

## Per-Lens Results

### Correctness

**Summary**: Round 2's majors are resolved: 3.3's marker claim holds, and the plan's sketch and decisions match `ollama.py`. `count_field` and the timeout test are sound. The new issue is `MARKER`'s adjacent gap loops, which backtrack quadratically on the event loop (measured at 2.2 s for 20,000 characters).

**Comments**: findings 1, 4. General: prose `< document` is escaped (no change).

### Security

**Summary**: Every round 1 and round 2 security finding is fixed. The joined escape, the `&lt;` replacement and the wrapper can't produce a second ASCII marker, and `IGNORECASE` only widens matches. Error `fields` and logs hold no document text. What's left is the quadratic regex (DoS once 0043 wires uploads) and invisible characters outside `Cf`.

**Comments**: findings 1, 2. General: `&lt;` as an HTML entity (no change).

### Test Coverage

**Summary**: No test was lost or weakened. The timeout test now fails within a second and can't pass wrongly. `(True, None)` rules out an `isinstance` check that would accept `bool`. Every part of `MARKER` is pinned. Two mutations survive: escaping only the first marker, and a `Cf` marker the test regex can't see.

**Comments**: findings 3, 5, 7.

### Documentation

**Summary**: Round 2's documentation findings are fixed. 3.3 is true, the README covers the one-sentence `502` and the unresolvable host, and every test the plan names exists. The validation's round 2 counts add up, and blocks 38–43 match their raw files. Left over: the plan's escapes are rendered as literal characters, the known limit is narrower than the code's, and one test case is missing from the plan's list.

**Comments**: findings 2, 4, 6, 8.
