#!/bin/bash

# Claude Code and Antigravity CLI ship as direct installers with no brew/mise
# path; they self-update at runtime, so this only handles first-time bootstrap
# (maintenance owns the upgrade path). agy's install.sh self-verifies via
# sha512; Claude's installer doesn't verify upstream.
setup_ai_clis() {
  if command -v claude &>/dev/null; then
    info "claude: already installed"
  else
    drift "claude not installed"
    $DRY_RUN || curl -fsSL https://claude.ai/install.sh | bash || warn "claude install failed"
  fi

  # MCP servers every Claude Code session gets (user scope, stored in ~/.claude.json, so added here, not symlinked).
  # Each signs in by OAuth on first use (/mcp); no secret lives here.
  if command -v claude &>/dev/null; then
    if claude mcp get linear &>/dev/null; then
      info "claude mcp linear: already added"
    else
      drift "claude mcp linear not added"
      $DRY_RUN || claude mcp add --scope user --transport http linear https://mcp.linear.app/mcp || warn "claude mcp add linear failed"
    fi
  fi

  if command -v agy &>/dev/null; then
    info "agy: already installed"
  else
    drift "agy not installed"
    $DRY_RUN || curl -fsSL https://antigravity.google/cli/install.sh | bash || warn "agy install failed"
  fi
}
