#!/bin/sh
# install-agents — link the agents listed in global-agents.txt into ~/.claude/agents/.
#
# Every registered agent costs context in every session, so only listed ones are linked; links of
# ours that are no longer listed are removed. Other files there are never touched. Safe to re-run.
set -eu
ROOT="${SKILLS_ROOT:-$HOME/skills}"
SRC="$ROOT/agents"
DST="$HOME/.claude/agents"
LIST="$ROOT/global-agents.txt"
[ -s "$LIST" ] || { echo "no agent list at $LIST" >&2; exit 1; }
mkdir -p "$DST"
n=0
while read -r a || [ -n "$a" ]; do
  case "$a" in ''|'#'*) continue ;; esac
  f="$SRC/$a.md"
  t="$DST/$a.md"
  [ -f "$f" ] || { echo "listed agent has no file: $f" >&2; exit 1; }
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
done < "$LIST"
for l in "$DST"/*.md; do
  [ -L "$l" ] || continue
  case "$(readlink "$l")" in "$SRC"/*) ;; *) continue ;; esac
  grep -qxF "$(basename "$l" .md)" "$LIST" && [ -e "$l" ] && continue
  rm "$l"
  echo "removed link: $(basename "$l" .md)"
done
echo "registered $n agent(s) from $SRC into $DST"
