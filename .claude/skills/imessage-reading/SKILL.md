---
name: imessage-reading
description: Use when reading or analysing an iMessage conversation from Sean's Mac (a thread with one contact, a date range, "what did X and I talk about"). Exports with imessage-exporter 5.x and trims the transcript for LLM reading.
---

Read one thread as a trimmed transcript.

```sh
mise run imessage "Full Name" --since 2026-01-01 --until 2026-06-01
```

Read only the printed `trimmed.md`, never a kept raw export.

- Run outside the sandbox. The terminal needs Full Disk Access.
- Use a full name or a handle. Several chats matched: pass `--chat <name>` from the listed names.
- Limit --since/--until to what the task needs.
- `Filtering for N handles` above expected: rerun with a handle.
- Exit 1: exporter failed, no single chat matched, or the trim lost text.
- Never echo 1Password links, 2FA codes or addresses.
- Delete the out dir when the task is done.
- No MCP server. The marketplace `imessage-mcp` can send.

Done when the printed checks say ok and you read `trimmed.md`.
