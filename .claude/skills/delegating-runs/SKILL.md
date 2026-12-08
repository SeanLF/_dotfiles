---
name: delegating-runs
description: Use before you brief a run that edits files, split work into runs, pick a run's model, run work in parallel, land a run, open or close a GitHub issue, or do a retro. The repo's how-we-make-work skill adds its facts.
---

# Delegating runs

The lead decides; a run executes. A run that must decide means pre-flight failed.

## Pre-flight

Card: `templates/card.md`.

- Frame: the field's standard solutions and how they fail. Cheapest reversible shape: delete, then config, then an existing tool, then new code. Pre-mortem.
- Facts: check each premise; put command and output on the card. All importers and readers, not a sample. Try a tool once here before a card names it.
- Decide before the card: names, paths, mappings, errors, done. Cost, reader-facing changes and library swaps need Sean's yes.
- Guardrails: rules are failing checks. If not possible, name an exemplar file.
- Oracle: the check exists and fails now. No oracle: the lead does it.
- Rewrites: list the old behaviours. Keep each or name it as dropped.

## Runs

- A bigger cleanup goes in the run's report as a proposed tracker item.
- No shims for our own old names.
- One run: one item, branch, worktree, agent, landing. One layer per run. Refactor ≠ behaviour change. A few lines: the lead does it.
- Models: Haiku/luna for mechanical work with a grep or test oracle. Sonnet/terra to port, wire or restructure against a card. Opus/sol for the lead, new seams, runs without an oracle.
- Effort: set per run. Medium by default, high only for judgment-heavy runs. It moves cost more than model choice.

## Lanes

- Three editing runs maximum, disjoint files, one per conflict zone.
- The lead makes the worktrees. Not Agent-tool isolation: it deletes the worktree when a run stops with no change.
- No `git stash`: worktrees share it. Commit before a rebase.

## Landing

- One run at a time through the gate. Land each layer when green.
- The lead reads rule-file diffs: hooks, lint and test config, task runners, `.claude/`, AGENTS.md.
- A finding goes in the report as a proposed tracker item, not a new agent. Open an issue only when Sean asks.
- Stop and remove only what you started, by PID or worktree path.
- GitHub: labels `decision` and `area:*` only. Set blocked-by. Project Status: Todo, In Progress, In Review, Done. `Closes #N` in the run's commit, plus `gh issue close N`: the wt merge commit has no body.
- wt: user hooks are in `~/.config/worktrunk/config.toml` (not in git). `--no-remove` lands a layer early. Approve a changed project hook only on main. Never `-y` after a branch changed `.config/wt.toml`.

## Retro

Only git history, ledgers and `npx -y ccusage@20`: runs per item, re-briefs, gate failures, overrides, cost per landed run. A number with no source is missing.
