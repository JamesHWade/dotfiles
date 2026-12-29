#!/bin/bash
# Install QMD and keep a local index of ~/notes, so agents can search it by meaning.
set -euo pipefail
umask 077
source_dir="$(cd "$(dirname "$0")" && pwd)"
root="$HOME/.local/share/qmd"
vault="$HOME/notes"
config="$HOME/.config/qmd/index.yml"
bin="$HOME/.local/bin/qmd"
target="$root/node_modules/.bin/qmd"
label=com.jameswade.qmd-notes
plist="$HOME/Library/LaunchAgents/$label.plist"

[[ -d "$vault" ]] || { echo "No vault at $vault. Open it in Obsidian first." >&2; exit 1; }
node="$(command -v node)" || { echo "Install Node 24 from Brewfile.core first." >&2; exit 1; }

# Check for conflicts before changing anything.
if [[ -e "$bin" || -L "$bin" ]] && [[ "$(readlink "$bin" || true)" != "$target" ]]; then
  echo "Existing qmd command differs. Inspect $bin before installing." >&2
  exit 1
fi
if [[ -e "$config" ]] && ! grep -qE '^  notes:' "$config"; then
  echo "$config exists without a notes collection. Add one by hand, then rerun." >&2
  exit 1
fi

mkdir -p "$root" "$HOME/.local/bin" "$HOME/.cache/qmd" "$HOME/Library/LaunchAgents" "$(dirname "$config")"
chmod 700 "$root" "$HOME/.cache/qmd"

# Reinstall only when the pinned versions change.
if [[ ! -x "$target" ]] || ! cmp -s "$source_dir/package-lock.json" "$root/package-lock.json"; then
  cp "$source_dir/package.json" "$source_dir/package-lock.json" "$root/"
  npm ci --prefix "$root" --ignore-scripts --no-audit --no-fund
fi
[[ -L "$bin" ]] || ln -s "$target" "$bin"

if [[ ! -e "$config" ]]; then
  cat > "$config" <<YAML
collections:
  notes:
    path: $vault
    pattern: "**/*.md"
    ignore:
      - "templates/**"
      - "images/**"
      - "AGENTS.md"
      - "CLAUDE.md"
YAML
fi

# Name the index, because QMD otherwise uses a .qmd folder in the current project.
"$bin" --index index pull
"$bin" --index index update
"$bin" --index index embed

/usr/bin/python3 - "$plist" "$label" "$root" "$(dirname "$node")" <<'PY'
import os
import plistlib
import sys
from pathlib import Path

plist, label, root, node_dir = sys.argv[1:]
plist = Path(plist)
config = {
    "Label": label,
    # Keep only the last run's output.
    "ProgramArguments": [
        "/bin/bash",
        "-c",
        f'exec > "{root}/refresh.log" 2>&1; date; '
        f'"{root}/node_modules/.bin/qmd" update && "{root}/node_modules/.bin/qmd" embed',
    ],
    "EnvironmentVariables": {"PATH": f"{node_dir}:/usr/bin:/bin"},
    "StartInterval": 3600,
    "ProcessType": "Background",
    "LowPriorityIO": True,
    "Umask": 0o077,
}
data = plistlib.dumps(config)
if plist.exists() and plist.read_bytes() != data:
    raise SystemExit("LaunchAgent exists with different settings; inspect before replacing.")
if not plist.exists():
    plist.write_bytes(data)
    os.chmod(plist, 0o600)
PY
domain="gui/$(id -u)"
if ! launchctl print "$domain/$label" >/dev/null 2>&1; then
  launchctl bootstrap "$domain" "$plist"
fi
"$bin" --index index status
