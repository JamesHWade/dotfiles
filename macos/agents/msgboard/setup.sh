#!/bin/bash
# Install an optional, localhost-only board in the user's login session.
set -euo pipefail
umask 077
root="$HOME/.local/share/agent-msgboard"
source_dir="$(cd "$(dirname "$0")" && pwd)"
label=com.jameswade.agent-msgboard
plist="$HOME/Library/LaunchAgents/$label.plist"
mkdir -p "$root" "$HOME/.local/bin" "$HOME/Library/LaunchAgents"
chmod 700 "$root"
if [[ ! -x "$root/env/bin/msgboard" ]]; then
  uv venv --python 3.12 "$root/env"
  uv pip install --python "$root/env/bin/python" \
    'msgboard @ git+https://github.com/huggingface/msgboard@5180cfec173cfc3224d4461b9f18e0fe63bf0295'
fi
if [[ ! -f "$root/data/operator.token" ]]; then
  "$root/env/bin/msgboard" init --data-dir "$root/data"
fi
# Do not replace an unrelated executable or symlink.
bin="$HOME/.local/bin/agent-board"
if [[ -e "$bin" || -L "$bin" ]]; then
  if [[ "$(readlink "$bin" || true)" != "$source_dir/agent-board" ]]; then
    echo "Existing agent-board command differs. Inspect it before installing." >&2
    exit 1
  fi
else
  ln -s "$source_dir/agent-board" "$bin"
fi
"$root/env/bin/python" - "$root" "$plist" "$label" <<'PY'
import os
import plistlib
import sys
from pathlib import Path
root, plist = map(Path, sys.argv[1:3])
label = sys.argv[3]
config = {
    "Label": label,
    "ProgramArguments": [
        str(root / "env/bin/msgboard"), "serve", "--data-dir", str(root / "data"),
        "--host", "127.0.0.1", "--port", "8767"
    ],
    "WorkingDirectory": str(root),
    "RunAtLoad": True,
    "KeepAlive": True,
    "ThrottleInterval": 10,
    "StandardOutPath": str(root / "server.log"),
    "StandardErrorPath": str(root / "server.log"),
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
"$bin" status
echo "Open http://127.0.0.1:8767; token is in $root/data/operator.token."
