---
name: delegating-runs
description: Use before you give work to a subagent, write a task card, split work into runs, choose a model for a run, start parallel runs, open or close a GitHub issue, land a branch with wt, or do a retro, in any of Sean's repos. The repo's how-we-make-work skill adds its own facts.
---

# Delegating runs

The lead (main session) decides. A run executes. If a run must decide, pre-flight failed.

## Pre-flight

- **Frame** work larger than a few lines. Whose pain? Is it a toy? What does no change cost? Find the standard solutions and how they fail. Choose the cheapest reversible shape: delete before add, config before code, an existing tool before a new one. Do a pre-mortem.
- **Facts.** Check each premise against code or data. Put the command and its output on the card. Find all importers and readers, not a sample.
- **Decisions.** Decide names, paths, mappings, error behaviour and "done" before the card goes out. Cost, reader-facing changes and library replacement need Sean's yes.
- **Prior art.** Reuse code and tools from this repo and sibling repos. Use a library as its docs say. Try a new tool once before a card names it.
- **Guardrails.** Make each rule a check that fails, not prose. If a check is not possible, give an exemplar file. Turn a repeated mistake into a check.
- **Oracle.** The card's check must exist and fail now. No oracle: the lead does the run.
- **Rewrites.** List each behaviour of the old code. Keep it or name it as dropped.

Use `templates/card.md`.

## What a run builds

- Only what no library covers.
- No compatibility shims for our own old names.
- Leave each edited file cleaner. Put a larger cleanup in a new tracker item.
- Test at the lowest layer that sees the behaviour. The test fails without the change.
- A flaky test gets a tracker item. Do not rerun it or raise its timeout.
- Show UI changes: screenshots at 1280 and 390 px, light and dark.

## Sizing

- One run: one tracker item, one branch, one worktree, one agent, one landing.
- One layer per run. Two kinds of test means two runs.
- Do not mix a refactor and a behaviour change in one run.
- The lead does fixes of a few lines.

## Models

- Haiku: mechanical work with a grep or test-suite oracle.
- Sonnet: port, wire or restructure against a card.
- Opus (lead): pre-flight, cards, new seams, review, landing, runs without an oracle.

## Lanes

- Three editing runs maximum, on disjoint files. One run per conflict zone.
- The lead makes each worktree. Do not use the Agent tool's worktree isolation: it deletes the worktree when a run stops with no change.
- Stop only processes you started, by PID or worktree path. Never by name.
- Remove only what you made.
- Never `git stash`: all worktrees share it. Commit before a rebase.

## Landing

- Land one run at a time through the repo's gate. Land each layer when it is green.
- Read every rule-file diff before landing: hooks, lint and test config, task runners, `.claude/`, AGENTS.md.
- A run's report is a claim until the lead checks it.
- A finding becomes a tracker item, not a new agent.

## GitHub Issues

- One issue per run. Labels: `decision` (needs Sean's yes) and `area:*` only. Set "blocked by" relations.
- Project fields: Status (Todo, In Progress, In Review, Done), Size, Lane. Set Status at start, at review and at landing.
- Write `Closes #N` in the run's commit. Also run `gh issue close N` at landing: the wt merge commit has no body.

## Worktrunk

User hooks are in `~/.config/worktrunk/config.toml` (local, not in git).

- Start: `wt switch --create issue-N`. Land: `wt merge -b issue-N`.
- Land a layer early with `--no-remove`.
- Merge checks are user hooks. A branch can edit project hooks, and wt skips unapproved ones without a prompt.
- Approve a changed project hook only on main. Never use `-y` if a branch changed `.config/wt.toml`.
- Resolve rebase conflicts in the builder's worktree.

## Retro

Use only git history, the ledgers and ccusage. Report runs per item, re-briefs, gate failures, overrides, cost per landed run. Report a number with no source as missing.
