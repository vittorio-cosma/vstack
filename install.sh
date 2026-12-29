#!/usr/bin/env bash
# install.sh — wire this machine to this Vstack checkout.
#
# Creates symlinks and one hook entry; never overwrites a real file or directory.
#   ~/skills                    -> <repo>/skills            (the stable address every skill uses)
#   ~/.claude/skills/<name>     -> ~/skills/<name>          (each name in skills/global-skills.txt)
#   ~/.claude/skills/ccpm       -> <repo>/orchestrator/ccpm (the orchestrator skill)
#   ~/.claude/agents/<name>.md  -> ~/skills/agents/<name>.md (via skills/bin/install-agents.sh)
#
#   ~/.local/bin/vstack         -> <repo>/bin/vstack        (the merge and review command)
#   ~/.claude/settings.json     gets the guard hook (hooks/guard.mjs); the old file is kept next to it
#
# Optional private overlay: if ~/vstack-private exists (or $VSTACK_PRIVATE), the skills and agents
# named in its overlay-skills.txt / overlay-agents.txt are linked straight from that checkout, and its
# vstack.json (repos where only the user merges) becomes ~/.claude/vstack.json.
#
# Idempotent: safe to re-run after pulling, or after adding a skill to global-skills.txt.
# Usage: bash ~/vstack/install.sh
#
# Runs only from the ~/vstack checkout: run from a worktree or a second clone it would point
# every session on the machine at a disposable tree. VSTACK_INSTALL_ANYWHERE=1 overrides (tests).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
warned=0
PRIVATE="${VSTACK_PRIVATE:-$HOME/vstack-private}"

if [ "${VSTACK_INSTALL_ANYWHERE:-0}" != "1" ]; then
  want="$(cd "$HOME/vstack" 2>/dev/null && pwd -P || true)"
  if [ "$REPO" != "$want" ]; then
    echo "ERROR: install.sh must run from ~/vstack (this copy is at $REPO)." >&2
    exit 1
  fi
fi

# link <target> <linkpath> — create or repoint a symlink; refuse to touch a non-symlink.
link() {
  local target="$1" path="$2"
  if [ -L "$path" ]; then
    local cur; cur="$(readlink "$path")"
    [ "$cur" = "$target" ] && return 0
    case "$cur" in
      "$REPO"/*|"$HOME"/skills/*|"$HOME"/vstack/*|"$PRIVATE"/*) ;; # ours — repoint
      *)
        if [ -e "$path" ]; then
          echo "WARN: $path already links to $cur — left alone (remove it and re-run)" >&2
          warned=1
          return 0
        fi ;;
    esac
    rm "$path"
  elif [ -e "$path" ]; then
    echo "WARN: $path exists and is not a symlink — left alone (move it aside and re-run)" >&2
    warned=1
    return 0
  fi
  ln -s "$target" "$path"
  echo "linked $path -> $target"
}

link "$REPO/skills" "$HOME/skills"
if [ "$(cd "$HOME/skills" 2>/dev/null && pwd -P || true)" != "$REPO/skills" ]; then
  echo "ERROR: ~/skills does not point at $REPO/skills — nothing else was linked." >&2
  echo "       Move the existing ~/skills aside, then re-run." >&2
  exit 1
fi

mkdir -p "$HOME/.claude/skills"
n=0
while IFS= read -r name; do
  case "$name" in ''|'#'*) continue ;; esac
  if [ ! -d "$REPO/skills/$name" ]; then
    echo "WARN: skills/global-skills.txt lists '$name' but skills/$name does not exist — skipped" >&2
    warned=1
    continue
  fi
  link "$HOME/skills/$name" "$HOME/.claude/skills/$name"
  n=$((n + 1))
done < <(cat "$REPO/skills/global-skills.txt"; echo)
echo "global skills: $n listed"

link "$REPO/orchestrator/ccpm" "$HOME/.claude/skills/ccpm"

agents_out="$(SKILLS_ROOT="$HOME/skills" sh "$REPO/skills/bin/install-agents.sh" 2>&1)"
echo "$agents_out"
case "$agents_out" in *WARN:*) warned=1 ;; esac

# Optional private overlay. A name this repo already provides is skipped, never shadowed.
overlay() { # overlay <list> <subdir> <suffix> <dest dir>
  local list="$PRIVATE/$1" name src
  [ -f "$list" ] || return 0
  while IFS= read -r name; do
    case "$name" in ''|'#'*) continue ;; esac
    src="$PRIVATE/$2/$name$3"
    if [ -e "$REPO/$2/$name$3" ]; then
      echo "WARN: overlay '$name' is already provided by this repo — skipped" >&2
      warned=1
    elif [ ! -e "$src" ]; then
      echo "WARN: $list lists '$name' but $src does not exist — skipped" >&2
      warned=1
    else
      link "$src" "$4/$name$3"
    fi
  done < <(cat "$list"; echo)
}
overlay overlay-skills.txt skills "" "$HOME/.claude/skills"
overlay overlay-agents.txt skills/agents .md "$HOME/.claude/agents"

if [ -f "$PRIVATE/vstack.json" ]; then link "$PRIVATE/vstack.json" "$HOME/.claude/vstack.json"; fi
if [ ! -e "$HOME/.claude/vstack.json" ]; then
  echo "WARN: no ~/.claude/vstack.json, so agents may merge in every repository. To keep merging for yourself in some, list them there: {\"userMergesOnly\": [\"owner/repo\"]}" >&2
  warned=1
fi

mkdir -p "$HOME/.local/bin"
link "$REPO/bin/vstack" "$HOME/.local/bin/vstack"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "WARN: ~/.local/bin is not on your PATH, so \`vstack\` will not be found" >&2; warned=1 ;; esac
git -C "$REPO" config core.hooksPath githooks
node "$REPO/hooks/register.mjs" "$HOME/.claude/settings.json" "$REPO/hooks/guard.mjs"

if [ "$warned" -eq 1 ]; then
  echo "done, with warnings (see above)"
else
  echo "done"
fi
