---
name: delegating-runs
description: Use before handing work to a subagent, writing a task card, starting parallel runs, landing a run's branch, or when asked for a retro on how runs went, in any of Sean's repos. The lead's pre-flight, lanes, run hygiene, landing, retro. The repo's own skill holds its tracker, commands and conflict zones.
---

# Delegating runs

The lead (main session) decides; a run executes. A run that meets a decision means pre-flight missed it.

## Pre-flight

- **Frame**, for anything bigger than a few lines. Name the problem the way the field names it, and what the field knows about it: the standard solutions, their costs, how they fail. Then ask whether it's worth solving at all, and pick the cheapest, most reversible shape that does: delete before add, config before code, an existing tool before a new one.
- **Facts.** Check each thing the run rests on against code or data; the card carries the command and what it showed. Every importer of a moved name, every reader of a removed thing: all of them, not a sample.
- **Decisions.** Names, places, mappings, error behaviour and what done means are decided before the card goes out. Sean's calls (cost, reader-facing, replacing a library) wait for his yes.
- **Prior art.** Reuse this repo's and the sibling repos' code and tools before building.
- **Oracle.** The card's check exists and fails today. No oracle, no delegation: the lead does that run.
- **Rewrites** list every behaviour they replace and keep or name each one.

The card follows this skill's card template.

## Lanes and hygiene

- At most three runs that edit, at once, on disjoint files; one at a time in each conflict zone.
- Each run works in a worktree the lead made.
- A run stops and waits only on what it started, by PID or its worktree path; never by process name.
- A run removes what it leaves behind, and nothing it didn't make: containers, compose projects, simulators, build output outside its worktree.
- No `git stash`; the stash is shared by every worktree. Commit before a rebase; resolve conflicts in the builder's worktree, never by reverting landed work.

## Landing

- The lead lands through the repo's gate, one run at a time; a layer lands as soon as it's green.
- What a run reports is a claim until the lead re-checks it.
- A finding becomes a tracker item, not a new agent.

## Retro, when asked

From git history, the ledgers and ccusage only: runs per item, re-briefs, gate failures, overrides used, cost per landed run, ledger rows at count 2 or more. A number with no source is reported as missing, not estimated.
