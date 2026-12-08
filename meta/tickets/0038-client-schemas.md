---
ticket_id: 0038
title: "Client Schemas"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0031"
tags: [schemas, pydantic, validation, clients]
---

# 0038: Client Schemas

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the `ClientCreate` request model and the `Client` response model (5.2),
with strict validation at the edge: trimmed, non-blank, length-capped
fields, a valid email kept as sent, http(s) social links, and unknown fields
rejected.

## Context

Every request is validated by Pydantic, and unknown fields are rejected
(principle 5, 5.2, ADR-0008). The brief's spec requires `first_name`,
`last_name` and `email`; `description` and `social_links` are optional.
3.1 stores the email as sent (trimmed only) and folds only the uniqueness
key. Validation messages reach the `422` body, so they must never echo a
value (0028 review).

## Requirements

- `app/schemas/clients.py`:
  - `ClientCreate`, `extra="forbid"`: `first_name` and `last_name` (1–100),
    `email` (a valid address, ≤254), `description` (≤2,000, optional),
    `social_links` (≤10 http(s) URLs, optional). Strings are trimmed and
    NFC-normalised; blank required fields fail.
  - `Client`: `id`, `first_name`, `last_name`, `email`, `description`
    (`null` when unset), `social_links` (`[]` when unset); every key always
    present (5.2).
- The email is validated as an address but kept as sent (trimmed only);
  the uniqueness key (the email key, design 3.1) is computed in
  one place for 0039 and 0040.
- Each social link is validated as an http(s) URL with a host and a
  maximum length, and kept as sent.
- No validation message holds the submitted value.
- Design 3.1 and 5.2 record NFC, the kept email and the kept links.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] Each limit is accepted at its maximum and refused one over (unit).
- [x] Blank and whitespace-only names, an invalid email, a non-http(s) or
      host-less link, 11 links and an unknown field each fail (unit).
- [x] `John.Doe@NevisWealth.COM` is kept as sent, and its uniqueness key
      is `john.doe@neviswealth.com` (unit).
- [x] A name in decomposed form (`Jose` + U+0301) is stored composed (unit).
- [x] For each invalid case, the error's `msg` doesn't contain the input
      (unit).
- [x] `Client` serialises an unset `description` as `null` and unset
      `social_links` as `[]` (unit).
- [x] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0037
- Blocks: 0039

## Assumptions

- None.

## Technical Notes

- Pydantic's `EmailStr` returns the normalised address: the domain is
  lower-cased (`John.Doe@NevisWealth.COM` → `John.Doe@neviswealth.com`,
  checked in the `tools` image while drafting). Use it for the check and
  the key, not for the stored value.
- Pydantic's `HttpUrl` adds a trailing slash and lower-cases the host
  (`https://LinkedIn.com` → `https://linkedin.com/`); validate with it or
  `urlsplit`, but store the string as sent.
- The URL's maximum length is the plan's choice (e.g. 2,048).
- The email's local part may contain `/`, `?` or `#`; 0032 shows whether
  the reservation ID stays inside its path (4.1).

## Drafting Notes

- NFC on write follows the 0019 review: decomposed accents split or escape
  the analyzers, and the fix belongs in the write path. NFC keeps canonical equivalence.
  `q` stays NFKC (4.1, step 4).

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (3.1, 4.1, 5.2, 5.4, 5.5, 7.1)
- Decisions: `meta/decisions/ADR-0001-python-fastapi-stack.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
