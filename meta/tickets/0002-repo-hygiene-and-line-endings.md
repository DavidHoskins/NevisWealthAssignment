---
ticket_id: 0002
title: "Repo Hygiene and Line Endings"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0001"
tags: [scaffolding, git]
---

# 0002: Repo Hygiene and Line Endings

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `.gitattributes`, extend `.gitignore` and add `.dockerignore`, so files
keep LF line endings in the Linux containers, and secrets and generated files
are never committed or copied into images.

## Context

The repo is on `F:` and edited from Windows. Git on Windows converts text
files to CRLF on checkout by default, which breaks the `Makefile`, shell
scripts and `.env` inside the Linux containers. The design says this must be
in place before any code is added (6.6).

## Requirements

- `.gitattributes` with `* text=auto eol=lf`, and binary rules for files
  that must not be changed (for example `*.pdf binary`).
- `.gitignore` additions: `.env`, `certs/`, `opensearch/security/internal_users.yml`,
  Python caches (`__pycache__/`, `.pytest_cache/`, `.mypy_cache/`,
  `.ruff_cache/`), coverage output, `.venv/`.
- `.dockerignore` keeping these out of the build context: `.git`, `.env`,
  `certs/`, `meta/`, caches, `.venv/`, the assignment PDF.
- Existing files are renormalised (`git add --renormalize .`) if any are
  stored with CRLF.

## Acceptance Criteria

- [ ] `git ls-files --eol` shows `i/lf` for every text file.
- [ ] A fresh checkout on Windows gives `w/lf` for text files.
- [ ] `git check-ignore .env certs/x opensearch/security/internal_users.yml`
      lists all three paths.
- [ ] The assignment PDF is unchanged (`git diff` is empty for it).

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: 0003

## Assumptions

- No existing file needs CRLF.

## Technical Notes

- Verification is by commands, not unit tests: there's no code to test here
  (see the 0001 drafting notes on TDD for configuration tickets).

## Drafting Notes

- `meta/` is excluded from the Docker build context because the images don't
  need the design documents.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.6, 8.5)
- Parent: 0001
