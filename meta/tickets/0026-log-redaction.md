---
ticket_id: 0026
title: "Log Redaction"
date: "2026-12-07T19:39:42+00:00"
author: DavidHoskins
type: task
status: review
priority: high
parent: "0024"
tags: [logging, security, privacy]
---

# 0026: Log Redaction

**Type**: Task
**Status**: Review
**Priority**: High
**Author**: DavidHoskins

## Summary

Add one `RedactionFilter` on the root handler that removes personal data and
secrets from every log record, by key and by pattern, configured by
`LOG_REDACT_FIELDS` and `LOG_REDACT_HMAC_KEY`.

## Context

Sensitive data is sanitised centrally, not at each call site (6.5, OWASP
Logging Cheat Sheet). Secrets such as API keys are never logged
(ADR-0009). The filter has to be in place before step 3 logs anything about
clients or documents.

## Requirements

- `LOG_REDACT_FIELDS`: comma-separated `name[:strategy]`, strategy `mask`,
  `redact` or `hash` (default `redact`); default as in 6.7. Unknown
  strategies or blank names stop startup.
- `LOG_REDACT_HMAC_KEY`: required when any field uses `hash`; startup fails
  otherwise. Held as a secret, never logged or shown in a validation error.
- The filter walks nested dicts and lists in the record's context fields and
  applies each key's strategy:
  - `mask` for emails: `j***@neviswealth.com`
  - `redact`: `"[REDACTED]"`
  - `hash`: HMAC-SHA256 with `LOG_REDACT_HMAC_KEY`, the same value always
    giving the same token
- Regex safety net: emails, and IBAN- and phone-like strings, in the message
  text and in exception messages.
- The API key header and `api_keys` are always redacted, whatever
  `LOG_REDACT_FIELDS` says.
- `Settings` uses `hide_input_in_errors=True` (pydantic-settings), so a
  settings error never echoes a value: it happens before logging is set up,
  so the filter can't catch it (0025 review).
- The filter is on the root handler, so uvicorn's, opensearch-py's and
  httpx's records pass through it.
- `.env.example` and the README list both variables and the format.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] Given a record with every default field, nested in dicts and lists,
      none of the values reach the output; emails are masked (unit).
- [x] Given `hash`, the same value gives the same token and the raw value
      isn't in the output; without `LOG_REDACT_HMAC_KEY`, settings fail
      (unit).
- [x] An email or IBAN in a message string or an exception message is
      replaced (unit). In part: upper-case IBANs and ASCII emails only;
      lower-case IBANs and emails with non-ASCII characters pass through.
- [x] A third-party logger's record is redacted too (unit).
- [x] A record carrying an API key, under any configuration, doesn't show
      it (unit). In part: the key is found by its name (the fixed
      credential names and the `password`, `_token`, `_secret`, `_api_key`
      rule); camelCase names such as `xApiKey` and two bare string
      arguments (`"%s: %s", name, value`) are not caught.
- [x] Given an invalid value for a setting, the settings error names the
      variable but not the value (unit).
- [x] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0025
- Blocks: 0027

## Assumptions

- None.

## Technical Notes

- pydantic-settings decodes list fields as JSON by default; the
  comma-separated format needs a plain string field parsed by a validator
  (or `NoDecode`).

## Drafting Notes

- 8.4 said the API key header is on the redaction list, but the 6.7 default
  doesn't include it. It is redacted always, not through the configurable
  list, so dropping a field can't expose a secret (design 6.5 and 8.4
  updated with these tickets).

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.5, 6.7, 7.1, 8.4)
- Decisions: `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0024
