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
- Use a full name or a handle. A short name matches other contacts and exports their chats.
- Check `Filtering for N handles`. N counts people. N above expected: rerun with a handle.
- Exit 1 means the trim lost messages or an address is missing. Do not read the transcript.
- An address missing from Contacts stays a separate chat. The check cannot see it.
- Never echo 1Password links, 2FA codes or addresses.
- Keep output in the temp dir. Never in a repo.
- No MCP server. The marketplace `imessage-mcp` is not Anthropic's and can send.

Done when the printed checks say ok and you read `trimmed.md`.
