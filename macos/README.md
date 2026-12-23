# Fresh Apple Silicon Mac setup

The root-level configuration directories and `homebrew/Brewfile` are historical. This directory is a staged, explicit setup for a new Mac. The manifests are declarative selections, not snapshots of every old dependency. Nothing in this directory imports secrets, starts database services, removes software, modifies another machine, or copies personal files.

## 1. Bootstrap

Install Apple's command line tools (`xcode-select --install`), then install Homebrew using the official instructions at https://brew.sh/. Add the installer-provided `brew shellenv` line to your login profile if needed. Do not overwrite an existing profile.

```sh
git clone https://github.com/JamesHWade/dotfiles.git ~/dotfiles
cd ~/dotfiles
brew bundle install --file=macos/Brewfile.core --no-upgrade
brew bundle check --file=macos/Brewfile.core
```

If reviewing the refreshed profile on a branch, check out that branch before running the bundle. The package manager may ask for macOS administrator approval. Review each request.

## 2. R, Python and JavaScript

Use rig rather than duplicate Homebrew and framework R installations. Choose the actual R version required by your projects; the examples below match the development and compatibility targets of this profile.

```sh
rig add 4.6.1
rig default 4.6.1
uv python install 3.12
```

Install R 4.4 separately via rig only if an older project requires it. Use project-native lockfiles (renv, uv, npm) to restore environments. Avoid restoring global virtual environments or copying a library wholesale. Node 24 is installed as a versioned formula; the example shell config adds its bin directory to PATH. Use the lockfile and runtime specified by each project.

Review `zshrc.example`. On a genuinely fresh account, it can be copied to ~/.zshrc; if one already exists, compare and merge the desired lines instead. Do not source the old config automatically: it assumes additional plugins and tools that may no longer be installed. Keep secrets and machine-specific settings in ~/.zshrc.local or an appropriate credential store, never the public repo.

## 3. Optional profiles

```sh
brew bundle install --file=macos/Brewfile.science --no-upgrade
brew bundle install --file=macos/Brewfile.maker --no-upgrade
brew bundle install --file=macos/Brewfile.desktop --no-upgrade
```

Choose only what you need. PostgreSQL and Redis are not started automatically by this profile; bring up services only when a project needs them. Recreate Docker environments from Compose and separately restore irreplaceable data from local backups.

## 4. Verify before retiring the old Mac

- Run `git --version`, `gh --version`, `R --version`, `uv --version`, `node --version`, `quarto --version`, `codex --version` and `claude --version`.
- Authenticate through each provider's normal sign-in; confirm a representative repo opens, builds and tests. Preserve uncommitted files and local-only branches and worktrees.
- Open a representative maker project and a family media project, verify backup restoration, and reconnect devices/apps as required.
- Do not erase the old machine before preserving local data and checking the replacement workflows.

References: [Homebrew Bundle](https://docs.brew.sh/Brew-Bundle-and-Brewfile), [rig](https://github.com/r-lib/rig), [uv](https://docs.astral.sh/uv/getting-started/installation/), [Docker backups](https://docs.docker.com/desktop/settings-and-maintenance/backup-and-restore/).
