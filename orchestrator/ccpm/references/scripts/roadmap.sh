#!/bin/bash
# roadmap.sh — render the Vstack roadmap/gantt from a GitHub Project, in the terminal.
#
# The orchestrator reads epics' Start/Target dates from a GitHub Project and draws the
# roadmap itself, so the operator never has to open GitHub to see where things stand
# (~/vstack/docs/architecture.md § "Tracking & roadmap").
#
# Two stages, deliberately separated so the RENDER half is testable WITHOUT the
# `project` OAuth scope:
#   1. FETCH  — Project items as JSON. Needs read:project. Override with
#               ROADMAP_FIXTURE=<file.json> to render saved/sample data offline.
#   2. RENDER — pure JSON -> ASCII gantt. No network. Fully testable.
#
# Env knobs:
#   ROADMAP_FIXTURE        path to a JSON file (skips the gh fetch entirely)
#   ROADMAP_OWNER          project owner login (default: @me; or .claude/roadmap.json)
#   ROADMAP_PROJECT_TITLE  project title to discover (default: "Vstack Roadmap")
#   ROADMAP_WIDTH          gantt track width in columns (default: 44)
#
# Always exits 0: a missing scope / project / item set is a clean "nothing to show",
# never an error — /sync must not abort on the roadmap.

set -uo pipefail
WIDTH="${ROADMAP_WIDTH:-44}"
OWNER="${ROADMAP_OWNER:-@me}"
TITLE="${ROADMAP_PROJECT_TITLE:-Vstack Roadmap}"
ERRFILE="$(mktemp 2>/dev/null || echo /tmp/roadmap.$$.err)"
trap 'rm -f "$ERRFILE"' EXIT

# --- epoch helper: BSD date first (macOS), GNU fallback ---
to_epoch() {
  [ -n "${1:-}" ] || return 0
  date -j -f "%Y-%m-%d" "$1" "+%s" 2>/dev/null || date -d "$1" "+%s" 2>/dev/null || true
}

have_jq() { command -v jq >/dev/null 2>&1; }

# --- FETCH: echoes JSON on success, or a sentinel token the caller interprets ---
fetch_items() {
  if [ -n "${ROADMAP_FIXTURE:-}" ]; then
    cat "$ROADMAP_FIXTURE"; return 0
  fi
  command -v gh >/dev/null 2>&1 || { echo "__NOGH__"; return 0; }
  have_jq || { echo "__NOJQ__"; return 0; }

  local num=""
  if [ -f .claude/roadmap.json ]; then
    num=$(jq -r '.project_number // empty' .claude/roadmap.json 2>/dev/null || true)
    local o; o=$(jq -r '.owner // empty' .claude/roadmap.json 2>/dev/null || true)
    [ -n "$o" ] && OWNER="$o"
    local tt; tt=$(jq -r '.title // empty' .claude/roadmap.json 2>/dev/null || true)
    [ -n "$tt" ] && TITLE="$tt"
  fi

  if [ -z "$num" ]; then
    local list
    if ! list=$(gh project list --owner "$OWNER" --format json --limit 100 2>"$ERRFILE"); then
      if grep -qiE 'scope|insufficient|project' "$ERRFILE"; then echo "__SCOPE__"; else echo "__GHERR__"; fi
      return 0
    fi
    num=$(echo "$list" | jq -r --arg t "$TITLE" '.projects[]? | select(.title==$t) | .number' | head -1)
  fi
  [ -z "$num" ] && { echo "__NOPROJECT__"; return 0; }

  local items
  if ! items=$(gh project item-list "$num" --owner "$OWNER" --format json --limit 200 2>"$ERRFILE"); then
    if grep -qiE 'scope|insufficient' "$ERRFILE"; then echo "__SCOPE__"; else echo "__GHERR__"; fi
    return 0
  fi
  echo "$items"
}

# --- RENDER: pure JSON -> ASCII gantt ---
render() {
  local json="$1"
  have_jq || { echo "  (roadmap: jq not installed — cannot render)"; return 0; }

  # Rows as TSV: title \t start \t target \t status. Date fields are flattened as
  # top-level keys by `gh project item-list --format json`; try the lowercased key
  # the bootstrap creates ("Start"->start, "Target"->target) and the exact-name key.
  local rows
  rows=$(echo "$json" | jq -r '
    (.items // [])[] |
    [ (.title // .content.title // "untitled"),
      (.start  // .Start  // ""),
      (.target // .Target // ""),
      (.status // "") ] | @tsv' 2>/dev/null)
  if [ -z "$rows" ]; then
    echo "  (roadmap: project has no items yet — sync an epic to populate it)"
    return 0
  fi

  local today today_e; today=$(date '+%Y-%m-%d'); today_e=$(to_epoch "$today")

  # Pass 1 — window bounds across dated rows (fold today in so its marker lands on-chart).
  local min_e="" max_e="" dated=0
  local undated=""
  while IFS=$'\t' read -r title s t st; do
    [ -n "$title" ] || continue
    local se te; se=$(to_epoch "$s"); te=$(to_epoch "$t")
    if [ -z "$se" ] || [ -z "$te" ]; then
      undated+="${undated:+, }${title}"
      continue
    fi
    dated=$((dated+1))
    # Fold BOTH endpoints into the window so a reversed start>target still bounds correctly.
    local e
    for e in "$se" "$te"; do
      if [ -z "$min_e" ] || [ "$e" -lt "$min_e" ]; then min_e="$e"; fi
      if [ -z "$max_e" ] || [ "$e" -gt "$max_e" ]; then max_e="$e"; fi
    done
  done <<< "$rows"

  if [ "$dated" -eq 0 ]; then
    echo "  (roadmap: no epics have Start+Target dates yet — set them in the Project)"
    [ -n "$undated" ] && echo "  Undated epics: $undated"
    return 0
  fi

  if [ -n "$today_e" ]; then
    [ "$today_e" -lt "$min_e" ] && min_e="$today_e"
    [ "$today_e" -gt "$max_e" ] && max_e="$today_e"
  fi
  local span=$(( max_e - min_e )); [ "$span" -le 0 ] && span=86400

  col() { # epoch -> column 0..WIDTH-1
    local e="$1" c
    c=$(( (e - min_e) * (WIDTH - 1) / span ))
    [ "$c" -lt 0 ] && c=0; [ "$c" -gt $((WIDTH-1)) ] && c=$((WIDTH-1))
    echo "$c"
  }
  local today_c=-1; [ -n "$today_e" ] && today_c=$(col "$today_e")

  # Header
  local d_min d_max
  d_min=$(date -r "$min_e" '+%b %d' 2>/dev/null || date -d "@$min_e" '+%b %d' 2>/dev/null)
  d_max=$(date -r "$max_e" '+%b %d' 2>/dev/null || date -d "@$max_e" '+%b %d' 2>/dev/null)
  printf '  Roadmap — %s  %s … %s  (| = today)\n' "$TITLE" "$d_min" "$d_max"
  printf '  %-18s %s\n' "" "$(printf '%*s' "$WIDTH" '' | tr ' ' '-')"

  # Pass 2 — one track per dated epic.
  local any_overdue=0
  while IFS=$'\t' read -r title s t st; do
    [ -n "$title" ] || continue
    local se te; se=$(to_epoch "$s"); te=$(to_epoch "$t")
    [ -n "$se" ] && [ -n "$te" ] || continue
    local sc tc; sc=$(col "$se"); tc=$(col "$te")
    [ "$tc" -lt "$sc" ] && tc="$sc"

    local track="" i ch
    for ((i=0; i<WIDTH; i++)); do
      if (( i>=sc && i<=tc )); then ch='='; else ch=' '; fi
      if (( i==today_c )); then
        if [ "$ch" = "=" ]; then ch='|'; else ch=':'; fi
      fi
      track+="$ch"
    done

    # Status tag
    local tag
    local stl; stl=$(echo "$st" | tr '[:upper:]' '[:lower:]')
    if [ "$stl" = "done" ] || [ "$stl" = "completed" ]; then
      tag="done"
    elif [ -n "$today_e" ] && [ "$te" -lt "$today_e" ]; then
      tag="OVERDUE*"; any_overdue=1
    elif [ -n "$today_e" ] && [ "$se" -gt "$today_e" ]; then
      tag="planned"
    else
      tag="active"
    fi

    local label="$title"
    [ "${#label}" -gt 18 ] && label="${label:0:17}…"
    printf '  %-18s %s  %s\n' "$label" "$track" "$tag"
  done <<< "$rows"

  [ -n "$undated" ] && printf '  %-18s (no dates set)\n' "Undated:" && printf '    %s\n' "$undated"
  [ "$any_overdue" -eq 1 ] && echo "  * OVERDUE = Target is in the past and the epic is not marked Done."
}

# A repo whose work runs from a plan file (a "plan" key in .claude/roadmap.json) is drawn from that
# plan and its pull requests. Its Project holds the same phases, but only to the day.
render_from_plan() {
  [ -z "${ROADMAP_FIXTURE:-}" ] && have_jq || return 1
  local root; root="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)")"
  jq -e '.plan // empty' "$root/.claude/roadmap.json" >/dev/null 2>&1 || return 1
  python3 "$(dirname "${BASH_SOURCE[0]}")/roadmap-publish.py" show 2>"$ERRFILE" && return 0
  echo "  (roadmap: could not draw from the plan: $(tr '\n' ' ' < "$ERRFILE"))"
}

main() {
  render_from_plan && return 0
  local json; json=$(fetch_items)
  case "$json" in
    __NOGH__)      echo "  (roadmap: gh CLI not found — install GitHub CLI to wire the roadmap)" ;;
    __NOJQ__)      echo "  (roadmap: jq not found — install jq to render the roadmap)" ;;
    __SCOPE__)
      echo "  (roadmap: gh lacks the Projects scope. Grant it once, then bootstrap:)"
      echo "     gh auth refresh -s project --hostname github.com"
      echo "     bash \"$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/roadmap-init.sh\"" ;;
    __NOPROJECT__)
      echo "  (roadmap: no \"$TITLE\" GitHub Project yet. Bootstrap it:)"
      echo "     bash \"$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/roadmap-init.sh\"" ;;
    __GHERR__)     echo "  (roadmap: gh project query failed — $(tr '\n' ' ' < "$ERRFILE" 2>/dev/null))" ;;
    *)             render "$json" ;;
  esac
}

main
exit 0
