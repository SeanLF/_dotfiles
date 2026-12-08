---
name: verifying-changes
description: Use before reporting a task done, before starting a dev server, simulator, browser or e2e run to check your own work, and when unsure how much verification a diff needs. Picks the cheapest check that can see what the diff changed, names the slower layer that would be wasted, and says how to report what wasn't run.
metadata:
  upstream-repo: PostHog/posthog
  upstream-path: .agents/skills/verifying-changes
  upstream-commit: 6d0e5929895dbe5a957d81c161e787055581c753
---

# Verifying changes

Six layers; each costs roughly ten times the one before.
Start at the cheapest layer that can see the change. Go up only when it can't.

| Layer | Check                           | Examples                                                                                 |
| ----- | ------------------------------- | ---------------------------------------------------------------------------------------- |
| 1     | Lint, format, type check, build | `go vet`, `shellcheck`, `zsh -n`, `rubocop`, `tsc --noEmit`, `swift build`, `actionlint` |
| 2     | The nearest test                | `go test ./pkg/x/...`, `bundle exec rspec spec/x_spec.rb`, `vitest run x.test.ts`        |
| 3     | Generated artifacts             | Regenerate (sqlc, OpenAPI, lockfiles, schema dumps) and commit the diff                  |
| 4     | Isolated render or run          | A Storybook story, a SwiftUI preview, one CLI invocation on a fixture                    |
| 5     | The running thing               | Dev server, the app, the real command on the real machine                                |
| 6     | End to end                      | Playwright, a simulator UI flow, a staging deploy                                        |

Use the repo's own commands over these: Makefile, `package.json` scripts, justfile, mise tasks, the repo's AGENTS.md.

## Decision table

| Change                                                    | Enough                                                                            | Wasted                                                |
| --------------------------------------------------------- | --------------------------------------------------------------------------------- | ----------------------------------------------------- |
| Pure logic                                                | 2                                                                                 | 5                                                     |
| Source of generated code (sqlc query, schema, serializer) | 3, plus the test at 2                                                             | 6                                                     |
| Migration                                                 | 2, plus running it up and down locally                                            | 4                                                     |
| UI component                                              | 4: render it, compare before and after                                            | 5, unless the data wiring changed or a reader sees it |
| CSS only                                                  | 4                                                                                 | 2                                                     |
| CLI flag or output                                        | 4: run the binary on a fixture                                                    | 6                                                     |
| Shell script or dotfile                                   | 1, then run it once; the real command for anything touching launchd, brew or mise | 6                                                     |
| CI workflow                                               | 1; push a branch only if triggers or permissions changed                          | 2                                                     |
| Config, routing, middleware, env                          | 5                                                                                 | 6                                                     |
| Docs, skills                                              | 1: links resolve, it renders                                                      | 2 and up                                              |

A diff that mixes kinds needs the highest layer among them, and only for the files of that kind.

## Rules that hold anyway

- Reading the code doesn't verify visual or UX work. Render it.
- A test added in this diff must have failed once. See real-world-testing.
- Behaviour that spans two processes with no test running both sides needs layer 5.
- A change a reader sees is shown at layer 5 on real data, in context, at 1280 and 390 px, light and dark, and compared element by element against the approved reference; the reference wins over the code.
- The full suite is the pre-push or CI job, not the inner loop. Run the nearest test while iterating.

## Report what you ran

Name the layer you stopped at and why the next one wasn't needed.
If a required layer didn't run, say so and give the exact command.
Skipped ≠ passed. A check that printed advice ≠ a check that ran.
