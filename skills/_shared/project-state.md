# Project state contract (Cursor + Claude Code)

**Hosts:** Agents in **Cursor** and **Claude Code** use the same repo-wide state ladder. Read this file before **`/sync`**, **`/update-state`**, **`/plan`** deferrals, or **`documentation-steward`** edits that touch WIP/backlog.

---

## State ladder (files)

| Tier | File | Role |
| :--- | :--- | :--- |
| **Active** | `master-state.md` §2–§4 (repo root; legacy fallback `docs/architecture/master-state.md`) | Shipped behaviour (§2), **current** sprint WIP (§3 Priority 1/2), dated decisions (§4) |
| **Deferred** | `TODOS.md` (repo root) | Multi-step backlog: How to apply / Blocked by / Priority — CEO-review option B lands here |
| **Milestones** | `docs/product/roadmap.md` | Programme-level only when a session changes roadmap |
| **History** | `TODOS-archive.md` | Completed or historical DONE blocks moved out of the active backlog |
| **Vision (non-repo)** | `~/.gstack/projects/.../ceo-plans/` | **`/plan-ceo-review`** output — **not** a substitute for §3 |

---

## `/sync` (read)

1. Skim **`master-state.md` §2** (what is working).
2. Read **§3** (current WIP) and recent **§4** bullets.
3. Scan **`TODOS.md`** only when the user asks for “backlog” or §3 points at a deferred item.
4. When summarising §3, respect **`master-state` §3** *How to read §3* where the project has one.
5. Report: shipped highlights, §3 priorities, open git context; note “deferred detail in TODOS” when relevant.

---

## `/update-state` (write)

1. Move **completed** work from §3 → §2 (or trim §3 bullet); add user decisions to **§4** (dated).
2. **Never** paste long TODOS prose into §3 — one-line pointer only.
3. **TODOS lifecycle:** mark finished items `— DONE (YYYY-MM-DD)`; move historical DONE blocks to **`TODOS-archive.md`**; new deferrals → new `TODOS.md` section + optional §3/§4 pointer.
4. **No duplicate open items** across §3 and TODOS after closeout.
5. Reconcile plan **`### Doc delta`** paths (updated or “no change — reason”).
6. When Doc delta lists **>3 doc paths**, delegate **`documentation-steward`**; caller verifies steward edits.
7. **Commit target — docs ride in the PR.** Stage only the changed doc files (`docs: …`, never `git add -A`) and commit on the **current feature/integration branch** so they ship as part of the PR. **`/merge`** invokes **`/update-state`** on the PR branch **before** the merge for exactly this reason — the edits then land on **`main`** *through* the PR. Commit **directly on `main`** only when the user **explicitly authorized a direct-to-`main` land** (`/push to main`, “merge directly to main”); otherwise, if HEAD is `main`, open a `docs:` branch → PR or leave the edits staged — never direct-commit to `main` by default (e.g. example-saas **AGENTS.md**).
8. **Leave a baton, not a backlog.** Append next-session carry-forward notes to the per-branch baton file per **`~/skills/_shared/handoff-inbox.md`** (append-only → parallel-agent safe; `/sync` reads them, `/merge` clears them on an exact key). The baton is **ephemeral orientation**, **not** a state tier — durable WIP still goes to §3, durable deferrals to `TODOS.md`; a baton bullet **points** at those, never duplicates them (protects the "one backlog" rule).

---

## `/plan` and the CEO review

- **`/plan-ceo-review`** (global skill): when the user picks **“Defer to TODOS.md”**, add/update `TODOS.md` in the same session or hand off to **`/update-state`**.
- Accepted in-sprint scope stays in the plan and **`master-state` §3** as **short bullets** only.
- Bridge: **`CLAUDE.md`** Project state subsection; do not duplicate the full skill routing table here.

---

## documentation-steward boundary

- Steward may broaden architecture/runbook prose; follow TODOS rules above when deferring or closing CEO-review items.
- Do **not** duplicate **`master-state`** content if **`/update-state`** already ran in the same session.
- Caller always verifies steward output before ship.

---

## Host task lists

Use host-native task tracking (Cursor TodoWrite or Claude Code equivalent). Task list titles are **not** canonical state — **`master-state` §3** and **`TODOS.md`** are.
