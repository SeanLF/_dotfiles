# Dotfiles

My macOS dev environment. macOS only: Homebrew, launchd and `defaults`.

- **`setup.sh`** is idempotent and backs up any file it would replace to `~/.dotfiles-backup/`. `--dry-run` reports drift without changing anything; `./setup.sh help` lists the modules.
- **`maintenance`** upgrades everything once a day while the Mac is idle, then audits what is installed. `--check` previews and `--graph` shows the steps. `rex-job` runs it in its own Rex session, and a new shell says when a run is overdue.

```bash
git clone https://github.com/SeanLF/_dotfiles.git ~/Developer/_dotfiles
cd ~/Developer/_dotfiles && ./setup.sh
```

Working on the repo: `mise run check` is the pre-push gate; `mise tasks` lists the rest.
