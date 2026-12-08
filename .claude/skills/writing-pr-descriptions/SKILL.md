---
name: writing-pr-descriptions
description: Use before `gh pr create`, `gh pr edit --body`, or when asked to write or fix a PR description. Not for commit messages.
metadata:
  upstream-repo: PostHog/posthog
  upstream-path: .agents/skills/writing-pr-descriptions
  upstream-commit: 67e0ac20c00ed44a2c96bfa770a7535f722bcc2b
---

# Writing PR descriptions

- Problem, line 1: who is affected and what is wrong for them, from a source (issue, request, measurement). No source: say so; invent nothing. Never a file, symbol or missing feature.
- Changes, line 1: the change itself, as what a person now sees or does; mechanism under it. Name the risky part; say the rest is mechanical.
- Form: attach the screenshots verification already took for visible UI, never start a server for the PR; a table for compared values; a `diff` block for config; logs in `<details>`. Bullets otherwise, one fact each.
- Cut: diff narration, process narration, obvious rationale, CI results. Keep the rejected alternative and what to watch after shipping. Aim for 150 words of prose; tables and screenshots do not count. Keep the harness footer line.
- Claims: link evidence for what you ran or saw. State what you did not run. Editing: `gh pr view --json body` first; keep every image, link and ticked box.
