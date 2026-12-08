---
name: real-world-testing
description: Use when fixing a bug, adding a regression test, or writing or reviewing tests in any repo. Especially before mocking a class, client, database or HTTP call; before a test that only checks wiring or that a value exists; before adding a recorded fixture; or when a test passes and you aren't sure it reproduces the real failure.
metadata:
  upstream-repo: mastra-ai/mastra
  upstream-path: .agents/skills/real-world-testing
  upstream-commit: 888b1ce43b45c116598b6c4beb67e57bf5be1b7a
---

# Real-world testing

A test earns its place if it would have caught a bug a user hit, or will catch the next one.
A test that passes while the real thing is broken is worse than none: false confidence, run time, and breakage on harmless refactors.

Before writing one, answer: **what real failure does this protect against?** No answer, no test.

## Don't write these

Delete them when you're working next to them.

- **Asserts nothing real**: `toBeDefined()`, `not.toThrow()`, `assert x is not None`, "it returns something".
- **Mock echo**: mock a dependency, call the code, assert the mock got what you passed. That tests the mock.
- **Implementation mirror**: restates the code; private helpers, call order, intermediate objects. Breaks on every refactor, catches nothing.
- **Mocked-out boundary**: fake DB, stubbed HTTP client, fake framework objects. The bug lives in what you mocked away.
- **Single-path copy**: the same case rewritten per adapter or backend, so a fix in one is never checked in the others.
- **Snapshot of internals** nobody reads when it changes.

Unit tests fit pure logic with real edge cases (a parser, date math, a retry schedule). Test inputs and outputs, not the steps between.

## Principles

1. **Start from the user's situation.** Name the test by what they see. Mechanism and issue link go in the commit.
2. **Real infrastructure.** Real HTTP over a socket (`httptest`, a local server), a real DB (SQLite, the adapter's container), a real temp directory. Mock only the outermost edge you can't run (a paid LLM, a third-party API), and mock it on the wire so everything inside runs.
3. **Reproduce before fixing.** A test through the public API that fails the way the user saw it. Timing bugs need repetition: 20 to 40 runs (`go test -count=40`, `vitest --repeat`).
4. **Prove the test catches the bug.** Run it with the fix reverted and confirm it fails on the assertion you mean, not on setup. A test that never failed proves nothing. For a moved or merged test, break the behaviour on purpose.
5. **Prove the fix hits the cause.** Neighbouring legitimate behaviour still works: ignoring a stale event must not ignore a real one. Temporary logging is fine; remove it before committing.
6. **Cover every path the bug can take.** Sync and async, first run and resume, each adapter or backend, CLI and library entry. One shared table-driven suite beats N copies.
7. **Assert on what crossed the boundary.** What was persisted and read back, what went over the wire, what the next process loaded. Not only the return value.
8. **Keep known bugs visible.** A deterministic failure on one path gets an expected-failure marker (`it.fails`, `pytest.mark.xfail(strict=True)`) and a tracker item; write a cause only if verified, otherwise "not yet investigated". Run it several times first; a flaky case fails the run and gets a tracker item, never a skip or a retry. Never delete a deterministic failure to get green.
9. **No recordings matched by request hash.** They break on any byte change and bake bugs into fixtures. Script responses by request shape.
10. **Consolidate.** When a new test replaces old ones, delete them in the same change and say what covers them now.

## Before finishing

- [ ] Each test protects against a failure you can name.
- [ ] It's a user's situation, through the public API, on real infrastructure.
- [ ] It fails without the fix, on the intended assertion.
- [ ] Every path the bug can take is covered.
- [ ] Neighbouring legitimate behaviour is still checked.
- [ ] Known failures are marked honestly; real bugs found along the way are filed.
- [ ] Replaced low-value tests are deleted; debug logging is gone.
