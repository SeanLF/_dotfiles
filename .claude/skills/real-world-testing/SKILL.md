---
name: real-world-testing
description: Use when fixing a bug, adding a regression test, or writing or reviewing tests in any repo. Especially before mocking a class, client, database or HTTP call; before a test that only checks wiring or that a value exists; before adding a recorded fixture; or when a test passes and you aren't sure it reproduces the real failure.
metadata:
  upstream-repo: mastra-ai/mastra
  upstream-path: .agents/skills/real-world-testing
  upstream-commit: 888b1ce43b45c116598b6c4beb67e57bf5be1b7a
---

# Real-world testing

Good: each test would have caught a bug a user hit. Failure prevented: a test that passes while the real thing is broken.

## Rules

- Before writing a test, name the real failure it protects against. No name, no test.
- Name the test by what the user sees. Mechanism goes in the commit.
- Extend the nearest existing test before writing a new one.
- Use real infrastructure: HTTP over a socket, SQLite or the adapter's container, a temp directory.
- Mock only the outermost edge you cannot run (paid LLM, third-party API). Mock it on the wire.
- Unit tests only for pure logic (parser, date math, retry schedule).
- Delete tests that assert nothing real when you work beside them.
- Reproduce through the public API. For timing bugs, run 20 to 40 times (`go test -count=40`, `vitest --repeat`).
- Run the test with the fix reverted. It must fail on the intended assertion, not on setup. For a moved test, break the behaviour on purpose.
- Assert on what crossed the boundary: persisted and read back, sent over the wire. Not only the return.
- Cover every path: sync and async, first run and resume, each backend, CLI and library. Use one table-driven suite.
- Check neighbouring behaviour: ignoring a stale event must not ignore a real one.
- Deterministic failure on one path: mark it expected-failure (`it.fails`, `pytest.mark.xfail(strict=True)`) and file a tracker item. Write a cause only if verified. Never delete it to get green.
- Flaky test: fix the root cause. Never add sleeps, retries or skips. Prove the fix with repeated runs sized to the failure rate (about 3 divided by the rate). This validates a fix; it is not rerunning to get green.
- No recordings matched by request hash. Script responses by request shape.
- A test that replaces old ones deletes them in the same change. Say what covers them.

Done when each test names its failure and fails without the fix, every path and neighbouring behaviour is covered, known failures are marked and found bugs are filed, and replaced tests and debug logging are gone.
