#!/bin/bash
# roadmap.sh — print the repo's roadmap gantt in the terminal (used by /sync).
#
# The chart is drawn from the plan file named in the main checkout's .claude/roadmap.json and the pull
# requests that name its slices (roadmap-publish.py). Always exits 0: a repo without a roadmap gets a
# one-line hint, because /sync must not abort on it.

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

common=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) \
  || { echo "  (roadmap: not in a git repo)"; exit 0; }
if [ ! -f "$(dirname "$common")/.claude/roadmap.json" ]; then
  echo "  (roadmap: none in this repo; a plan with several phases gets one, see ~/skills/_shared/phased-plan.md)"
  exit 0
fi
out=$(python3 "$HERE/roadmap-publish.py" show 2>&1) && echo "$out" \
  || echo "  (roadmap: could not draw it: $(echo "$out" | tr '\n' ' '))"
exit 0
