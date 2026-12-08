HISTSIZE=100000
SAVEHIST=100000
HISTFILE=~/.zsh_history
setopt EXTENDED_HISTORY
setopt HIST_IGNORE_ALL_DUPS
setopt HIST_FIND_NO_DUPS
setopt SHARE_HISTORY

autoload -Uz compinit
_dump=(~/.zcompdump(N.mh+24))
if (($#_dump)); then
  compinit && touch ~/.zcompdump
else
  compinit -C
fi

_hp="${HOMEBREW_PREFIX:-/opt/homebrew}"
[[ -f "$_hp/share/zsh-autosuggestions/zsh-autosuggestions.zsh" ]] && source "$_hp/share/zsh-autosuggestions/zsh-autosuggestions.zsh"

[[ -f "$_hp/opt/fzf/shell/key-bindings.zsh" ]] && source "$_hp/opt/fzf/shell/key-bindings.zsh"

export LANG=en_CA.UTF-8
export EDITOR='nano'
export PLAYWRIGHT_MCP_CONFIG="$HOME/.playwright/cli.config.json"
export DEV_DIR="$HOME/Developer"
[[ -n "$REX_BLOCK" && "$PWD" == "$HOME" ]] && cd "$DEV_DIR"
export LESS="--mouse $LESS"
export BUN_OPTIONS="${BUN_OPTIONS:+$BUN_OPTIONS }--preload=$HOME/.claude/hooks/no-agent-summary.js"
export PATH="$_hp/opt/curl/bin:$_hp/opt/file-formula/bin:$_hp/opt/grep/libexec/gnubin:$_hp/opt/findutils/libexec/gnubin:$_hp/opt/gnu-sed/libexec/gnubin:$_hp/opt/make/libexec/gnubin:$HOME/.local/bin:$PATH"

[[ -f ~/.aliases.zsh ]] && source ~/.aliases.zsh

command -v mise &>/dev/null && eval "$(mise activate zsh)"
PROMPT='%3~ %(?.%F{green}→.%F{red}✗)%f '
command -v zoxide &>/dev/null && eval "$(zoxide init zsh)"

"${${(%):-%x}:A:h}/lib/maintenance/overdue.sh"

[[ -f ~/.zshrc.local ]] && source ~/.zshrc.local

[[ -f "$_hp/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh" ]] && source "$_hp/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh"
unset _hp _dump
