#!/bin/bash
# roadmap-init.sh — idempotent bootstrap of the Vstack Roadmap GitHub Project.
#
# Creates (or reuses) a user-owned Project v2 (title: see ROADMAP_PROJECT_TITLE) and ensures it has
# two DATE fields, "Start" and "Target", that the orchestrator reads to render the gantt
# (roadmap.sh). Writes .claude/roadmap.json in the current repo so roadmap.sh and the
# epic-sync step find the project without re-discovering it.
#
# Projects v2 are free on user/org accounts, but gh needs the `project` OAuth scope:
#   gh auth refresh -s project --hostname github.com      # one-time, interactive
#
# Safe to run repeatedly — it never creates a second project or duplicate fields.
#
# Env knobs:
#   ROADMAP_OWNER          owner login (default: @me)
#   ROADMAP_PROJECT_TITLE  project title (default: the one already in .claude/roadmap.json; else
#                          "Vstack Roadmap"). With ROADMAP_PLAN: "<repo> roadmap", unless the
#                          config already has a plan
#   ROADMAP_PLAN           plan file to draw the gantt from (see roadmap-publish.py); kept on re-runs

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OWNER="${ROADMAP_OWNER:-@me}"

command -v gh >/dev/null 2>&1 || { echo "❌ gh CLI not found."; exit 1; }
command -v jq >/dev/null 2>&1 || { echo "❌ jq not found (needed to parse gh JSON)."; exit 1; }

# Scope preflight — one clear instruction if the token can't touch Projects.
if ! gh project list --owner "$OWNER" --limit 1 >/dev/null 2>&1; then
  echo "❌ gh cannot access Projects for owner '$OWNER'."
  echo "   Grant the Projects scope once (interactive), then re-run this script:"
  echo "     gh auth refresh -s project --hostname github.com"
  exit 1
fi

repo=$(gh repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null)
TITLE="${ROADMAP_PROJECT_TITLE:-}"
keep='.title // empty'
if [ -n "${ROADMAP_PLAN:-}" ]; then
  [ -n "$repo" ] || { echo "❌ ROADMAP_PLAN needs a GitHub repo, and none was found here."; exit 1; }
  # The config is gitignored, so it lives in the main checkout, where roadmap-publish.py reads it.
  cd "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")" || exit 1
  # A repo drawn from a plan gets its own project; one set up only for epics may be on a shared one.
  keep='select(.plan) | .title // empty'
fi
[ -n "$TITLE" ] || TITLE=$(jq -r "$keep" .claude/roadmap.json 2>/dev/null)
[ -n "$TITLE" ] || TITLE="${ROADMAP_PLAN:+${repo##*/} roadmap}"
TITLE="${TITLE:-Vstack Roadmap}"

# Find or create the project by exact title. Capture BOTH the number (for humans/CLI
# discovery) and the node id PVTP_… (required by item-edit --project-id).
proj_json=$(gh project list --owner "$OWNER" --format json --limit 100)
num=$(echo "$proj_json" | jq -r --arg t "$TITLE" '.projects[]? | select(.title==$t) | .number' | head -1)
pid=$(echo "$proj_json" | jq -r --arg t "$TITLE" '.projects[]? | select(.title==$t) | .id'     | head -1)
if [ -z "$num" ]; then
  created=$(gh project create --owner "$OWNER" --title "$TITLE" --format json)
  num=$(echo "$created" | jq -r '.number')
  pid=$(echo "$created" | jq -r '.id')
  [ -n "$num" ] && [ "$num" != "null" ] || { echo "❌ project create did not return a number."; exit 1; }
  echo "✅ Created GitHub Project #$num — \"$TITLE\""
else
  echo "• GitHub Project #$num — \"$TITLE\" already exists"
fi

# Ensure a DATE field exists (idempotent).
ensure_date_field() {
  local name="$1"
  if gh project field-list "$num" --owner "$OWNER" --format json \
       | jq -e --arg n "$name" '.fields[]? | select(.name==$n)' >/dev/null 2>&1; then
    echo "• Field \"$name\" already present"
  else
    gh project field-create "$num" --owner "$OWNER" --name "$name" --data-type DATE >/dev/null \
      && echo "✅ Created DATE field \"$name\"" \
      || { echo "❌ Could not create field \"$name\"."; exit 1; }
  fi
}
ensure_date_field "Start"
ensure_date_field "Target"

# Resolve the DATE field node ids PVTF_… (required by item-edit --field-id; there is NO
# --field-by-name flag in gh — confirmed against gh 2.92.0).
fields_json=$(gh project field-list "$num" --owner "$OWNER" --format json)
start_fid=$(echo "$fields_json"  | jq -r '.fields[]? | select(.name=="Start")  | .id' | head -1)
target_fid=$(echo "$fields_json" | jq -r '.fields[]? | select(.name=="Target") | .id' | head -1)

# Cache the project coordinates for roadmap.sh / epic sync (repo-local). Store the node ids
# so date-setting never has to re-resolve them.
mkdir -p .claude
old='{}'; [ -s .claude/roadmap.json ] && old=$(cat .claude/roadmap.json)
new=$(echo "$old" | jq --argjson num "$num" --arg pid "$pid" --arg owner "$OWNER" --arg title "$TITLE" \
  --arg sf "$start_fid" --arg tf "$target_fid" --arg plan "${ROADMAP_PLAN:-}" '
  . + {project_number: $num, project_id: $pid, owner: $owner, title: $title,
       start_field: "Start", target_field: "Target", start_field_id: $sf, target_field_id: $tf}
  + (if $plan == "" then {} else {plan: $plan} end)') \
  || { echo "❌ .claude/roadmap.json is not valid JSON; fix or remove it, then re-run."; exit 1; }
echo "$new" > .claude/roadmap.json
echo "✅ Wrote .claude/roadmap.json (project #$num, id $pid)"

# Show the project on the repo's Projects tab, and give it a timeline view. Best-effort.
login="$OWNER"; [ "$login" = "@me" ] && login=$(gh api user -q .login)
if [ -n "$repo" ] && [ "${repo%%/*}" = "$login" ]; then
  gh project link "$num" --owner "$login" --repo "${repo##*/}" >/dev/null 2>&1 \
    && echo "✅ Linked the project to $repo" || echo "• Could not link the project to $repo"
fi
layouts=$(gh api graphql -f id="$pid" -f query='query($id:ID!){node(id:$id){... on ProjectV2{views(first:50){nodes{layout}}}}}' 2>/dev/null)
if [ -n "$layouts" ] && ! echo "$layouts" | grep -q ROADMAP_LAYOUT; then
  # The docs call this path parameter user_id, but it wants the login; the numeric id is a 404.
  gh api -X POST "users/$login/projectsV2/$num/views" -H "X-GitHub-Api-Version: 2026-03-10" \
    -f name=Gantt -f layout=roadmap >/dev/null 2>&1 \
    && echo "✅ Created the Gantt view" || echo "• Add a Roadmap view by hand: New view → Roadmap"
fi
echo
if [ -n "${ROADMAP_PLAN:-}" ]; then
  echo "Next: put this line in the README, on one line. Once the plan is on the default branch, run:"
  echo "  python3 \"$HERE/roadmap-publish.py\" publish"
  echo
  raw="https://github.com/$repo/raw/roadmap"
  echo "<a href=\"https://github.com/$repo/tree/roadmap\"><picture><source media=\"(prefers-color-scheme: dark)\" srcset=\"$raw/gantt-dark.svg\"><img alt=\"Roadmap gantt\" src=\"$raw/gantt-light.svg\"></picture></a>"
  exit 0
fi
echo "Next: sync an epic (it is auto-added to the project), then set its dates. gh identifies"
echo "the project and fields by NODE ID (PVTP_…/PVTF_…), not by number or name — the ids are"
echo "cached in .claude/roadmap.json. Resolve the epic's item id from its issue url, then:"
cat <<'RECIPE'
  cfg=.claude/roadmap.json
  PID=$(jq -r .project_id "$cfg"); SFID=$(jq -r .start_field_id "$cfg"); TFID=$(jq -r .target_field_id "$cfg")
  NUM=$(jq -r .project_number "$cfg"); OWN=$(jq -r .owner "$cfg")
  ITEM=$(gh project item-list "$NUM" --owner "$OWN" --format json \
           | jq -r --arg u "<epic_issue_url>" '.items[] | select(.content.url==$u) | .id')
  gh project item-edit --project-id "$PID" --id "$ITEM" --field-id "$SFID" --date 2026-12-21
  gh project item-edit --project-id "$PID" --id "$ITEM" --field-id "$TFID" --date 2027-01-15
RECIPE
echo "Render the roadmap any time with:  /sync   (or: bash \"$HERE/roadmap.sh\")"
