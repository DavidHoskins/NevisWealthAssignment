# Project rules

Read before starting any work. The design is in `meta/research/2026-12-01-search-api-architecture.md` and `meta/decisions/`.

1. **No code comments.** Keep documentation to the bare essentials.
2. **Explain every code change.** After each change, explain to the user what was done, why, and how it affects the rest of the codebase. Keep going, answering questions, until the user confirms they understand it. Don't move on before that. Under `/orchestrate`, the explaining happens in the PR walkthrough at the end of each ticket, until the user confirms they understand it.
3. **Test-driven development.** Write the tests first and review them with the user to confirm they cover what's wanted. The user runs the tests before any production code is written. No implementation until the user has done so. Under `/orchestrate`, the agent writes the failing tests and runs them through `make` itself before production code; the user sees them in the PR walkthrough. Configuration with no code to test is verified by commands instead: the agent runs them before and after the change, and records each command and its output in `meta/validations/`.
4. **Simplify with a fresh agent.** When a change is complete, start a new agent to run the `simplify` skill on it, keeping the change as small and to the point as possible.
5. **Everything runs in Docker,** through the `Makefile`, on Linux (WSL Ubuntu on this machine). Nothing is installed or run directly on the host.
6. **One branch per ticket.** All work for a ticket, including its plan and documentation, happens on a branch created for it from `master`: `ticket/<number>-<slug>`. Once the user approves the plan, commit it on that branch on its own, before any implementation. The agent commits its own work at sensible points: before each commit, show the user the files and the message and wait for their OK.
7. **Keep documentation correct.** When you notice an error or something out of date in any document, raise it with the user and propose the fix, even if it's outside the current task. Only change it once the user agrees.
