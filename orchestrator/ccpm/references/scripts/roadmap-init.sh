#!/bin/bash
# roadmap-init.sh — give a repo a roadmap chart drawn from its plan file.
#
#   ROADMAP_PLAN=docs/plans/<plan>.md bash roadmap-init.sh
#
# Records the plan's path in the main checkout's .claude/roadmap.json and prints the README line that
# shows the chart. Safe to re-run: it keeps other settings, such as "skip", and removes the ids of the
# GitHub Project that older versions kept.

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

command -v gh >/dev/null 2>&1 || { echo "❌ gh CLI not found."; exit 1; }
command -v jq >/dev/null 2>&1 || { echo "❌ jq not found."; exit 1; }
[ -n "${ROADMAP_PLAN:-}" ] || { echo "❌ Set ROADMAP_PLAN to the plan file, e.g. docs/plans/roadmap.md."; exit 1; }
repo=$(gh repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null)
[ -n "$repo" ] || { echo "❌ No GitHub repo found here."; exit 1; }

# The config is gitignored, so it lives in the main checkout, where roadmap-publish.py reads it.
cd "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")" || exit 1
mkdir -p .claude
old='{}'; [ -s .claude/roadmap.json ] && old=$(cat .claude/roadmap.json)
new=$(echo "$old" | jq --arg plan "$ROADMAP_PLAN" '
  del(.project_number, .project_id, .owner, .title, .start_field, .target_field, .start_field_id, .target_field_id)
  + {plan: $plan}') \
  || { echo "❌ .claude/roadmap.json is not valid JSON; fix or remove it, then re-run."; exit 1; }
echo "$new" > .claude/roadmap.json
echo "✅ Wrote .claude/roadmap.json"
echo
echo "Next: put this line in the README, on one line. Once the plan is on the default branch, run:"
echo "  python3 \"$HERE/roadmap-publish.py\" publish"
echo
raw="https://github.com/$repo/raw/roadmap"
echo "<a href=\"https://github.com/$repo/tree/roadmap\"><picture><source media=\"(prefers-color-scheme: dark)\" srcset=\"$raw/gantt-dark.svg\"><img alt=\"Roadmap gantt\" src=\"$raw/gantt-light.svg\"></picture></a>"
