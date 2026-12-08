---
name: setup-project
description: Use when starting a repo, or when asked whether a repo's guardrails, hooks, gates, feedback loop or observability are set up right ("add guardrails", "why is the hook slow", "audit this repo"). Eight properties each of Sean's repos must hold and a read-only audit against them; each gap ships as its own run.
---

# Setting up a project

The properties are fixed; how a repo meets them follows its stack. Every check is a mise task calling a maintained tool at a pinned version; a new shell script or text-parsing regex needs a reason no tool covers it.

Guardrails are solid but flexible: each check fails closed, and each has one named override that leaves a trace (an env var plus a reason in the commit). A retro counts overrides; one used often means the rule is wrong.

A new repo and an old one get the same audit; in a new repo every row is a gap.

## Audit

Read-only. For each property, name the check that holds it or the gap. Report one row per property: check, gap, and for each check the repo wrote, "seen red" or "unproven". Proving one is a separate run, on Sean's go, in a throwaway worktree; never for property 5. A third-party tool needs no planted failure, only proof that it runs and that its failure stops the tier.

Each gap is its own run, in property order; 2 goes first because the rest hang off it.

## Properties

1. **Every check can fail.** A new test fails on main before it merges. Pipes keep the first failure. A retry that passes fails the run; a skip that exits 0 is a failure; a missing tool fails closed.
2. **One blocking point per tree, out of the branch's reach.** The commit hook is a filter. The push or merge gate runs everything once per tree, after the rebase, from user-level config, and refuses a branch that edits the gate's own files unless the override names it. CI repeats it, blocks nobody, and counts skipped as failed. Agents don't wait on CI.
3. **Feedback stays small.** The commit hook runs only what the staged files reach by import, from the import graph: coverage caches start cold in every fresh worktree. A test that reads a file by path imports it. Time is injected; nothing waits on the wall clock. Parallel runs are capped machine-wide.
4. **Dependencies point inward.** The domain imports no I/O; wiring picks one implementation per port. The stack's import checker gates the seams; its known violations only shrink. Layer names follow the repo.
5. **Nothing touches live state without Sean.** The dry run exists before the first write path, in every place a write can start. Tests can't reach live config, accounts or devices. A deploy needs Sean's go and a committed tree that passed the gate.
6. **A repeated mistake has a check.** The mistakes ledger is YAML holding only what git can't: the mistake in a line and, once it recurs, its `check` or a `no_matcher` reason. A row with neither has been seen once; seeing it again ships the check in the same change. Dates, counts and history are git's. A placeholder doesn't count as a check. A mise task runs `check-jsonschema` against this skill's schema. Decisions are append-only records; a change is a new entry that supersedes.
7. **Prose is one of three kinds.** Instructions, decision records, postmortems. Instructions stay high level: they name the concept (the gate, the ledger, the import checker), not a path. Code, templates and config live in files. Code carries only comments a tool reads (lint overrides, shebangs, directives), held by a lint. Those expire: pick the form the tool reports once it stops applying (an expected-error directive over an ignore, strict expected-failure markers), and an unused suppression fails the lint.
8. **Behaviour is observable.** A service starts with the stack's OpenTelemetry auto-instrumentation, structured logs and error reporting, so a cause is read, not guessed. Toys and CLIs are exempt.

## Not here

Running work: `delegating-runs`. Verification depth: `verifying-changes`. Test quality: `real-world-testing`. Instruction-file rules: `editing-agents-md`.
