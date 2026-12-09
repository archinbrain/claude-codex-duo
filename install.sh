#!/usr/bin/env bash
# Install the Claude + Codex duo skills into ~/.claude/skills (macOS / Linux / Git Bash).
# Usage:  bash install.sh [--add-to-claude-md] [--force]
#   --force   overwrite a same-name skill folder that this kit did not install
# Safe to re-run: kit files are updated; your own ledger.jsonl (Codex usage history) is never touched.
set -euo pipefail
kit="$(cd "$(dirname "$0")" && pwd)"
claude_dir="$HOME/.claude"
dest="$claude_dir/skills"
marker=".codex-duo"
add_md=0; force=0
for arg in "$@"; do
  case "$arg" in
    --add-to-claude-md) add_md=1 ;;
    --force) force=1 ;;
    *) echo "unknown option: $arg"; exit 2 ;;
  esac
done
mkdir -p "$dest"

clash=""
for skill in "$kit"/skills/*/; do
  name="$(basename "$skill")"
  if [ -d "$dest/$name" ] && [ ! -f "$dest/$name/$marker" ]; then clash="$clash $name"; fi
done
if [ -n "$clash" ] && [ "$force" -eq 0 ]; then
  echo "These skill folders already exist and were not installed by this kit:$clash"
  echo "Nothing was changed. Rename or back them up, or re-run with --force to overwrite."
  exit 1
fi

for skill in "$kit"/skills/*/; do
  name="$(basename "$skill")"
  (cd "$skill" && find . -type f ! -name ledger.jsonl ! -path '*/__pycache__/*' -print0) |
    while IFS= read -r -d '' f; do
      mkdir -p "$dest/$name/$(dirname "$f")"
      cp -f "$skill/$f" "$dest/$name/$f"
    done
  echo "installed by claude-codex-duo" > "$dest/$name/$marker"
  echo "installed skill: $name -> $dest/$name"
done

if [ "$add_md" -eq 1 ]; then
  md="$claude_dir/CLAUDE.md"
  if [ -f "$md" ] && grep -q "claude-codex-duo:start" "$md"; then
    echo "CLAUDE.md already has the duo snippet; left it unchanged."
  else
    { [ -s "$md" ] && printf '\n'; cat "$kit/CLAUDE-snippet.md"; } >> "$md"
    echo "appended the duo snippet to $md"
  fi
else
  echo "Next: paste CLAUDE-snippet.md into $claude_dir/CLAUDE.md (or re-run with --add-to-claude-md)."
fi
echo "Done. Restart Claude Code so it picks up the new skills."
echo "Note: ask-codex/scripts/codex.ps1 needs PowerShell 7 (pwsh) on macOS/Linux."
