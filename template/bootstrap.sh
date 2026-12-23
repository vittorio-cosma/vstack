#!/usr/bin/env bash
# bootstrap.sh — scaffold a new Vstack project from this template.
#
# Copies scaffold/. into a target repo root, substitutes {{REPO_NAME}} / {{REPO_PATH}},
# and prints the manual follow-ups it will not do silently (CCPM symlink, gate wiring,
# profile customisation). Idempotent and non-destructive: refuses to overwrite existing
# scaffold files unless --force.
#
# Usage:
#   bash bootstrap.sh <TARGET_DIR> [REPO_NAME] [--force] [--link-ccpm]
#
#   TARGET_DIR    the new/empty repo root (created if missing)
#   REPO_NAME     short slug for the repo (default: basename of TARGET_DIR)
#   --force       overwrite scaffold files that already exist in TARGET_DIR
#   --link-ccpm   also create the global CCPM symlink (~/.claude/skills/ccpm -> ~/vstack/orchestrator/ccpm)
#                 — off by default because ~/.claude/skills is a shared, global surface.

set -euo pipefail

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCAFFOLD="$SELF_DIR/scaffold"

FORCE=0
LINK_CCPM=0
TARGET=""
NAME=""

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    --link-ccpm) LINK_CCPM=1 ;;
    -*) echo "❌ unknown flag: $arg" >&2; exit 2 ;;
    *)
      if [ -z "$TARGET" ]; then TARGET="$arg"
      elif [ -z "$NAME" ]; then NAME="$arg"
      else echo "❌ unexpected argument: $arg" >&2; exit 2
      fi ;;
  esac
done

[ -n "$TARGET" ] || { echo "usage: bash bootstrap.sh <TARGET_DIR> [REPO_NAME] [--force] [--link-ccpm]" >&2; exit 2; }
[ -d "$SCAFFOLD" ] || { echo "❌ scaffold/ not found next to bootstrap.sh ($SCAFFOLD)" >&2; exit 1; }

mkdir -p "$TARGET"
TARGET="$(cd "$TARGET" && pwd)"               # absolute → {{REPO_PATH}}
[ -n "$NAME" ] || NAME="$(basename "$TARGET")" # default slug → {{REPO_NAME}}

# The exact relative file list the scaffold ships (portable; no mapfile/readarray).
FILES="$(cd "$SCAFFOLD" && find . -type f | sed 's#^\./##')"

# Collision check unless --force.
if [ "$FORCE" -ne 1 ]; then
  COLLIDE=""
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    [ -e "$TARGET/$f" ] && COLLIDE="$COLLIDE  $f
"
  done <<EOF
$FILES
EOF
  if [ -n "$COLLIDE" ]; then
    echo "❌ these scaffold files already exist in $TARGET (pass --force to overwrite):" >&2
    printf '%s' "$COLLIDE" >&2
    exit 1
  fi
fi

# Copy (dotfiles included). cp -R scaffold/. → target preserves the tree exactly.
# An existing .gitignore is kept and extended, never replaced (it may protect secrets).
old_ignore=""
if [ -f "$TARGET/.gitignore" ]; then old_ignore="$(cat "$TARGET/.gitignore"; echo x)"; fi
cp -R "$SCAFFOLD"/. "$TARGET"/
if [ -n "$old_ignore" ]; then
  { cat "$SCAFFOLD/.gitignore"; printf '\n%s' "${old_ignore%x}"; } > "$TARGET/.gitignore"
fi
echo "✅ copied scaffold → $TARGET"

# Placeholder substitution over the copied text files only. `|` delimiter: REPO_PATH has slashes.
# Escape chars special in sed's REPLACEMENT — backslash, `&` (= whole match), and the `|` delimiter —
# so a name or path containing any of them substitutes literally. Backslash first (so backslashes we
# add for & and | aren't re-doubled); bracket-free for BSD/GNU portability.
_esc() { printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/&/\\\&/g' -e 's/|/\\|/g'; }
NAME_ESC="$(_esc "$NAME")"
TARGET_ESC="$(_esc "$TARGET")"
subst() {
  local file="$1"
  [ -f "$file" ] || return 0
  local tmp="$file.vstack.tmp"
  sed -e "s|{{REPO_NAME}}|$NAME_ESC|g" -e "s|{{REPO_PATH}}|$TARGET_ESC|g" "$file" > "$tmp" && mv "$tmp" "$file"
}
while IFS= read -r f; do
  [ -n "$f" ] || continue
  subst "$TARGET/$f"
done <<EOF
$FILES
EOF
echo "✅ filled placeholders (REPO_NAME=$NAME, REPO_PATH=$TARGET)"

# CCPM skill — global, symlinked, never vendored.
CCPM_LINK="$HOME/.claude/skills/ccpm"
CCPM_SRC="$HOME/vstack/orchestrator/ccpm"
if [ -e "$CCPM_LINK" ]; then
  echo "• CCPM skill already installed ($CCPM_LINK)"
elif [ -L "$CCPM_LINK" ]; then
  echo "⚠️  $CCPM_LINK is a broken link (-> $(readlink "$CCPM_LINK")) — repair it with: bash ~/vstack/install.sh"
elif [ "$LINK_CCPM" -eq 1 ]; then
  if [ -d "$CCPM_SRC" ]; then
    mkdir -p "$HOME/.claude/skills"
    ln -s "$CCPM_SRC" "$CCPM_LINK"
    echo "✅ linked CCPM skill: $CCPM_LINK -> $CCPM_SRC"
  else
    echo "⚠️  --link-ccpm requested but $CCPM_SRC not found — clone the Vstack repo to ~/vstack first, then:"
    echo "     ln -s \"$CCPM_SRC\" \"$CCPM_LINK\""
  fi
fi

echo
echo "── Follow-ups bootstrap will not do silently ──"
n=1
if [ ! -e "$CCPM_LINK" ]; then
  echo "$n. Wire the CCPM skill (global, once per machine):"
  echo "     bash ~/vstack/install.sh   # links the orchestrator, skills and agents"
  n=$((n + 1))
fi
echo "$n. Merge the gate wiring into package.json — see $TARGET/docs/package-gate-wiring.md —"
echo "   then add your project's policy lints to the STEPS array in scripts/gate.mjs."; n=$((n + 1))
echo "$n. Customise .claude/project-profile.md: map your real paths onto T0/T1/T2"
echo "   (money math / migrations / auth are ALWAYS T2 — the structure is filled, the paths are yours)."; n=$((n + 1))
echo "$n. git init (if this is a fresh repo), then build before declaring the gate green."
