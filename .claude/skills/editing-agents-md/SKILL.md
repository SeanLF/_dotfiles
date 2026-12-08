---
name: editing-agents-md
description: Use before adding, editing or trimming a rule in any AGENTS.md, CLAUDE.md, GEMINI.md, nested agent file or user-level instruction file. Also when a convention keeps breaking and someone proposes "document it", or when a file has grown.
metadata:
  upstream-repo: PostHog/posthog
  upstream-path: .agents/skills/editing-agents-md
  upstream-commit: 47d11378f8d08789903f1c0748e04131ec1ef178
---

# Editing agent instruction files

Every session pays for each always-loaded line. Good: every line is current and worth that cost. Failure prevented: a stale or ignored rule that outweighs the code.

## Ladder

Stop at the first rung that fits.

| Rung | Mechanism                              | Use when                                                  |
| ---- | -------------------------------------- | --------------------------------------------------------- |
| 1    | Linter, formatter, type check, CI test | A matcher can see the violation                           |
| 2    | Git hook or blocking harness hook      | It needs the file list, the tree, or the moment of action |
| 3    | Skill                                  | It applies to one kind of task                            |
| 4    | Always-loaded rule                     | Nothing above fits                                        |

- A lint rule carries the fix in its message.
- A rule never followed: reword it or move it down a rung. Do not repeat it.

## Form

- State the invariant and the trigger: "Every migration is reversible."
- Imperative, specific: "Use `uv pip`, never `pip`." Not "if X, consider Y"; that is followed less.
- No history; the why goes in the commit. One reason clause only if the rule looks arbitrary.
- Every link says when to read it.
- Repeat a rule in no second file. Point `CLAUDE.md` and `GEMINI.md` at `AGENTS.md` by symlink or `@AGENTS.md`.
- Tag `[lint: <id>]` or `[review]` only above about 20 rules, and only if a test checks the tags.

## Smells

- Lint leakage: cut to the reason plus the rule id.
- Context bloat: no setup, product docs or overviews. Root file under 200 lines.
- Conflict: before adding, grep for the opposite in nested and user-level files.
- Stale rule near your edit: verify it and fix it in the same diff.

## Placement

User-level files get the strictest budget: only preferences true in every repo. Directory-specific rules go in a nested file, not the root.

## Audit

- Judge only commits after the rule landed: `git log --reverse -S '<rule text>' -- AGENTS.md | head -1`.
- Retire a rule by replaying a past failure with and without it. A compliance audit cannot show a rule is still needed.

Done when no rung 1 to 3 fits, no loaded file contradicts the rule, every touched path, command and link still resolves, and the file is shorter or you can name what the added bytes buy.
