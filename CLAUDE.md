# Project rules

Read before starting any work. The design is in `meta/research/2026-12-01-search-api-architecture.md` and `meta/decisions/`.

1. **No code comments.** Keep documentation to the bare essentials.
2. **Explain every code change.** After each change, explain to the user what was done, why, and how it affects the rest of the codebase. Keep going, answering questions, until the user confirms they understand it. Don't move on before that.
3. **Test-driven development.** Write the tests first and review them with the user to confirm they cover what's wanted. The user runs the tests before any production code is written. No implementation until the user has done so.
4. **Simplify with a fresh agent.** When a change is complete, start a new agent to run the `simplify` skill on it, keeping the change as small and to the point as possible.
5. **Everything runs in Docker,** through the `Makefile`, on Linux (WSL Ubuntu on this machine). Nothing is installed or run directly on the host.
