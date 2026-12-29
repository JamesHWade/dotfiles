# Meaning search for my notes

[QMD](https://github.com/tobi/qmd) lets agents find a note when they don’t know its exact words. The [`my-notes`](../skills/my-notes/SKILL.md) skill uses it from Codex, Claude Code and Antigravity.

Open the vault at `~/notes` first, then run:

```sh
bash ~/dotfiles/macos/agents/qmd/setup.sh
```

Setup installs the pinned version in `~/.local/share/qmd`, downloads three models (about 2.1 GB) and indexes the vault. A login job then updates the index every hour.

```sh
qmd query 'how much should people trust an agent' -c notes -n 8 --files   # best results
qmd vsearch 'how much should people trust an agent' -c notes -n 8 --files # faster
qmd status                                                              # index health
```

Codex’s sandbox blocks both `qmd` and the Obsidian CLI. Approve running them outside it when Codex needs your notes.

## What stays off GitHub

The index in `~/.cache/qmd` contains the full text of the notes. Searches run on the Mac. Only the installer and the pinned versions belong in this public repository. Collection settings are in `~/.config/qmd/index.yml`. Setup leaves an existing file alone.

## Why there’s no MCP server

QMD can also run as an MCP server, which would offer the vault to every agent session. The skill searches notes only when asked, and any agent that loads it can use it.

## Update, pause or remove

To update, change the version in `package.json`, run `npm install --package-lock-only --ignore-scripts` in this folder, review the diff, then rerun setup. If a new version changes the embedding model, also run `qmd embed -f`.

`~/.local/share/qmd/refresh.log` holds the output of the last hourly run. To pause updates until the next login:

```sh
launchctl bootout "gui/$(id -u)/com.jameswade.qmd-notes"
```

To remove QMD, run that command, then delete `~/Library/LaunchAgents/com.jameswade.qmd-notes.plist`, `~/.local/bin/qmd`, `~/.local/share/qmd`, `~/.config/qmd` and `~/.cache/qmd`. The notes aren’t affected.
