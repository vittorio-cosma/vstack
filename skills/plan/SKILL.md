---
name: plan
description: "Write an implementation plan and stop for approval. Use when the user runs /plan, asks for a plan or checklist, or a feature is big or risky enough to need agreement before code."
argument-hint: "[feature description]"
---

# Plan

Write no product code until the user approves.

1. **Ground it.** Read the code you will change and who uses it. From the project's docs
   (`.claude/project-profile.md` lists them) open only those this task touches. Check
   `master-state.md` and `TODOS.md` for earlier decisions.
2. **Ask** only what the code and docs cannot answer and would change the plan. Offer options and a
   recommendation in plain language.
3. **Write the plan** to `.cursor/plans/<slug>.plan.md`:
   - **What I read**
   - **Doc delta**: each doc to change and the one-line fact that changes, or "none"
   - **PR strategy**: branch name and one PR, or an ordered stack
   - **Phases**, if there are two or more, or three or more PRs in a repo with a roadmap chart: in the
     format of `~/skills/_shared/phased-plan.md`. Say that approval also puts them on the roadmap.
   - **Constraints**: the few that shape this work
   - **Checklist**: ordered steps with exact files. Each slice ends in something observable: a
     test, a build or a page check. A bug fix starts with a failing test.
   - **In plain language**: what the user will get, the risks, what is left out
4. **Get it reviewed** by the lenses that fit. Read each from `~/skills/<name>/SKILL.md`. Always `/plan-eng-review`, last. Add
   `/plan-design-review` for UI, `/plan-ceo-review` for product direction, `/plan-devex-review` for
   tools developers use. For auth, migrations, money or AI features, first have a subagent attack
   the plan: what breaks, who else calls this, what is not verified. With three or more lenses, run
   them as parallel subagents. For a small, low-risk plan, one engineering pass is enough.
   For a new visual direction, use `/design-shotgun` before settling the UI steps.
5. **Stop.** Show the plan, what the reviews changed, and open decisions. Ask for approval, then
   `/implement`.
