---
date: "2026-12-08"
type: plan
ticket: "0062"
status: approved
---

# 0062: Trade-offs and Next Steps Document (lean plan)

Gather the reasoning from the README, the ADRs, the design and the
evaluation notes into `docs/trade-offs-and-next-steps.md`, in STE.
Documentation only, checked by commands. No stack.

## Outline (target 250-350 lines)

| Section | Lines | Source |
|---|---|---|
| Purpose | 5 | new |
| Trade-offs: 12 subsections of 8-12 lines (Decision, Why, Cost, Evidence) | 130 | README table; ADR-0001 to 0010; design 3.1, 3.4, 4.4; review suggestion on the summary gate |
| Evaluation evidence: one table, caveats | 35 | 0047 note Summary; 0050 note Summary, Caveats; 0045 notes |
| Known limitations | 45 | README list; design 8.7 |
| Next steps: table by group, with `#deployment` | 60 | README Future work; design Future Work, build order 4-6, 8.6 |

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Source map | List each README Trade-offs row, Known limitations bullet and Future work item, each design 8.7 and Future Work row, with its target section (or "left out" and why: author-only, history) | Map in the validation record |
| 2. Write | The document to the outline, in STE | Read-through against the map |
| 3. Fact table | Each figure (0.56, 0.093, 0.226, 0.948, 526 pairs, 33-36 errors, 0.005 margin, latency, memory, 8192 tokens, 40%, 100 chunks) with its source line | Table in the validation record |
| 4. Checks | `ste_check.py`; `link_check.py --pending=…`; the ticket-number grep (note links allowed); the terms grep; `make check` | Output in the validation record |

## Not done

- No README change (0063). No design or ADR change.
- No new measurements: only recorded figures.

## Decisions

- A table per group for next steps, with "Why not now", because the brief
  weighs the decisions, not the wish list.
- Priority: search quality first (the brief's "address proof" example is
  the weakest point), then API completeness, upload robustness,
  deployment, data and operations.
- Next steps name no ticket numbers; the design's build-order steps are
  described by content.
- `#deployment` states that no hosted instance exists and why (scope cut,
  security not built), then design 8.6 option A as the first step.
- The validation record is
  `meta/validations/2026-12-08-0062-trade-offs-and-next-steps.md`.
