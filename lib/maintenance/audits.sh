#!/bin/bash
# Checks maintenance runs after upgrading. They only report, never change
# anything, so a warning here is something to act on by hand.
#   audits.sh audit_name...
set -e

# shellcheck source=/dev/null
source "$(dirname "$(readlink -f "$0")")/common.sh"

# `mise prune` only removes orphaned versions tracked via configs; a tool
# installed with no config source lingers silently. `mise ls` renders the
# source config as the 3rd column, so a row with fewer than 3 columns is an
# undeclared install, cross-checked below against every config mise has seen
# (its state dir), not just the ones active in this cwd.
audit_mise_drift() {
  step "mise drift"
  local tracked drift=() name ver
  tracked=$(cat "$HOME/.local/state/mise/tracked-configs"/* 2>/dev/null) || true
  while read -r name ver _; do
    [[ -n "$name" ]] || continue
    grep -qF "$name" <<<"$tracked" || drift+=("$name $ver")
  done < <(mise ls 2>/dev/null | awk 'NF>0 && NF<3')
  if ((${#drift[@]})); then
    warn_list "untracked mise installs (declare in config or uninstall)" "${drift[@]}"
  else
    ok "all mise installs declared"
  fi
}

# A runtime pinned by an old project survives `mise prune` but stops getting security fixes.
audit_eol() {
  step "End-of-life runtimes"
  local tool product releases ver cycle eol found=false
  for tool in node python ruby go; do
    case $tool in node) product=nodejs ;; *) product=$tool ;; esac
    releases=$(curl -sf "https://endoflife.date/api/v1/products/$product/") || {
      warn "eol: could not fetch $product release data"
      continue
    }
    while read -r ver; do
      [[ -n "$ver" ]] || continue
      if [[ $tool == node ]]; then cycle=${ver%%.*}; else cycle=$(cut -d. -f1-2 <<<"$ver"); fi
      eol=$(jq -r --arg c "$cycle" '.result.releases[] | select(.name == $c and .isEol) | .eolFrom' <<<"$releases")
      [[ -n "$eol" ]] || continue
      found=true
      warn "$tool $ver is end-of-life since $eol: mise uninstall $tool@$ver, and bump the project that pins it"
    done < <(mise ls --installed --json "$tool" 2>/dev/null | jq -r '.[].version')
  done
  $found || ok "no end-of-life runtimes installed"
}

# Binaries no package manager owns are never upgraded; move them under mise or delete them.
audit_strays() {
  step "Unmanaged binaries"
  local f strays=()
  for f in "$HOME"/go/bin/* "$HOME"/.cargo/bin/* "$HOME"/.local/bin/*; do
    [[ -e "$f" || -L "$f" ]] || continue
    case $f in
      # agy updates itself; setup.sh compiles kbbl.
      "$HOME"/.cargo/bin/rustup | "$HOME"/.local/bin/agy* | "$HOME"/.local/bin/kbbl) continue ;;
    esac
    if [[ -L "$f" ]]; then
      [[ -e "$f" ]] || strays+=("${f/#"$HOME"/\~} (dangling link)")
    else
      strays+=("${f/#"$HOME"/\~}")
    fi
  done
  if ((${#strays[@]})); then
    warn_list "unmanaged binaries (add to mise config or delete)" "${strays[@]}"
  else
    ok "every binary has an owner"
  fi
}

# Caches (Storybook, BuildKit, uv, npm) grow without a cap and ate 100 GB by
# November. Look on the 1st and 15th: where the space is, and warn past 80%.
# DISK_AUDIT_DAY overrides the date, for trying it on another day.
audit_disk() {
  step "Disk usage"
  case "${DISK_AUDIT_DAY:-$(date +%d)}" in
    01 | 15) ;;
    *)
      info "reported on the 1st and 15th"
      return 0
      ;;
  esac
  local used
  used=$(df -k /System/Volumes/Data | awk 'NR==2 {gsub("%", "", $5); print $5}')
  dust -d 2 -n 15 -x -b -P "$HOME" 2>/dev/null || true
  # Only when OrbStack is already running: asking would start it.
  if [[ -S "$HOME/.orbstack/run/docker.sock" ]]; then docker system df 2>/dev/null || true; fi
  if ((used >= 80)); then
    warn "disk is ${used}% full: see the usage above (caches under ~/.cache, ~/Library/Caches, node_modules/.cache; docker system df)"
  else
    ok "disk ${used}% full"
  fi
}

run_listed "$@"
