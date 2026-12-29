# Sync — Push to GitHub & Track Progress

This phase covers pushing local epics/tasks to GitHub as issues, syncing progress as comments, and closing issues when work is done.

---

## Repository Safety Check

**Always run this before any GitHub write operation:**

```bash
remote_url=$(git remote get-url origin 2>/dev/null || echo "")
if [[ "$remote_url" == *"automazeio/ccpm"* ]]; then
  echo "❌ Cannot sync to the upstream CCPM repository."
  echo "Update remote: git remote set-url origin https://github.com/YOUR/REPO.git"
  exit 1
fi
REPO=$(echo "$remote_url" | sed 's|.*github.com[:/]||' | sed 's|\.git$||')
```

---

## Roadmap / gantt — one-time wiring

The orchestrator tracks live work as GitHub issues and reads epic **Start/Target** dates from a
GitHub **Project** to render the roadmap/gantt in the terminal — the operator never opens GitHub
to see where things stand (`~/vstack/docs/architecture.md` § "Tracking & roadmap"). Two one-time setup
steps, both run by the operator because each needs something an agent can't mint:

1. **Sub-issue hierarchy** (epics → tasks as real GitHub sub-issues). Install the extension once:
   ```bash
   gh extension install yahsan2/gh-sub-issue
   ```
   Epic sync auto-detects it (`gh extension list | grep yahsan2/gh-sub-issue`); without it, tasks
   are created as plain issues labelled `epic:<name>` and nothing breaks.

2. **Roadmap Project + date fields.** `gh project` needs the `project` OAuth scope (free on
   user/org accounts, but not in the default token). Grant it once, then bootstrap:
   ```bash
   gh auth refresh -s project --hostname github.com     # interactive, one-time
   bash references/scripts/roadmap-init.sh               # creates "Vstack Roadmap" + Start/Target
   ```
   `roadmap-init.sh` is idempotent and writes `.claude/roadmap.json` so the other steps find the
   project.

**Render it** any time via the operator `/sync` skill (the gantt opens the report), or directly:
```bash
bash references/scripts/roadmap.sh          # ROADMAP_FIXTURE=<file.json> renders offline/sample data
```
### Work that runs from a plan file instead of epics

Epics reach the Project through Epic Sync. Work driven by a plan in `docs/plans/` and slice PRs never
passes through it, so the Project stays empty. For such a repo, name the plan once:
```bash
ROADMAP_PLAN=docs/plans/<plan>.md bash references/scripts/roadmap-init.sh
python3 references/scripts/roadmap-publish.py publish    # first publish
```
Phases and slices come from the plan on the default branch, and times from the PRs that name a slice
(`slice 4.2`, `B3`), so nobody maintains dates. **PR titles must name their slice**, and no other: a merged
PR that names a slice counts as that slice. The plan format is
in the script's docstring. Add `"skip": ["A"]` to `.claude/roadmap.json` for phases without PRs.

Each publish updates one Project item per phase and a generated `roadmap` branch holding the chart and
a slice table. `main` gets no bot commits. Never edit or delete that branch. Show the chart in the README
(keep it on one line, or GitHub breaks the tag apart):
```html
<a href="https://github.com/OWNER/REPO/tree/roadmap"><picture><source media="(prefers-color-scheme: dark)" srcset="https://github.com/OWNER/REPO/raw/roadmap/gantt-dark.svg"><img alt="Roadmap gantt" src="https://github.com/OWNER/REPO/raw/roadmap/gantt-light.svg"></picture></a>
```
Two hooks in `~/.claude/settings.json` keep it current, once per machine. In repos without a plan they
only log a line, and they never block the PR command. The `grep` is needed because `if` also matches any
command it cannot fully parse, such as one containing `$(...)`:
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(gh pr create *)",
            "command": "grep -q 'gh pr create' || exit 0; python3 ~/vstack/orchestrator/ccpm/references/scripts/roadmap-publish.py publish >> ~/.claude/vstack-roadmap.log 2>&1 || true",
            "timeout": 120
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(gh pr merge *)",
            "command": "grep -q 'gh pr merge' || exit 0; python3 ~/vstack/orchestrator/ccpm/references/scripts/roadmap-publish.py publish >> ~/.claude/vstack-roadmap.log 2>&1 || true",
            "timeout": 120
          }
        ]
      }
    ]
  }
}
```
The refresh runs before the merge, so the PR being merged shows as in review until the next refresh.
PRs opened or merged on github.com, or from another repo with `-R`, do not trigger one; run `publish` by hand if that matters.

Every rendering path degrades cleanly — no scope, no project, or no dated epics each print a one-line
hint instead of an error.

---

## Epic Sync — Push Epic + Tasks to GitHub

**Trigger**: User wants to push a local epic and its tasks to GitHub as issues.

### Preflight
- Verify `.claude/epics/<name>/epic.md` exists.
- Verify numbered task files exist — if none: "❌ No tasks to sync. Decompose the epic first."

### Process

Strip frontmatter with this `awk` command. Do not use `sed '1,/^---$/d; 1,/^---$/d'`: on GNU sed it deletes the whole file and the issue is created with an empty body.

```bash
strip_frontmatter() { awk 'NR==1 && $0!="---" {fm=2} fm<2 && $0=="---" {fm++; next} fm>=2' "$1"; }
```

`gh issue create` has no `--json` flag. It prints the new issue URL, so take the number from the end of it.

**Step 1 — Create epic issue:**

```bash
body_file=$(mktemp)
strip_frontmatter .claude/epics/<name>/epic.md > "$body_file"
epic_url=$(gh issue create \
  --repo "$REPO" \
  --title "Epic: <name>" \
  --body-file "$body_file" \
  --label "epic,epic:<name>,feature")
epic_number=$(echo "$epic_url" | grep -oE '[0-9]+$')
rm -f "$body_file"
```

Write `github: $epic_url` into epic.md right away (see Step 4), so an interrupted sync does not create the epic twice.

**Step 1b — Enroll the epic on the roadmap (best-effort):**

The orchestrator renders the gantt from a GitHub Project (see `references/scripts/roadmap.sh`
and the `## Roadmap / gantt` note below). Add the new epic issue to that Project so it shows up
on the timeline. This is **best-effort** — if the Projects scope isn't granted or the Project
hasn't been bootstrapped yet, skip it silently; the epic sync must still succeed.

```bash
# Only if the roadmap is wired (scope granted + bootstrap run).
if [ -f .claude/roadmap.json ] && command -v jq >/dev/null 2>&1; then
  proj=$(jq -r '.project_number' .claude/roadmap.json)
  owner=$(jq -r '.owner' .claude/roadmap.json)
  gh project item-add "$proj" --owner "$owner" --url "$epic_url" >/dev/null 2>&1 \
    && echo "• Added epic to roadmap project #$proj" \
    || echo "• Roadmap enroll skipped (scope/project not ready) — run roadmap-init.sh later"
fi
```

Set the epic's **Start** and **Target** dates when they're known (from the PRD/epic planning).
`gh project item-edit` identifies the project and fields by **node id** (`PVTP_…`/`PVTF_…`) — there
is **no `--field`-by-name flag** (confirmed against gh 2.92.0). `roadmap-init.sh` caches those ids
in `.claude/roadmap.json`, so read them from there and resolve the epic's item id by its issue url:

```bash
cfg=.claude/roadmap.json
PID=$(jq -r .project_id "$cfg"); SFID=$(jq -r .start_field_id "$cfg"); TFID=$(jq -r .target_field_id "$cfg")
NUM=$(jq -r .project_number "$cfg"); OWN=$(jq -r .owner "$cfg")
ITEM=$(gh project item-list "$NUM" --owner "$OWN" --format json \
         | jq -r --arg u "$epic_url" '.items[] | select(.content.url==$u) | .id')
gh project item-edit --project-id "$PID" --id "$ITEM" --field-id "$SFID" --date <YYYY-MM-DD>
gh project item-edit --project-id "$PID" --id "$ITEM" --field-id "$TFID" --date <YYYY-MM-DD>
```

Undated epics still render — they're listed under "Undated" below the gantt rather than dropped.

**Step 2 — Create task issues:**

Skip any task file that already has a `github:` URL — it was synced before. This makes a re-run after an interruption safe.

Check if the `gh-sub-issue` extension is available:
```bash
use_subissues=false
if gh extension list | grep -q "yahsan2/gh-sub-issue"; then
  use_subissues=true
fi
```

For <5 tasks: create sequentially.
For ≥5 tasks: use parallel Task agents (3-4 tasks per batch). Each agent must use its own temp file (`mktemp`), never a shared path like `/tmp/task-body.md`.

Per task:
```bash
body_file=$(mktemp)
strip_frontmatter <task_file> > "$body_file"
task_url=$(gh issue create \
  --repo "$REPO" \
  --title "<task_name>" \
  --body-file "$body_file" \
  --label "task,epic:<name>")
task_number=$(echo "$task_url" | grep -oE '[0-9]+$')
rm -f "$body_file"

# Link the task to the epic as a sub-issue
if [ "$use_subissues" = true ]; then
  gh sub-issue add "$epic_number" "$task_number" --repo "$REPO"
fi
```

Right after each issue is created, write `github: $task_url` into that task file (see Step 4). Do not wait for the whole batch.

**Step 3 — Rename task files and update references:**

After all issues are created, rename `001.md` → `<issue_number>.md` and update all `depends_on`/`conflicts_with` arrays to use real issue numbers (not sequential numbers).

```bash
# Build old→new mapping, then for each task file:
perl -pi -e 's/\b001\b/<new_num_1>/g' <file>  # repeat for each mapping
mv 001.md <new_num>.md
```

**Step 4 — Update frontmatter:**
```bash
current_date=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
# Update github: and updated: fields in epic.md and each task file
github_url="https://github.com/$REPO/issues/<number>"
GH="$github_url" perl -pi -e 's/^github:.*/github: $ENV{GH}/' <file>
NOW="$current_date" perl -pi -e 's/^updated:.*/updated: $ENV{NOW}/' <file>
```

**Step 5 — Create worktree for the epic:**
```bash
git checkout main && git pull origin main
grep -qx "\.claude/worktrees/" .gitignore || echo ".claude/worktrees/" >> .gitignore
git worktree add .claude/worktrees/epic-<name> -b epic/<name>
```

**Step 6 — Create github-mapping.md:**

This is a generated index, so it has no frontmatter. `validate.sh` does not check it.
```markdown
# GitHub Issue Mapping
Epic: #<N> - https://github.com/<repo>/issues/<N>
Tasks:
- #<N>: <title> - https://github.com/<repo>/issues/<N>
Synced: <datetime>
```

**Output:**
```
✅ Synced epic <name> to GitHub
  Epic: #<N>
  Tasks: N sub-issues
  Worktree: .claude/worktrees/epic-<name>
  Next: "start working on issue <N>" or "start the <name> epic"
```

---

## Issue Sync — Post Progress to GitHub

**Trigger**: User wants to sync local development progress to a GitHub issue as a comment.

### Preflight
- Verify issue exists: `gh issue view <N> --json state`
- Check `.claude/epics/*/updates/<N>/` exists with a `progress.md` file.
- Check `last_sync` in progress.md — if synced <5 minutes ago, confirm before proceeding.

### Process

Gather updates from `.claude/epics/<epic>/updates/<N>/` (progress.md, notes.md, commits.md).

Format and post a comment:
```bash
gh issue comment <N> --body-file /tmp/update-comment.md
```

Comment format:
```markdown
## 🔄 Progress Update - <date>

### ✅ Completed Work
### 🔄 In Progress
### 📝 Technical Notes
### 📊 Acceptance Criteria Status
### 🚀 Next Steps
### ⚠️ Blockers

---
*Progress: N% | Synced at <timestamp>*
```

After posting: update `last_sync` in progress.md frontmatter, update `updated` in the task file.

Add sync marker to local files to prevent duplicate comments:
```markdown
<!-- SYNCED: <datetime> -->
```

---

## Closing an Issue

**Trigger**: User marks a task complete.

### Process

1. Find the local task file (`.claude/epics/*/<N>.md`).
2. Update frontmatter: `status: closed`, `updated: <now>`.
3. Post completion comment:
```bash
echo "✅ Task completed — all acceptance criteria met." | gh issue comment <N> --body-file -
gh issue close <N>
```
4. Check off the task in the epic issue body:
```bash
gh issue view <epic_N> --json body -q .body > /tmp/epic-body.md
perl -pi -e 's/- \[ \] #<N>\b/- [x] #<N>/' /tmp/epic-body.md
gh issue edit <epic_N> --body-file /tmp/epic-body.md
```
5. Recalculate and update epic progress: `progress = closed_tasks / total_tasks * 100`

---

## Merging an Epic — the Vstack landing pipeline

**Trigger**: A completed epic is ready to land on main.

Epics NEVER merge straight to main. They land through a PR + a tiered gate, and the **agent
merges once the gate is green** — no operator sign-off, no GitHub Actions, no paid checks.
All verification runs locally; the PR carries the audit trail.

### Preflight
- Verify worktree `.claude/worktrees/epic-<name>` exists.
- Check for uncommitted changes in the worktree — block if dirty.
- Warn if any task issues are still open.

### Step 1 — Classify the merge tier from the diff

```bash
git diff --name-only main...epic/<name>
```

Take the HIGHEST tier any changed path matches. A repo profile (`.claude/project-profile.md`)
may extend these defaults with repo-specific money/sensitive paths:

| Tier | Paths | Required before merge |
|---|---|---|
| **T0** | docs, copy, tests only | gate green + 1 cross-model review |
| **T1** | UI, non-money lib code | gate green + 1 adversarial round on a different model |
| **T2** | money math (the paths the project profile marks T2, e.g. `lib/billing/**`; connectors), `supabase/migrations/**`, auth/tenant | gate green + **≥2 adversarial rounds on two different models** + cross-model consensus (both reviewers independently PASS; any blocking finding restarts the round after a fix) |

### Step 2 — Push the branch and open the PR

```bash
cd .claude/worktrees/epic-<name>
git push -u origin epic/<name>
gh pr create --title "Epic: <name>" --body-file <pr_body_file>
```

PR body: epic summary, task issue list (`Closes #<N>` per task), and the declared tier.

### Step 3 — Review rounds (cross-model)

A reviewer NEVER runs on the model that produced the code — read the live assignments from
`~/skills/_shared/models.md` each time. Reviews are adversarial (instructed to refute, not to
approve). Post every round's verdict as a PR review/comment naming the model used. A blocking
finding → fix in the worktree, push, restart the round. Repeat until the tier's requirement
is met.

### Step 4 — Run the local gate on the FINAL tree

After the last fix, on the final commit, inside the worktree:

```bash
npm run gate 2>/dev/null || {
  # Interim gate while the repo has no gate script: policy lints + production build + tests.
  # The production build IS the typecheck (vitest does not typecheck).
  npm run lint --if-present && npm run build && npm test
}
```

Pre-existing failures on main must be listed in the gate record, never silently absorbed as
"expected red".

### Step 5 — Post the gate record, then merge

Post a PR comment with: the tier, head SHA the gate ran on, gate output summary, and each
review round (model + verdict). That comment is the audit trail. Then:

```bash
gh pr merge <pr_number> --squash
```

Never merge with a red gate, unmet review rounds, or a gate run on a stale SHA.

### Step 6 — Post-merge

```bash
# T2 only: register verify-on-refresh — the first live data refresh after deploy must be
# checked against expected numbers; on mismatch the rollback is ONE revert of the squash commit.

# Cleanup
git checkout main && git pull origin main
git worktree remove .claude/worktrees/epic-<name>
git branch -d epic/<name>
git push origin --delete epic/<name>

# Archive
mkdir -p .claude/epics/archived/
mv .claude/epics/<name> .claude/epics/archived/

# Close the epic issue (task issues close via the PR's "Closes #N" lines)
epic_issue=$(grep 'github:' .claude/epics/archived/<name>/epic.md | grep -oE '[0-9]+$')
gh issue close $epic_issue -c "Epic landed via PR (squash) — gate record on the PR"
```

Update epic.md frontmatter: `status: completed`.

---

## Reporting a Bug Against a Completed Issue

**Trigger**: User finds a bug while testing a completed or in-progress issue — e.g. "found a bug in issue 42", "email validation is broken, came up while testing issue 42".

The workflow should stay automated: create a linked bug task without losing context from the original issue.

### Process

**Step 1 — Read the original issue for context:**
```bash
gh issue view <original_N> --json title,body,labels
```
Also read the local task file if it exists: `.claude/epics/*/<original_N>.md`

**Step 2 — Create a local bug task file:**

```markdown
---
name: Bug: <short description>
status: open
created: <run: date -u +"%Y-%m-%dT%H:%M:%SZ">
updated: <same>
github: (will be set on sync)
depends_on: []
parallel: false
conflicts_with: []
bug_for: <original_N>
---

# Bug: <short description>

## Context
Found while working on / testing issue #<original_N>: <original title>

## Description
<what's broken>

## Steps to Reproduce
<steps>

## Expected vs Actual
- Expected: 
- Actual: 

## Acceptance Criteria
- [ ] Bug is fixed
- [ ] Original issue #<original_N> behaviour is unaffected

## Effort Estimate
- Size: XS/S
```

Save to `.claude/epics/<same_epic_as_original>/bug-<original_N>-<slug>.md`

**Step 3 — Create a linked GitHub issue:**
```bash
bug_url=$(gh issue create \
  --repo "$REPO" \
  --title "Bug: <short description>" \
  --body-file "$body_file" \
  --label "bug,epic:<epic_name>")
bug_number=$(echo "$bug_url" | grep -oE '[0-9]+$')
```

`$body_file` is the bug task body without frontmatter (use `strip_frontmatter` and `mktemp` as in Epic Sync).

The issue body should open with `Fixes / follow-up to #<original_N>` so GitHub auto-links them.

**Step 4 — Update the local file** with the GitHub issue number and rename to `<new_N>.md`.

**Output:**
```
✅ Bug issue created: #<new_N> — "Bug: <short description>"
  Linked to: #<original_N>
  Epic: <epic_name>

Start fixing it: "start working on issue <new_N>"
```
