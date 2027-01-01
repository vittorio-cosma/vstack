# `.claude/` — the per-repo Vstack wiring

| File | Role |
| --- | --- |
| `project-profile.md` | The scope → **tier** (T0/T1/T2) → review/QA map the orchestrator reads. **Customise the path tables** for this repo. |
| `settings.json` | The agent-merge-era permissions fence (force-push / `gh repo delete` / prod-deploy denied). Reusable as-is; extend per repo. |
| `worktrees/` | Per-agent epic checkouts (gitignored, own install). Created on demand; add `/.claude/worktrees/` to `.gitignore`. |

## The CCPM skill is global — not vendored here

Vstack's orchestration spine (the `ccpm` skill: PRD → epic → issues → parallel agents → shipped code)
is a **global** skill installed **once per machine**, as a symlink into the user skills dir:

```sh
ln -s ~/vstack/orchestrator/ccpm ~/.claude/skills/ccpm
```

It is deliberately **not** copied into each project, so it cannot drift from the `~/vstack` source of
truth. A new project on a machine that already has the link needs nothing. On a fresh machine, clone
`vittorio-cosma/vstack` to `~/vstack` and run `bash ~/vstack/install.sh` (it creates this link along with
the skill and agent links).

`/sync`, `/merge`, and the gate are the three touchpoints: `/sync` renders the roadmap and epic
status, `/merge` is the tier-gated landing pipeline, and `npm run gate` is the single local required
check. See `~/vstack/orchestrator/ccpm/SKILL.md`.

## Roadmap (optional)

A plan with several phases gets a gantt in the README and in `/sync`, drawn from the plan file and its
pull requests. `/implement` sets it up (`~/skills/_shared/phased-plan.md`); its local settings live in
`.claude/roadmap.json`, which is gitignored.
