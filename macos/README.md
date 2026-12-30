# Fresh Apple Silicon Mac setup

The root-level configuration directories and `homebrew/Brewfile` are historical. This directory is a staged, explicit setup for a new Mac. The manifests are declarative selections, not snapshots of every old dependency. Nothing in this directory imports secrets, starts database services, removes software, modifies another machine, or copies personal files.

## 1. Bootstrap

Follow [the root README's quick start](../README.md#quick-start-fresh-mac) for Apple's Command Line Tools, the current official Homebrew installer, and persistent Zsh PATH configuration. Open a new terminal, verify `uname -m` is arm64 and `brew --prefix` is /opt/homebrew, then install the baseline. Do not overwrite an existing profile.

```sh
git clone https://github.com/JamesHWade/dotfiles.git ~/dotfiles
cd ~/dotfiles
brew bundle install --file=macos/Brewfile.core
brew bundle check --file=macos/Brewfile.core
```

Confirm `uname -m` reports arm64 and `brew --prefix` reports /opt/homebrew before installing. The package manager may ask for macOS administrator approval. Review each request. If an app was installed manually, skip that cask with `HOMEBREW_BUNDLE_CASK_SKIP=chatgpt brew bundle install --file=macos/Brewfile.core` (replace chatgpt with the appropriate token). Do not force an overwrite.

## 2. R, Python and JavaScript

Use rig rather than duplicate Homebrew and framework R installations. Choose the actual R version required by your projects; the examples below match the development and compatibility targets of this profile.

```sh
rig add 4.6.2
rig default 4.6.2
uv python install 3.15 3.14 3.12
uv python list --only-installed
```

Version policy (verified December 23, 2026):

- R 4.6.2 is the current stable release. For CRAN package work, add `rig add oldrel` and optionally `rig add devel` for isolated checks; add R 4.4 only for an older project that needs it. Keep the release as default. Use the [CRAN macOS toolchain](https://mac.r-project.org/bin/macosx/tools/) (GNU Fortran 14.2 for R 4.6, if compiling packages with Fortran); do not assume Homebrew's latest gcc is compatible.
- Python 3.15.3 is the current stable release. Use Python 3.15 (normal GIL build) for new projects that pass the dependency and test gate; 3.14 for projects not yet ready (TensorFlow 2.22.1, for example, publishes 3.14 arm64 wheels but no 3.15 wheel). The current torch, MLX, SciPy, and RDKit releases publish 3.15 arm64 wheels; a wheel is not a verified install or runtime test. Use Python 3.12, or install 3.13 on demand, for existing projects according to their lockfiles. Start a new project explicitly with `uv init --python 3.15`; avoid globally repinning existing projects or modifying macOS's Python.
- Node 24 remains an LTS release, and Node 26 is also LTS. Keep Node 24 for the initial setup and choose Node 26 per project after compatibility checks. The example shell config adds Node 24's bin directory to PATH.
- For R/Python integration, avoid globally forcing RETICULATE_PYTHON; choose environment per project using [reticulate's documented selection](https://rstudio.github.io/reticulate/articles/versions.html). Use project-native lockfiles (`renv::restore()`, `uv sync --locked`, `npm ci` where appropriate), preserve any existing engine/version pins, and avoid restoring global virtual environments or copying a package library wholesale. Use `rig run` for a different R version instead of changing the global default each time. Install Python CLI tools in isolated environments with `uv tool install` rather than global pip.

Review `zshrc.example`. On a genuinely fresh account, it can be copied to ~/.zshrc; if one already exists, compare and merge the desired lines instead. Do not source the old config automatically: it assumes additional plugins and tools that may no longer be installed. macOS ships with Zsh; there is no need to install it separately. The core profile installs Powerlevel10k; the template loads the theme and a reviewed ~/.p10k.zsh if it exists. Run `p10k configure` to create a new prompt. Keep secrets and machine-specific settings in ~/.zshrc.local or an appropriate credential store, never the public repo.

### Keyboard remapping

Hammerspoon is in the core profile only for the ControlEscape mapping (tap Control for Escape; hold it for normal Control use). Do not import the historical app launcher bindings or the old Espanso configuration.

On a genuinely fresh Mac, review and install the [ControlEscape Spoon](https://github.com/jasonrudolph/ControlEscape.spoon) at the known version:

```sh
mkdir -p ~/.hammerspoon/Spoons
git clone https://github.com/jasonrudolph/ControlEscape.spoon.git ~/.hammerspoon/Spoons/ControlEscape.spoon
git -C ~/.hammerspoon/Spoons/ControlEscape.spoon checkout --detach cc5749931afe61c299ac8371230ec77a870b775a
```

If no ~/.hammerspoon/init.lua exists, copy `macos/hammerspoon/init.lua` there; otherwise compare and merge only the remap. Launch Hammerspoon, grant the required macOS Accessibility permission deliberately, then reload its config. Verify Control tapped alone sends Escape and Control held during another key press retains its usual behavior. For separate Caps Lock remapping, review Keyboard → Keyboard Shortcuts → Modifier Keys for each keyboard and set the desired mapping manually; don't automatically restore old device IDs.

## 3. Coding agents and Chrome

The core profile installs Chrome, T3 Code, Codex CLI, Claude Code and Google Antigravity CLI (agy). The Antigravity CLI is installed through [Homebrew's cask](https://formulae.brew.sh/cask/antigravity-cli); update it via Homebrew, not a second installer. Sign into Chrome and select which sync categories to restore, rather than importing its cache. Launch T3 Code, enable the already-installed providers under Settings → Providers, sign in on this Mac, and verify that the intended provider CLIs are detected. The desktop app bundles the `t3` command, so don't install a second copy. Do not start a background service or enable remote access until deliberately configured. See https://t3.codes/docs/install.

### Agent instructions and skills

`macos/agents/AGENTS.md` holds the personal defaults shared by Claude Code, Codex and Antigravity. Codex and [Antigravity](https://antigravity.google/docs/customization-discovery/) read skills in `~/.agents/skills`. Claude Code uses the links below. Keep this checkout on a branch that contains the shared files.

```sh
gh extension install github/gh-stack
mkdir -p ~/.agents/skills ~/.claude/skills ~/.codex ~/.gemini
gh skill install github/gh-stack gh-stack --dir ~/.agents/skills
ln -s ~/dotfiles/macos/agents/skills/{land,ask-me,package-audit,clear-writing,walkthrough,my-notes,t3-collab} ~/.agents/skills/
ln -s ~/.agents/skills/{gh-stack,land,ask-me,package-audit,clear-writing,walkthrough,my-notes,t3-collab} ~/.claude/skills/
ln -s ~/dotfiles/macos/agents/AGENTS.md ~/.codex/AGENTS.md
ln -s ~/dotfiles/macos/agents/AGENTS.md ~/.gemini/AGENTS.md
printf '@~/dotfiles/macos/agents/AGENTS.md\n' > ~/.claude/CLAUDE.md
```

If an instructions file already exists, compare and merge it instead of replacing it.

Codex shows its model only skill names by default, so it can miss a skill whose name doesn't describe the task. Turn descriptions back on in `~/.codex/config.toml`, then restart Codex:

```toml
[features]
omit_skill_descriptions = false
```

### Personal skills and upstream updates

The personal skills link to this checkout. `$package-audit` checks the upstream revision by default and reports findings without changing the repo or installing tools. `$clear-writing` uses a quick pass for routine prose and Humanizer for substantial pieces. `$walkthrough` can explain a flow in chat or get agreement on a significant change before building it. None of these skills creates a schedule.

Use [`my-notes`](agents/skills/my-notes/SKILL.md) from any project. Install Obsidian from the desktop profile, open the `notes` vault at `~/notes` and [enable the Obsidian CLI](https://obsidian.md/help/cli). Check `obsidian vault=notes daily:path` against the journal layout before the first capture. “Park this in my notes” saves a short handoff. “Pick up this project from my notes” retrieves the context without changing the vault. To let agents search the vault by meaning as well, run the [QMD setup](agents/qmd/README.md).

After changing a skill's name or description, check that Codex and Claude Code still pick the right one:

```sh
macos/agents/skill-triggers/check.py          # both, three runs each
macos/agents/skill-triggers/check.py codex    # one of them
```

It uses your Codex and Claude accounts, so CI only runs its unit tests. It checks the installed skills. When you add a skill, add at least three requests for it to `cases.json`.

Resolve referenced skills by name from the current agent's installed skills, respecting project overrides. Do not vendor their instructions in personal skills or fetch and execute moving upstream content during a task. The upstream sources supported by these skills are [Humanizer](https://github.com/blader/humanizer), [Posit skills](https://github.com/posit-dev/skills) and [Matt Pocock skills](https://github.com/mattpocock/skills). Missing optional skills do not block the workflow.

For fresh installs, use the named skills from the relevant upstream source (inspect the available skill list first). For existing installations, use the [skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) and its lock metadata rather than overwriting folders; review changes before deliberately updating selected global skills. Example, with a trusted current CLI version:

```sh
npx skills check --global --json humanizer r-package-development r-testthat codebase-design improve-codebase-architecture
# After reviewing upstream changes, update only selected skills:
npx skills update --global humanizer
```

Use the CLI's documented flags for the version installed. Check actual installed files and symlink targets afterward, preserve local customizations, and do not add the private global lockfile to this public repo. If the upstream skill is renamed or removed, review the replacement rather than silently installing it. This repo's own linked skills update when the checkout is updated; keep the checkout on a branch containing them.

`macos/agents/hooks/review-outside-posts.py` makes Claude Code ask before `gh`, `az` or `git push` posts to a repository I don't own, on any host. `OWNERS` at the top lists where it doesn't ask. In Azure DevOps, completing a pull request or setting auto-complete always asks. To turn it on, merge `macos/agents/claude-settings.json` into `~/.claude/settings.json`. It reads from this checkout too, and does nothing if the file is missing.

Keep a work organization or other private settings in `~/.config/agents/review-hook.json`, not in this public repo. `owners` adds places where it doesn't ask, and `ask` adds regular expressions for commands that should always ask:

```json
{
  "owners": ["dev.azure.com/my-org"],
  "ask": ["Rscript\\b.*\\bpr_finish\\("]
}
```

If that file is invalid, the hook asks about every command until it's fixed.

The same settings file turns on the Claude Code status line, `macos/agents/statusline/statusline.py`. The first line shows the repository, branch, stack position and pull request. The second shows the model, context and usage limits.

Its `skillOverrides` show Claude some skills by name only, and turn others off.

### Optional shared agent board

The [local message board](agents/msgboard/README.md) is an optional capability for independent agent sessions across projects and providers. Install it once with `bash ~/dotfiles/macos/agents/msgboard/setup.sh`. It is loopback-only, keeps local history, and does not require agents to communicate. Use [t3-collab](agents/msgboard/README.md#start-or-resume-from-t3-code) in the T3 composer to work across projects.

## 4. Optional profiles

Worktrunk is included in core. Other AI tooling is deferred; see [AI workstation notes](AI-workstation.md) if a specific use case comes up.

```sh
brew bundle install --file=macos/Brewfile.science
brew bundle install --file=macos/Brewfile.maker
brew bundle install --file=macos/Brewfile.desktop
```

Choose only what you need. PostgreSQL and Redis are not started automatically by this profile; bring up services only when a project needs them. Recreate Docker environments from Compose and separately restore irreplaceable data from local backups.

### Google Drive and photos

The desktop profile installs Google Drive, which asks for an administrator password. Open it, sign in to each account, and allow the file access it asks for. Keep the default "Stream files" setting, and mark folders "Available offline" only when needed. Keep Git repositories out of Drive, because syncing can corrupt them.

Apple Photos is the main photo library. In Photos → Settings → iCloud, turn on iCloud Photos and choose "Download Originals to this Mac", so Time Machine backs up full copies. iCloud alone isn't a backup, because deletions sync everywhere. Import camera and drone photos into Photos too.

For a second copy in Google Photos, use its app on the iPhone. Drive for desktop stopped backing up photos in August 2026, and [folder backup on the Google Photos website](https://support.google.com/photos/answer/6193313?co=GENIE.Platform%3DDesktop) doesn't support an Apple Photos library.

## 5. Verify before retiring the old Mac

- Check architecture with `uname -m` and `brew --prefix`, verify `rig list`, `R --version`, `Rscript --vanilla -e 'print(R.version$arch)'`, `uv python list --only-installed`, `node --version`, `quarto check`, `git --version`, `gh --version`, `codex --version`, `claude --version` and `agy --version`. Confirm the actual selected R and Python in Positron.
- Initialize Git LFS with `git lfs install` if using repositories that need it. Review changes before pushing and run a local secret scan with Gitleaks; never publish tokens or raw environment files.
- On a representative existing Python project, restore from its lockfile and run its tests. On a representative R package, restore its dependencies and run its tests/check; render a real Quarto document. For local AI, test a small native MLX or PyTorch workload with public or synthetic inputs before downloading large models.
- Authenticate through each provider's normal sign-in; confirm a representative repo opens, builds and tests. Preserve uncommitted files and local-only branches and worktrees.
- Open a representative maker project and a family media project. Create an encrypted local backup (Time Machine or equivalent), then actually restore a sample file. Preserve untracked or ignored source/assets, local Git worktrees/branches/stashes, and database/volume data separately. Reconnect devices/apps as required. Sign in through trusted app flows or Keychain; don't copy credentials to the repo.
- Do not erase the old machine before preserving local data and checking the replacement workflows.

References: [Homebrew Bundle](https://docs.brew.sh/Brew-Bundle-and-Brewfile), [rig](https://github.com/r-lib/rig), [uv](https://docs.astral.sh/uv/getting-started/installation/), [Docker backups](https://docs.docker.com/desktop/settings-and-maintenance/backup-and-restore/), [Python releases](https://www.python.org/downloads/source/), [R releases](https://cran.r-project.org/sources.html), [Node release schedule](https://nodejs.org/en/about/previous-releases), [renv](https://rstudio.github.io/renv/articles/renv.html), [TensorFlow release files](https://pypi.org/project/tensorflow/2.22.1/#files).
