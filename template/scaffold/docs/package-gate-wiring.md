# Wiring `npm run gate` into package.json

`scripts/gate.mjs` orchestrates `npm run <script>` steps — package.json stays the one source of truth
for what each step does. Merge this `scripts` block into your `package.json` (adapt `build`/`lint`/
`test` to your toolchain), then extend `scripts/gate.mjs`'s `STEPS` array with any project-specific
policy lints.

```jsonc
{
  "scripts": {
    "gate": "node scripts/gate.mjs",

    "lint": "eslint",                 // your linter
    "build": "next build",            // the typecheck — a test runner's esbuild does NOT typecheck
    "test": "vitest run",             // your test runner, non-watch

    // Project-specific policy lints (examples from the reference project — add yours and
    // register each in gate.mjs STEPS, before `build`):
    "lint:naming": "node .github/check-naming-policy.mjs",
    "lint:import-fence": "node .github/check-import-fence.mjs"
    // ...
  }
}
```

## Rules the gate encodes (do not weaken)

- **Fail-fast order:** cheap policy lints → build (typecheck) → tests. The first failure stops the run.
- **Dirty-tree guard:** a green gate on a tree with uncommitted *tracked* changes is **not**
  merge-valid — the record's SHA would not describe what ran. Commit or stash, then re-run. Untracked
  scratch (plan dirs, notes) is ignored on purpose.
- **The record is the audit trail:** `/merge` refuses to land a PR without a green gate record posted
  as a PR comment on the current head SHA. Paste the block the gate prints.
- **Local only:** no GitHub Actions, no paid checks. The merging agent runs the gate on the final tree.
