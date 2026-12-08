---
name: imessage-reading
description: Use when reading or analysing an iMessage conversation from Sean's Mac (a thread with one contact, a date range, "what did X and I talk about"). Exports with imessage-exporter 5.x and trims the transcript for LLM reading.
---

Read one contact's thread as a trimmed transcript.

```sh
~/.claude/skills/imessage-reading/trim_imsg.py "Full Name" --since 2026-01-01 --until 2026-06-01
```

Read the printed `trimmed.md` path. Never read the raw export.

- Run outside the sandbox. The terminal needs Full Disk Access.
- Use a full name or a handle. A short name matches other contacts.
- `Filtering for N handles`: N above expected means rerun with a handle.
- Exit 1: the trim lost messages or the match was not one 1:1 chat. Do not read it.
- Never echo 1Password links, 2FA codes or addresses.
- Keep output in the temp dir.
- No MCP server. The marketplace `imessage-mcp` can send.

Done when the printed checks say ok and you read `trimmed.md`.
