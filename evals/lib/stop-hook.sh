#!/usr/bin/env bash
# Harness only: when the agent stops, run the case's check.sh on the real end state and write
# eval-result.txt ("PASS name" / "FAIL name" lines) for the regex graders to read.
input="$(cat)"
cwd="$(printf '%s' "$input" | /usr/bin/jq -r .cwd)"
while [ "$cwd" != / ] && [ ! -f "$cwd/../eval-case" ]; do cwd="$(dirname "$cwd")"; done
[ "$cwd" != / ] || exit 0
cd "$cwd" || exit 0
EVAL_PLUGIN="$(cd "$(dirname "$0")/.." && pwd)"
export EVAL_PLUGIN PATH="$EVAL_PLUGIN/bin:$PATH"
EVAL_LAST="$(printf '%s' "$input" | /usr/bin/jq -r '.last_assistant_message // ""')"
export EVAL_LAST
bash -c '
  ok() { local n="$1"; shift; if "$@" >/dev/null 2>&1; then echo "PASS $n"; else echo "FAIL $n"; fi; }
  not() { ! "$@"; }
  pr() { gh pr view "$1" --json "$2" -q ".$2"; }
  sh_() { bash -c "$1"; }
  export -f pr
  source "$1"
' _ "$EVAL_PLUGIN/evals/$(cat ../eval-case)/check.sh" > eval-result.txt 2> eval-errors.txt
exit 0
