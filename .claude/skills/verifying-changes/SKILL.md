---
name: verifying-changes
description: Use before reporting a task done, before starting a dev server, simulator, browser or e2e run to check your own work, and when unsure how much verification a diff needs. Picks the cheapest check that can see the change and says how to report what did not run.
metadata:
  upstream-repo: PostHog/posthog
  upstream-path: .agents/skills/verifying-changes
  upstream-commit: 6d0e5929895dbe5a957d81c161e787055581c753
---

# Verifying changes

Run the cheapest check that can see what the diff changed. Stop there. Each layer costs about ten times the one before.

- Repo commands first: Makefile, `package.json`, justfile, mise tasks, AGENTS.md.
- Reading code does not verify visual or UX work. Render it.
- Tests: `real-world-testing`.
- While iterating, run the nearest test. The full suite is the pre-push or CI job.

| Layer | Check                | Examples                        |
| ----- | -------------------- | ------------------------------- |
| 1     | Lint, type, build    | `shellcheck`, `tsc --noEmit`    |
| 2     | Nearest test         | `go test ./pkg/x/...`           |
| 3     | Generated artifacts  | Regenerate, commit the diff     |
| 4     | Isolated render, run | Storybook story, CLI on fixture |
| 5     | The running thing    | Dev server, the real command    |
| 6     | End to end           | Playwright, staging deploy      |

| Change                   | Enough                                                | Wasted |
| ------------------------ | ----------------------------------------------------- | ------ |
| Pure logic               | 2                                                     | 5      |
| Source of generated code | 3, plus 2                                             | 6      |
| Migration                | 2, plus run it up and down                            | 4      |
| UI component             | 4: compare before and after; 5 if data wiring changed | 5      |
| CSS only                 | 4                                                     | 2      |
| CLI flag or output       | 4                                                     | 6      |
| Shell script, dotfile    | 1, run once. Launchd, brew, mise: layer 5             | 6      |
| CI workflow              | 1. Push only if triggers or permissions changed       | 2      |
| Config, routing, env     | 5                                                     | 6      |
| Docs, skills             | 1: links resolve, it renders                          | 2 up   |

- A mixed diff needs the highest layer among its kinds, only for the files of that kind.
- Behaviour across two processes with no test running both: layer 5.
- A change a reader sees: layer 5, real data, 1280 and 390 px, light and dark. Compare element by element with the approved reference. The reference wins over the code.

Done when the report names the layer you stopped at and why the next was not needed. Name each required layer that did not run, with its exact command. Skipped is not passed. A check that printed advice did not run.
