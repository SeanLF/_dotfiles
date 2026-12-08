#!/bin/bash
# SessionStart hook: Rex's context for Claude, with the "rename the session"
# instruction kept for the top-level Claude on a fresh start only.
#
# Without this, every claude started inside Rex inherits REX_SESSION and is
# told to rename it: nested `claude -p` runs (workflows, via:* agents,
# scripts) and resumed/compacted sessions relabel the session after their
# subtask. Fails open: any error still prints Rex's context, or nothing.

input=$(cat 2>/dev/null)
naming=true

# Only a fresh start names the session; resume/clear/compact keep the label.
source=$(printf '%s' "$input" | /usr/bin/plutil -extract source raw -o - - 2>/dev/null)
case "$source" in "" | startup) ;; *) naming=false ;; esac

# A subagent's hook input carries agent_id.
printf '%s' "$input" | /usr/bin/plutil -extract agent_id raw -o - - >/dev/null 2>&1 && naming=false

# Nested claude: another `claude` above the one running this hook.
seen=0
p=$PPID
while [ -n "$p" ] && [ "$p" -gt 1 ] 2>/dev/null; do
  comm=$(ps -o comm= -p "$p" 2>/dev/null)
  [ "${comm##*/}" = claude ] && seen=$((seen + 1))
  [ "$seen" -ge 2 ] && {
    naming=false; break
  }
  p=$(ps -o ppid= -p "$p" 2>/dev/null | tr -d ' ')
done

rex __internal session-start --agent claude --feature-session-naming="$naming" 2>/dev/null || true
