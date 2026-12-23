# dotfiles

Personal system configuration. The original configurations are retained for reference. For a fresh Apple Silicon Mac, start here. The [macOS setup guide](macos/README.md) covers language runtimes, shell and keyboard configuration, optional profiles, and verification.

## Quick start: fresh Mac

### 1. Install Apple's command line tools

From Terminal, check whether the developer tools are installed:

```sh
xcode-select -p
```

If that reports an error and you do not already have a selected full Xcode installation, run:

```sh
xcode-select --install
```

Accept the system dialog and wait for the installation to finish. Verify with `xcode-select -p`. You do not need the full Xcode app for this baseline. [Apple's instructions](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools/).

### 2. Install Homebrew

If Homebrew is not already installed, run the current official Intel/Apple Silicon-compatible installer from [brew.sh](https://brew.sh/):

```sh
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Review its plan and complete the interactive prompts.

### 3. Configure Homebrew for Zsh

Follow the installer's printed **Next steps**. On Apple Silicon, make sure the following line appears once in your existing `~/.zprofile` (or create the file). It makes Homebrew available in future login shells:

```sh
eval "$(/opt/homebrew/bin/brew shellenv zsh)"
```

Run the same line in your current terminal or open a new one. Check the native architecture and installation:

```sh
uname -m
brew --prefix
brew --version
```

Expect `arm64` and `/opt/homebrew`. Do not proceed from an Intel/Rosetta shell.

### 4. Clone and install the baseline

On the **new Mac**, if `~/dotfiles` does not already exist:

```sh
git clone https://github.com/JamesHWade/dotfiles.git ~/dotfiles
cd ~/dotfiles
brew bundle install --file=macos/Brewfile.core --no-upgrade
brew bundle check --file=macos/Brewfile.core
```

If already cloned, use `git pull --ff-only` from a clean checkout. Do not overwrite a dirty checkout. If an application was manually installed, skip its cask as explained in the [setup guide](macos/README.md#1-bootstrap) instead of forcing an overwrite.

### 5. Configure the runtimes and keyboard

```sh
rig add 4.6.2
rig default 4.6.2
uv python install 3.15 3.14 3.12
```

Then follow [the setup guide](macos/README.md#2-r-python-and-javascript) for the reviewed Zsh template, Hammerspoon ControlEscape keyboard remap, optional profiles and tests. Keep provider sign-ins fresh and credentials outside this public repository. Worktrunk is included; additional AI tooling is deferred.

Do not erase the old Mac until local files, worktrees, and irreplaceable data have been backed up and verified.
