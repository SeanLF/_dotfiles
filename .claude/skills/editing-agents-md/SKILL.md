---
name: editing-agents-md
description: Use before adding, editing or trimming a rule in any AGENTS.md, CLAUDE.md, GEMINI.md, nested agent file or user-level instruction file; when a convention keeps getting broken and someone proposes "document it"; or when an instruction file has grown. Carries the enforcement ladder, the six configuration smells, the invariant form, and what the research does and doesn't show.
metadata:
  upstream-repo: PostHog/posthog
  upstream-path: .agents/skills/editing-agents-md
  upstream-commit: 47d11378f8d08789903f1c0748e04131ec1ef178
---

# Editing agent instruction files

Every session in the repo pays for an always-loaded line, whether or not the task touches it.
The question isn't "is this true?". It's "is this worth loading every session?"

## What the evidence says

Abstracts checked 2026-11-15. Model generations matter: re-check when a study's models are two generations old.

- **Stale beats code.** When the file and the existing code disagree, agents follow the file about 90% of the time, even when they notice the conflict ([2610.30571](https://arxiv.org/abs/2610.30571), Claude Code and Codex CLI). Agents act on stale guidance and never repair the file ([2611.09802](https://arxiv.org/abs/2611.09802), Sonnet 5.5). A wrong line costs more than a missing one.
- **Rules outlive their failures.** Replaying past failures on Sonnet 5.5, three of four didn't recur with or without the rule; only the mechanically checked one did ([2610.32578](https://arxiv.org/abs/2610.32578), one repo, exploratory). Re-test old rules and retire them.
- **Adherence is bimodal.** Most instructions are either always followed or never ([2611.13709](https://arxiv.org/abs/2611.13709)). A never-followed rule needs rewording or a rung lower on the ladder, not repetition.
- **Wording.** Conditional phrasing ("if X, consider Y") is followed less than prescriptive or explanatory ([2611.04367](https://arxiv.org/abs/2611.04367)).
- **Cost.** Context files add over 20% inference cost without reliably raising task success; repo overviews don't help ([2602.11988](https://arxiv.org/abs/2602.11988)). Another study found runtime down 29% ([2601.20404](https://arxiv.org/abs/2601.20404)). Small sharp file, not no file.
- **Structure.** File size and contradictions had no detectable effect on adherence; position and file architecture showed nothing either, but only as a failure to reject ([2605.10039](https://arxiv.org/abs/2605.10039)). Sonnet and Opus 4.6, one trivial annotation, May 2026; no 5.x replication found. Same study: adherence decays as the session gets longer, so enforcement or a fresh session beats louder prose.

So: keep the file current before keeping it short. Don't reorder for attention. Push rules down the ladder, and delete the ones nothing would miss.

## 1. The ladder

Stop at the first rung that fits.

| Rung | Mechanism                                                  | Use when                                                          |
| ---- | ---------------------------------------------------------- | ----------------------------------------------------------------- |
| 1    | Linter, formatter, type check, test in CI                  | A matcher can see the violation                                   |
| 2    | Git hook (pre-commit, pre-push) or a blocking harness hook | It needs the file list, the working tree, or the moment of action |
| 3    | Skill                                                      | It applies to one kind of task                                    |
| 4    | Rule in the always-loaded file                             | Nothing above can carry it                                        |

Rung 4 is the last resort.
Rung 3 is the one people skip: a rule that only matters while releasing, migrating or writing tests belongs in that skill, where it loads on demand and can be ten times longer.
For a lint rule, put the fix in the rule's message; that's what the author reads when it fires.

## 2. Six smells

Prevalence across 100 popular repos ([2606.15828](https://arxiv.org/abs/2606.15828)). It measures how common, not how harmful.

- **Lint leakage [62%]**: restates what a linter blocks. Cut to the reason plus the rule id.
- **Context bloat [42%]**: content most sessions don't need. Setup, product docs, overviews. Root budget is under 200 lines; less is better.
- **Skill leakage [35%]**: task-specific steps in the always-loaded file.
- **Conflicting instructions [28%]**: grep for the opposite statement before adding yours, in nested and user-level files too.
- **Init fossilization [24%]**: generated text nobody re-read. Editing near a stale rule? Verify it and fix it in the same diff.
- **Blind references [16%]**: a link with no "read this when …". Every link carries its trigger, or an agent has no reason to spend a tool call on it.

## 3. Invariant, not instruction

- Say what must be true: "Every migration is reversible." Not "Remember to write down migrations."
- Specific and imperative. "Use `uv pip`, never `pip`" works. "We prefer uv" doesn't.
- Name the trigger, so a reader scanning a diff knows when the rule applies.
- No history. The why goes in the commit; keep one clause of reason only where the rule looks arbitrary without it.

## 4. Tag what enforces it

Worth it once a file holds more than about 20 rules.

- `[lint: <id>]`: CI enforces it. A reviewer skips it.
- `[review]`: nothing catches it. A reader is the only control.

A long-lived `[review]` is a rung 1 candidate.
A stale `[lint]` tag is worse than none, because a reviewer trusts it and skips the check. Only tag where a test resolves the tags or you'll keep them current.

## 5. Where it lives

- **User-level** (`~/.claude/CLAUDE.md`, global `AGENTS.md`): every session in every repo. Strictest budget. Only preferences that hold everywhere.
- **Repo root**: every task in the repo. Repo-wide rules, or ones that are expensive to get wrong and nothing catches.
- **Nested `AGENTS.md`**: loads only in that subtree. Move directory-specific rules down, not up.
- Never state one rule in two places; that's how conflicts start. Point `CLAUDE.md` and `GEMINI.md` at `AGENTS.md` (symlink or `@AGENTS.md`) instead of keeping copies.

## 6. Before committing

- Rungs 1 to 3 don't fit.
- The rule reads as an invariant with a trigger visible in a diff.
- No other loaded file says something different.
- Every path, command and convention you touched still matches the code.
- Every link resolves and says when to read it:

```sh
grep -oE '\]\([^)#]+\.md' AGENTS.md | sed 's/^](//' | sort -u \
  | while read -r f; do [ -e "$f" ] || echo "MISSING: $f"; done
```

- The file got shorter, or you can name what the added bytes buy every session.

## Auditing an existing file

- A rule grep can check belongs in a linter. Don't spend model calls auditing it.
- Judge only commits made after the rule landed: `git log --reverse -S '<rule text>' -- AGENTS.md | head -1`. Violations from before the rule are why it was written, not evidence that it fails.
- A compliance audit can't tell a rule that works from one nothing tests anymore. To retire a rule, replay a past failure with and without it.
