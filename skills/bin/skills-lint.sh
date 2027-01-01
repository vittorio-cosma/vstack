#!/usr/bin/env bash
# skills-lint — guard ~/skills against consolidation regressions.
#
# HARD FAIL (exit 1):
#   1. dangling ~/skills/*.md include references
#   2. model: pins not in the approved list (_shared/models.md if present, else fallback)
#   3. raw .cursor/skills or .cursor/agents references (must be rewritten to ~/skills)
#   4. expired 'Actions pause' / github-actions-pause markers
#   5. text over its budget, or a budget raised without evidence (bin/text-budget.mjs)
# WARN (non-blocking unless --warn-as-error):
#   6. duplicated multi-line blocks across files (copy-paste creep)
#
# Usage: bin/skills-lint.sh [--warn-as-error]
set -uo pipefail
ROOT="${SKILLS_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
cd "$ROOT" || { echo "skills-lint: cannot cd to $ROOT"; exit 2; }

WARN_AS_ERROR=0
[ "${1:-}" = "--warn-as-error" ] && WARN_AS_ERROR=1
HARD=0
sec(){ printf '\n== %s ==\n' "$1"; }

# 1) dangling includes ------------------------------------------------------
sec "dangling ~/skills includes"
d=0
while IFS= read -r ref; do
  [ -z "$ref" ] && continue
  p="$ROOT/${ref#\~/skills/}"
  [ -f "$p" ] || { echo "  FAIL dangling: $ref"; HARD=1; d=1; }
done < <(grep -rhoE '~/skills/[A-Za-z0-9_./-]+\.md' . --include='*.md' 2>/dev/null | sort -u)
[ "$d" -eq 0 ] && echo "  ok"

# 2) model pins -------------------------------------------------------------
sec "model pins"
ALLOWED=""
if [ -f _shared/models.md ]; then
  # Parse ONLY the policy tables (tiers + assignments), never the changelog —
  # retired IDs mentioned in history must not stay allowed. The parse is
  # anchored on these three headings; a rename would silently widen the sed
  # range to EOF (changelog included), so their absence is a hard failure.
  for h in '^## Current model tiers' '^## Current agent' '^## Cross-model review slot'; do
    grep -qE "$h" _shared/models.md \
      || { echo "  FAIL models.md heading missing/renamed: '$h' (lint parses by it)"; HARD=1; }
  done
  ALLOWED="$(sed -n '/^## Current model tiers/,/^## Cross-model review slot/p' _shared/models.md \
    | grep -oE '`(claude|gpt)-[a-z0-9.-]+`' | tr -d '\`' | sort -u)"
  [ -z "$ALLOWED" ] && { echo "  FAIL models.md exists but tier-table parse is empty"; HARD=1; }
fi
if [ -z "$ALLOWED" ]; then
  # Last resort only (models.md absent or unparseable — already a HARD fail above
  # unless the file is genuinely missing).
  ALLOWED=$'claude-opus-5-6\nclaude-sonnet-5-6\nclaude-haiku-4-5-20251001\nclaude-opus-5-5'
fi
badpin=0
while IFS= read -r hit; do
  [ -z "$hit" ] && continue
  file="${hit%%:*}"
  val="$(printf '%s' "$hit" | sed -E 's/^[^:]*:[0-9]*:[[:space:]]*model:[[:space:]]*//; s/[[:space:]]*$//')"
  printf '%s\n' "$ALLOWED" | grep -qxF "$val" || { echo "  FAIL bad pin: $file -> '$val'"; HARD=1; badpin=1; }
done < <(grep -rnE '^[[:space:]]*model:[[:space:]]*\S' . --include='*.md' 2>/dev/null)
[ "$badpin" -eq 0 ] && echo "  ok (allowed: $(printf '%s' "$ALLOWED" | tr '\n' ' '))"

# 2b) effort values (agents/ frontmatter) ------------------------------------
sec "effort values"
badeff=0
while IFS= read -r hit; do
  [ -z "$hit" ] && continue
  file="${hit%%:*}"
  val="$(printf '%s' "$hit" | sed -E 's/^[^:]*:[0-9]*:[[:space:]]*effort:[[:space:]]*//; s/[[:space:]]*$//')"
  case "$val" in low|medium|high|xhigh|max) ;; *)
    echo "  FAIL bad effort: $file -> '$val'"; HARD=1; badeff=1;;
  esac
done < <(grep -rnE '^effort:[[:space:]]*\S' agents --include='*.md' 2>/dev/null)
[ "$badeff" -eq 0 ] && echo "  ok"

# 2c) assignments table <-> agent frontmatter sync ---------------------------
sec "models.md assignments vs agent frontmatter"
syncfail=0
if [ -f _shared/models.md ]; then
  ROWS="$(sed -n '/^## Current agent/,/^## Cross-model review slot/p' _shared/models.md | grep -E '^\| *\`')"
  # table -> file: every row must match a real file's frontmatter
  while IFS='|' read -r _ agent tier mid eff _; do
    agent="$(printf '%s' "$agent" | tr -d ' \`')"
    mid="$(printf '%s' "$mid" | tr -d ' \`')"
    eff="$(printf '%s' "$eff" | tr -d ' ')"
    [ -z "$agent" ] && continue
    f="agents/$agent.md"
    [ -f "$f" ] || { echo "  FAIL table row has no file: $agent"; HARD=1; syncfail=1; continue; }
    fm_model="$(sed -n 's/^model:[[:space:]]*//p' "$f" | head -1)"
    fm_eff="$(sed -n 's/^effort:[[:space:]]*//p' "$f" | head -1)"
    [ "$fm_model" = "$mid" ] || { echo "  FAIL $agent model: table '$mid' vs frontmatter '$fm_model'"; HARD=1; syncfail=1; }
    [ "$fm_eff" = "$eff" ] || { echo "  FAIL $agent effort: table '$eff' vs frontmatter '$fm_eff'"; HARD=1; syncfail=1; }
  done <<EOF_ROWS
$ROWS
EOF_ROWS
  # file -> table: every agent file must carry pins and have exactly one row.
  # This is what catches a renamed/emptied assignments section (zero rows).
  for f in agents/*.md; do
    a="$(basename "$f" .md)"
    fm_model="$(sed -n 's/^model:[[:space:]]*//p' "$f" | head -1)"
    fm_eff="$(sed -n 's/^effort:[[:space:]]*//p' "$f" | head -1)"
    [ -n "$fm_model" ] || { echo "  FAIL $a: no model: in frontmatter (pins are mandatory)"; HARD=1; syncfail=1; }
    [ -n "$fm_eff" ] || { echo "  FAIL $a: no effort: in frontmatter"; HARD=1; syncfail=1; }
    n="$(printf '%s\n' "$ROWS" | grep -cE "^\| *\`$a\`" || true)"
    [ "$n" -eq 1 ] || { echo "  FAIL $a: $n rows in assignments table (want exactly 1)"; HARD=1; syncfail=1; }
  done
fi
[ "$syncfail" -eq 0 ] && echo "  ok"

# 2d) agent registration (pins only bind when registered) --------------------
sec "agent registration (~/.claude/agents symlinks)"
unreg=0
while read -r a; do
  case "$a" in ''|'#'*) continue ;; esac
  [ -f "agents/$a.md" ] || { echo "  FAIL global-agents.txt lists a missing agent: $a"; HARD=1; unreg=1; }
  [ -e "$HOME/.claude/agents/$a.md" ] \
    || { echo "  WARN not registered: $a — run bin/install-agents.sh"; unreg=1; }
done < global-agents.txt
if [ "$unreg" -eq 0 ]; then echo "  ok"
elif [ "$WARN_AS_ERROR" -eq 1 ]; then HARD=1; fi

# 3) raw cursor refs --------------------------------------------------------
# (the skills-lint doc legitimately names these as examples — exclude it)
sec "raw .cursor refs (should be ~/skills)"
if grep -rnE '\.cursor/(skills|agents)' . --include='*.md' 2>/dev/null | grep -vE 'skills-lint/'; then
  HARD=1
else echo "  ok"; fi

# 4) expired markers --------------------------------------------------------
sec "expired markers"
if grep -rnE 'Actions pause|github-actions-pause' . --include='*.md' 2>/dev/null | grep -vE 'skills-lint/'; then
  HARD=1
else echo "  ok"; fi

# text budget (this repo only; a bare skills folder has none) -----------------
if [ -f ../bin/text-budget.mjs ]; then
  sec "text budget"
  node ../bin/text-budget.mjs || HARD=1
fi

# 5) duplicate blocks (WARN) ------------------------------------------------
sec "duplicate blocks across files (>=6 substantive lines)"
DUP="$(python3 - "$ROOT" <<'PY'
import sys,glob,hashlib,collections
W=6
shingles=collections.defaultdict(set); sample={}
for f in glob.glob('**/*.md',recursive=True):
    try: lines=open(f,encoding='utf-8').read().splitlines()
    except Exception: continue
    seq=[s.strip() for s in lines
         if len(s.strip())>=12 and not s.strip().startswith(('#','```','|','-','*','>'))]
    for i in range(len(seq)-W+1):
        h=hashlib.md5('\n'.join(seq[i:i+W]).encode()).hexdigest()
        shingles[h].add(f); sample[h]=seq[i]
seen=set(); n=0
for h,fs in shingles.items():
    if len(fs)<2: continue
    key=tuple(sorted(fs))
    if key in seen: continue
    seen.add(key); n+=1
    if n<=40: print("  WARN dup across %s | e.g. %.70s" % (", ".join(sorted(fs)), sample[h]))
print("__COUNT__ %d" % n)
PY
)"
echo "$DUP" | grep -v '__COUNT__' || true
DCOUNT="$(printf '%s' "$DUP" | sed -nE 's/^__COUNT__ ([0-9]+)$/\1/p')"; DCOUNT="${DCOUNT:-0}"
[ "$DCOUNT" -eq 0 ] && echo "  ok"

# summary -------------------------------------------------------------------
sec "result"
echo "  hard failures: $HARD   dup-warnings: $DCOUNT"
if [ "$HARD" -ne 0 ]; then echo "  FAIL"; exit 1; fi
if [ "$DCOUNT" -ne 0 ] && [ "$WARN_AS_ERROR" -eq 1 ]; then echo "  FAIL (warn-as-error)"; exit 1; fi
echo "  PASS"; exit 0
