# Wiring the gate into package.json

Merge this into `package.json`, with your own build, lint and test commands:

```json
{
  "scripts": {
    "gate": "node scripts/gate.mjs",
    "lint:policy": "node scripts/lint-policy.mjs",
    "lint": "eslint",
    "build": "next build",
    "test": "vitest run"
  }
}
```

- `scripts/gate.mjs` holds the steps, in order. Add project checks there.
- `scripts/lint-policy.mjs` holds the project's own rules, one table row each. New rules go there, not in `CLAUDE.md`.
- `.claude/tiers.json` maps paths to merge tiers. A path that matches nothing is T1; `supabase/migrations/**` is always T2.
