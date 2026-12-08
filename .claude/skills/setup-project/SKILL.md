---
name: setup-project
description: Use when starting a repo, or when asked whether a repo's guardrails, hooks, gates, feedback loop, observability or failure-path tests are set up right ("add guardrails", "audit this repo"). Nine properties each of Sean's repos must hold and a read-only audit against them; each gap ships as its own run.
---

# Setting up a project

The properties are fixed; the stack decides how. Each check runs as one command (a mise task or a lefthook command) over a maintained, pinned tool. A new script or regex parser needs a reason.

Checks fail closed. Each has one named override that leaves a trace: an env var plus a reason in the commit. A frequent override means a wrong rule.

## Audit

- Read-only. A repo Sean calls a toy gets the report only, no runs, unless asked. A new repo gets the same audit; every row is a gap.
- One row per property: its check, or the gap. Mark each repo-written check "seen red" or "unproven".
- Proving a check is a separate run, in a throwaway worktree. Never for property 5. A third-party tool needs only proof that it runs and blocks.
- Each gap is one run. Property 2 first.

## Properties

1. **Every check can fail.** A new test fails on main first. Pipes keep the first failure. Pass-on-retry, a skip that exits 0, and a missing tool all fail.
2. **One blocking point per tree, out of the branch's reach.** The commit hook filters. The push or merge gate runs everything once per tree, after the rebase, from user-level config. It refuses a branch that edits the gate unless the override names it. CI repeats the gate, blocks nobody, and counts skipped as failed. The gate audits CI config too: actions pinned by hash. Agents don't wait on CI.
3. **Feedback stays small.** The commit hook runs only what staged files reach in the import graph; coverage caches are cold in each new worktree. A test that reads a file imports it. Time is injected. Parallel runs are capped machine-wide.
4. **Dependencies point inward.** The domain does no I/O. Wiring picks one implementation per port. The import checker gates the seams; known violations only shrink.
5. **Nothing touches live state without Sean.** A dry run exists before the first write path, wherever a write can start. Tests can't reach live config, accounts or devices. A deploy needs Sean's go and a committed tree that passed the gate.
6. **A repeated mistake has a check.** The mistakes ledger is YAML with only what git can't hold: the mistake in a line, then on recurrence its `check` or a `no_matcher` reason. The second sighting ships the check in the same change. A placeholder is not a check. Validate with `check-jsonschema` against `mistakes.schema.json`. Decisions are append-only; a change supersedes.
7. **Three kinds of prose:** instructions, decision records, postmortems. Instructions name concepts, not paths. Code, templates and config live in files. Code comments only for tools (lint overrides, shebangs, directives), held by a lint. Prefer forms that report when stale (expected-error over ignore, strict xfail); an unused suppression fails.
8. **Behaviour is observable.** A service starts with OpenTelemetry auto-instrumentation, structured logs and error reporting. Toys and CLIs are exempt.
9. **Failure paths are tested, not just the happy one.** Bad input, a missing, slow or hanging dependency, and corrupt state each have a test. A path that must not block (hooks, status lines, request handlers) runs under a time limit in its test: a panic guard does not catch a hang.

## Not here

`delegating-runs`, `verifying-changes`, `real-world-testing`, `editing-agents-md`.
