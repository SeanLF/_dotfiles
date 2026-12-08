---
name: delegating-runs
description: Use before handing work to a subagent, writing a task card, splitting work into runs, choosing Haiku, Sonnet or Opus for a run, starting parallel runs, starting or closing a GitHub issue, landing a run's branch with wt, or when asked for a retro on how runs went, in any of Sean's repos. The lead's pre-flight, sizing, models, lanes, run hygiene, landing, issue states, worktrunk, retro. The repo's own skill adds its tracker, commands, layers and conflict zones.
---

# Delegating runs

The lead (main session) decides; a run executes. A run that meets a decision means pre-flight missed it.

## Pre-flight

- **Frame**, for anything bigger than a few lines. Whose pain does it solve; is it a toy; what does doing nothing cost? Name the problem the way the field names it, and what the field knows about it: the standard solutions, their costs, how they fail. Then ask whether it's worth solving at all, and pick the cheapest, most reversible shape that does: delete before add, config before code, an existing tool before a new one. Pre-mortem: six months on we removed it; why?
- **Facts.** Check each thing the run rests on against code or data; the card carries the command and what it showed. Every importer of a moved name, every reader of a removed thing: all of them, not a sample.
- **Decisions.** Names, places, mappings, error behaviour and what done means are decided before the card goes out. Sean's calls (cost, reader-facing, replacing a library) wait for his yes.
- **Prior art.** Reuse this repo's and the sibling repos' code and tools before building. A maintained library is used as its docs say. The lead tries a new tool once on the repo before a card names it.
- **Guardrails.** A rule the run must keep is a check that fails, not prose on the card. A convention the run would otherwise judge becomes a check, or the card names an exemplar. A run's repeated mistake becomes a check in the same change.
- **Idiom.** The card names one exemplar file already written the way the new code should be; the lead checks it is current. A run doesn't survey the repo for style.
- **Oracle.** The card's check exists and fails today. No oracle, no delegation: the lead does that run.
- **Rewrites** list every behaviour they replace and keep or name each one.

The card follows `templates/card.md`.

## What a run builds

- Only the part no library covers; the card names it.
- Zero-day design: no compatibility aliases or shims for our own old names.
- Boy scout rule: every file a run edits is left cleaner than it was found. A bigger cleanup becomes its own tracker item, and the run's report says so.
- Tests where the behaviour lives, at the lowest layer that sees it; one that fails without the change. A flaky test gets a tracker item, never a rerun or a longer timeout.
- A UI change is shown, not described: screenshots at 1280 and 390, light and dark, after the lower checks pass.

## Sizing

- One run = one tracker item, one branch, one worktree, one agent, one landing.
- One layer per run (the repo's skill lists its layers). A run that needs more than one kind of test is two runs.
- Refactor and behaviour change are never in one run.
- A few lines are done by the lead inline, not briefed out.
- What it blocks and what blocks it; the order of landing follows.

## Models

- Haiku: mechanical runs whose check is a grep or a passing suite: deletions, generated code, renames, moving a function whose callers the card lists.
- Sonnet: porting, wiring and restructuring against a card.
- Opus (the lead): pre-flight, cards, new components and seams, review, landing, and any run without an oracle.

## Lanes and hygiene

- At most three runs that edit, at once, on disjoint files; one at a time in each conflict zone. Lead-only files are edited by the lead.
- Each run works in a worktree the lead made and named on the card; not the Agent tool's own worktree isolation, which is removed when a run stops with no change and leaves a resumed run nowhere to work.
- A run stops and waits only on what it started, by PID or its worktree path; never by process name.
- A run removes what it leaves behind, and nothing it didn't make: containers, compose projects, simulators, build output outside its worktree.
- No `git stash`; the stash is shared by every worktree. Commit before a rebase; resolve conflicts in the builder's worktree, never by reverting landed work.

## Landing

- The lead lands through the repo's gate, one run at a time; a layer lands as soon as it's green.
- A branch that changes rule files (hooks, lint and test config, task runners, `.claude/`, AGENTS.md) is read by the lead before it lands.
- What a run reports is a claim until the lead re-checks it.
- The closed item says what changed and what stops working.
- A finding becomes a tracker item, not a new agent.

## GitHub Issues, where the repo uses them

- One issue per run. Labels only for `decision` (waits for Sean's yes) and `area:*`. Set "blocked by" relations.
- With a GitHub Project: Status (Todo, In Progress, In Review, Done), Size (runs), Lane (A, B, C). The lead moves Status: In Progress when a run starts, In Review when its branch is ready, Done when it lands. `gh project item-edit <n> --owner SeanLF --url <issue url> --field Status --value "In Progress"`.
- Close from the run's own commit (`Closes #N`), and with `gh issue close N` at the landing: `Closes #N` fires only when it reaches main on GitHub, and wt's merge commit has no body.

## Worktrunk, where the repo lands with `wt`

The user hooks live in `~/.config/worktrunk/config.toml` (local, untracked), one `[projects."github.com/SeanLF/<repo>"]` block per repo.

- Start: `wt switch --create issue-N`; the worktree is `.claude/worktrees/issue-N`.
- Land: `wt merge -b issue-N`. It rebases onto main, runs the pre-merge hooks, merges `--no-squash --no-ff`, runs pre-remove (kills what the worktree left running) and post-merge (installs in the main checkout), then removes the worktree and branch.
- Land a layer early with `--no-remove` and carry on in the same worktree on the new main; the last chunk merges without it.
- Merge checks are user hooks, never project hooks: an unapproved project hook is skipped silently where wt can't prompt, and a branch can edit its own project hooks. Gate tasks pin `MISE_OVERRIDE_CONFIG_FILENAMES=mise.toml`, so a branch's `mise.local.toml` can't replace a task.
- If wt asks to approve a changed project hook, accept only main's own. Never `-y` on a branch that changed `.config/wt.toml`.
- A rebase conflict stops in the builder's worktree: resolve it there, rerun.

## Retro, when asked

From git history, the ledgers and ccusage only: runs per item, re-briefs, gate failures, overrides used, cost per landed run, ledger rows at count 2 or more. A number with no source is reported as missing, not estimated.
