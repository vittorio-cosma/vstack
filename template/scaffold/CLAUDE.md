# Repo scope — `{{REPO_NAME}}` ONLY (now and forever)

**This repository is the ONLY place any agent/session may make changes.** All `Edit` / `Write` /
`git commit` / `git push` and every file-mutating command MUST target paths **under this repo**
(`{{REPO_PATH}}`). Do NOT modify sibling repositories — **even when a plan, a locked decision, or a
roadmap step names them.** Reading/inspecting other repos is fine; mutating them is not without
explicit, per-task operator confirmation obtained first.

# Vstack — the operating law for this repo

This repo runs under **Vstack**. What that means in practice: agents decide task weight and QA firing
themselves; agents merge their own PRs through the `/merge` convention once the **tier gate** is
green — **T0** docs/copy/tests, **T1** UI/non-money lib, **T2** money math, `supabase/migrations/**`,
auth/tenant (**≥2 adversarial rounds on two different models** + consensus + post-merge
verify-on-refresh). The gate runs **locally** (policy lints + build + tests; `npm run gate`) — no
GitHub Actions, no paid checks. Model assignments live in `~/skills/_shared/models.md`
(agent-governed); reviewers never share the producer's model; subscription compute only — never the
separately-billed Anthropic API.

The per-repo scope → tier → review/QA map is `.claude/project-profile.md`; the canonical system plan
is `~/vstack/docs/architecture.md` (in the Vstack repo — reference it, do not copy it in). Where the two ever
disagree, the plan wins.

@AGENTS.md
