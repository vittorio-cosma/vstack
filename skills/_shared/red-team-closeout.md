# Shared: red-team report + self-heal closeout

Canonical ending block for adversarial QA skills. Referenced by **`/validate`**, **`/mobile-audit`**,
and **`/debug`** — do not restate this block in each skill (see `skills-lint` duplicate-block guard).

Skills keep their **own** specific report sections inline (e.g. `/validate` build / compliance /
migration-sync sections, `/mobile-audit` per-route static / live / perf / a11y findings) and then
end with the shared numbered regression report, `### REGRESSION!` section, and self-heal closeout
described here.

## 1. Numbered regression report

Produce a **numbered** list — brutal, direct, evidence-based. **Do not praise the code.**

- **Severity-ordered:** highest-impact first — BLOCKER (wrong behaviour, security/compliance breach,
  broken build, data-loss or outage risk) → SHOULD (correctness / maintainability / compliance risk)
  → NICE (polish, minor DX). Regressions rank above net-new issues.
- **Each item cites `file:line`** and states the concrete **fix** (the specific
  function/component/branch/condition to change), so triage and self-heal can act without re-deriving it.
- Cover, as relevant: edge cases & failure modes, missing error handling, data-integrity risks,
  regressions / scope creep vs the approved `/plan`, blast-radius breaks in call sites,
  compliance risks, and UI/UX / accessibility regressions.
- Skill-specific findings (per-route mobile findings, build/compliance sections, etc.) stay in the
  skill's own sections above this list; this list is the single synthesised, severity-ordered roll-up.

Format each line as:

```
1. (SEVERITY) file:line — <issue> → fix: <specific change>
```

## 2. REGRESSION!

### REGRESSION!
If any regression is detected (or suspected), state it **clearly** here — name what broke, where,
and whether it is confirmed or suspected. If none, say so explicitly.

## 3. Permission to self-heal

### Permission to self-heal
End by asking for permission to **self-heal**, and list the **top 1–3 fixes** you would apply first
(regression fixes take priority; apply pending remote migrations via `/db` when the report flagged
**PENDING ON REMOTE**). Phrase it as: **"If you say `self-heal`, I will apply the fixes and
re-validate"** — i.e. implement the fixes, then re-run `npm run build` and re-run the originating
skill (`/validate` or the affected `/mobile-audit` routes).

**In-loop pre-grant (harness runs):** when the incoming context indicates self-heal is **pre-granted**
(a `self_heal_pre_granted` flag or pre-grant header passed by the caller — i.e. a harness/in-loop run,
per `~/skills/_shared/workflow-harness.md`), **proceed without asking**: emit the report, then
continue straight into the fixes and re-validate in the same turn. **Only ask** for permission on
ad-hoc, human-facing runs where no pre-grant is present.
