#!/bin/sh
# install-agents — register ~/skills/agents/*.md with Claude Code.
#
# Pins (model: / effort: frontmatter) only bind when the agent file is
# registered in ~/.claude/agents/ (or a project's .claude/agents/). An
# unregistered file pasted as a prompt inherits the session model instead.
# Idempotent: safe to re-run after adding, renaming or removing an agent.
# Undo: rm ~/.claude/agents/<name>.md (or the whole dir if it only holds these).
set -eu
SRC="${SKILLS_ROOT:-$HOME/skills}/agents"
DST="$HOME/.claude/agents"
mkdir -p "$DST"
n=0
for f in "$SRC"/*.md; do
  [ -e "$f" ] || { echo "no agents found in $SRC" >&2; exit 1; }
  t="$DST/$(basename "$f")"
  if [ -e "$t" ] && [ ! -L "$t" ]; then
    echo "WARN: $t exists and is not a symlink — skipped (move it aside and re-run)" >&2
    continue
  fi
  if [ -e "$t" ]; then
    case "$(readlink "$t")" in
      "$SRC"/*) ;;
      *) echo "WARN: $t already links elsewhere — skipped (remove it and re-run)" >&2; continue ;;
    esac
  fi
  ln -sf "$f" "$t"
  n=$((n + 1))
done
# prune links that point back into $SRC but whose target is gone (renames)
for l in "$DST"/*.md; do
  [ -e "$l" ] && continue
  case "$(readlink "$l" 2>/dev/null)" in "$SRC"/*) rm "$l"; echo "pruned dead link: $(basename "$l")";; esac
done
echo "registered $n agent(s) from $SRC into $DST"
