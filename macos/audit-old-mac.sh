#!/bin/bash
# Read-only inventory to run on the OLD Mac before retiring it.
# Lists Git work that may exist only there, and locally installed agent
# skills, plugins and MCP servers. Prints names, never secret values.
# The report names private projects: do not commit it to a public repo.
#   bash audit-old-mac.sh > ~/Desktop/old-mac-audit.txt
export GIT_OPTIONAL_LOCKS=0
cd "$HOME" || exit 1

echo "# Git work that may exist only on this Mac"
echo "# Unpushed counts use the last fetch. Ignored files are not counted."
find "$HOME" \( -path "$HOME/Library" -o -path "$HOME/.Trash" -o -name node_modules \
  -o -name .cache -o -name .venv -o -name renv -o -path "$HOME/.codex/.tmp" \) -prune -o -name .git -print -prune 2>/dev/null |
while IFS= read -r g; do
  r=${g%/.git}
  # A broken .git makes Git fall back to a parent repo, so confirm the root.
  top=$(git -C "$r" rev-parse --show-toplevel 2>/dev/null)
  [ "$top" = "$(cd "$r" && pwd -P)" ] || { echo "UNREADABLE  $r (inspect by hand)"; continue; }
  n=""
  c=$(git -C "$r" status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  [ "$c" = 0 ] || n="$n changed_files=$c"
  # HEAD is included so commits on a detached HEAD are counted.
  head=$(git -C "$r" rev-parse -q --verify HEAD 2>/dev/null)
  # A .git file can also be a submodule or a separate Git directory, so compare
  # directories to spot linked worktrees, whose branches the main checkout covers.
  gitdir=$(git -C "$r" rev-parse --absolute-git-dir)
  common=$(cd "$r" && cd "$(git rev-parse --git-common-dir)" && pwd -P)
  if [ "$(cd "$gitdir" && pwd -P)" = "$common" ]; then
    [ -n "$(git -C "$r" remote)" ] || n="$n NO_REMOTE"
    c=$(git -C "$r" log --format=%h ${head:+"$head"} --branches --not --remotes 2>/dev/null | wc -l | tr -d ' ')
    [ "$c" = 0 ] || n="$n unpushed_commits=$c"
    c=$(git -C "$r" stash list 2>/dev/null | wc -l | tr -d ' ')
    [ "$c" = 0 ] || n="$n stashes=$c"
  else
    c=$(git -C "$r" log --format=%h ${head:+"$head"} --not --branches --remotes 2>/dev/null | wc -l | tr -d ' ')
    [ -z "$head" ] || [ "$c" = 0 ] || n="$n unpushed_detached_commits=$c"
    n="${n:+$n (linked worktree)}"
  fi
  [ -z "$n" ] || echo "CHECK  $r $n"
  for e in "$r"/.env "$r"/.env.local "$r"/.envrc "$r"/.Renviron; do
    [ -f "$e" ] && git -C "$r" check-ignore -q "$e" && echo "LOCAL FILE  $e"
  done
done

echo; echo "# Local skills, agents, commands and instructions"
for d in .claude/skills .claude/agents .claude/commands .agents/skills .codex/skills .codex/prompts .gemini/skills; do
  [ -d "$d" ] || continue
  for p in "$d"/*; do
    [ -e "$p" ] || [ -L "$p" ] || continue
    [ "${p##*/}" = synced ] && continue
    if [ -L "$p" ]; then echo "$p -> $(readlink "$p")"; else echo "$p"; fi
  done
done
for f in .claude/CLAUDE.md .codex/AGENTS.md .gemini/GEMINI.md; do [ -f "$f" ] && echo "$f"; done

echo; echo "# Codex plugins and MCP servers"
[ -f .codex/config.toml ] && grep -oE '^\[(mcp_servers|plugins|marketplaces)\.("[^"]+"|[^].]+)\]' .codex/config.toml

echo; echo "# Claude and Gemini plugins, hooks and MCP servers"
/usr/bin/python3 - <<'PY'
import json, os
from urllib.parse import urlsplit

def load(p):
    try:
        with open(p) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        print("COULD NOT READ", p)
        return {}

def servers(where, m):
    for name, s in (m or {}).items():
        s = s if isinstance(s, dict) else {}
        url = s.get("url") or s.get("httpUrl")
        target = urlsplit(url).hostname if url else os.path.basename(str(s.get("command", "?")))
        names = sorted(list(s.get("env") or {}) + list(s.get("headers") or {}))
        print(f"MCP  {name}  [{where}]  {target}" + (f"  needs: {', '.join(names)}" if names else ""))

c = load(".claude.json")
servers("Claude Code, all projects", c.get("mcpServers"))
for path, p in (c.get("projects") or {}).items():
    servers(path, p.get("mcpServers"))
    servers(path + "/.mcp.json", load(os.path.join(path, ".mcp.json")).get("mcpServers"))
servers("Claude Desktop", load("Library/Application Support/Claude/claude_desktop_config.json").get("mcpServers"))
servers("Gemini", load(".gemini/settings.json").get("mcpServers"))
s = load(".claude/settings.json")
for k, v in (s.get("enabledPlugins") or {}).items():
    print("PLUGIN ", k, "" if v else "(disabled)")
for k in load(".claude/plugins/known_marketplaces.json"):
    print("MARKETPLACE ", k)
for k in s.get("hooks") or {}:
    print("HOOK ", k)
PY
