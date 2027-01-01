# Vstack

My personal development system for Claude Code: one orchestrator that turns "I want to build X"
into a plan, parallel isolated worker agents, cross-model review, and an agent-run merge through
a tiered local gate. Subscription compute only; no GitHub Actions, no paid checks.

**The full design is in [`docs/architecture.md`](docs/architecture.md).**

This is the setup I use myself, published as it is. It is opinionated and built around one
person's workflow, so expect to change things. Issues are welcome; support is not promised.

## Read this before you install

- **Agents merge their own pull requests.** There is no human approval step. What stands in for it
  is a local gate plus reviews by a different model, stricter for riskier paths. To
  approve merges yourself, list the repository under `userMergesOnly` in `~/.claude/vstack.json`:
  `{"userMergesOnly": ["owner/repo"]}`.
- **It applies to every Claude Code session on your machine.** The skills and agents are linked
  into `~/.claude/`, and a hook that blocks unsafe git commands is added to `~/.claude/settings.json`.
- **It uses a lot of your plan.** Parallel agents and repeated reviews add up. The system is
  written for a Claude subscription and tells agents never to use a separately billed API key.

- **`/push` applies database migrations.** In a project with pending Supabase migrations it runs
  `supabase db push` against whichever database is linked. Check the link first.

## What is in this repo

| Path | What it is |
| --- | --- |
| [`orchestrator/ccpm/`](orchestrator/ccpm/SKILL.md) | The orchestrator skill: PRD → epic → GitHub issues → parallel agents → the tiered landing pipeline, with one sub-orchestrator per track when several tasks run at once, plus the roadmap/gantt and status scripts. |
| [`skills/`](skills/INDEX.md) | The skill arsenal (`/plan`, `/implement`, `/review`, `/merge`, the design chain, the QA tail, …). |
| `skills/_shared/` | Contracts shared by the skills. [`models.md`](skills/_shared/models.md) is the live model policy. |
| `skills/agents/` | Subagent definitions, including the model-policy agent and the learning agent. |
| `hooks/`, `bin/vstack` | The hook that blocks unsafe git commands, and the `vstack merge`, `review` and `tier` commands. |
| [`evals/`](evals/README.md) | Test tasks that show whether the agent text helps. |
| `skills/bin/` | `skills-lint.sh` (the check for this repo), `install-agents.sh` and `usage-wakeup.py` (keeps background sessions working across usage limits). |
| [`template/`](template/README.md) | The scaffold for a new project that uses Vstack. |
| `install.sh` | Wires a machine to this checkout. |
| [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | Whose work is included, and under which licence. |

## Install on a machine

You need [Claude Code](https://claude.com/claude-code), `git`, the GitHub CLI (`gh`), Python 3 and
Node. It is developed on macOS and untested elsewhere.
Some skills need more: `agent-browser` (browser QA), `jq` (roadmap),
`pdftotext` and `tesseract` (`/cheatsheet-create`), the Supabase CLI (migrations).

```sh
git clone https://github.com/vittorio-cosma/vstack.git ~/vstack
bash ~/vstack/install.sh
```

`install.sh` only creates symlinks and never replaces a real file or a link of yours that
points elsewhere (it warns and skips): `~/skills` → `skills/`, one
link in `~/.claude/skills/` per skill named in `skills/global-skills.txt`, the orchestrator skill,
and the agents in `~/.claude/agents/`. The clone must live at `~/vstack` — skills and the template
refer to that path. To uninstall, delete those links and the clone.

### Keep working across usage limits (optional)

```sh
python3 ~/vstack/skills/bin/usage-wakeup.py install   # run it again after every update of the clone
```

When a background session is stopped by your plan's 5-hour or weekly limit, this wakes it after the reset so
it continues without you. If only one model is at its limit, the session continues on another. Agents are
warned before a limit so they save their work first, and sessions you mark `low` give way to the rest. Unlike
`install.sh`, it edits `~/.claude/settings.json` (four hooks and a wrapper around your statusline
command, with a backup beside the file) and adds a macOS timer in `~/Library/LaunchAgents/`. `uninstall` removes exactly what it added; run it
before deleting the clone. Details and limits: [`usage-pacer.md`](skills/_shared/usage-pacer.md).

### Your own private skills (optional)

Keep skills you do not want to publish in a second checkout at `~/vstack-private` (or set
`VSTACK_PRIVATE`), and `install.sh` links them too:

- `overlay-skills.txt` lists skill names, one per line, each found at `skills/<name>/`.
- `overlay-agents.txt` lists agent names, one per line, each found at `skills/agents/<name>.md`.

A private name that is already used by this repo is skipped with a warning.

## Start a project on Vstack

```sh
bash ~/vstack/template/bootstrap.sh <TARGET_DIR> <REPO_NAME>
```

A project keeps only its own specifics (its gate lints, `.claude/tiers.json` and
`.claude/project-profile.md`) and consumes everything else from here through the links above.

## Working on Vstack itself

- `~/skills` points into this checkout, so an edit here is live for every Claude Code session on
  the machine at once. Work in a worktree and land on `main`; keep `~/vstack` on `main`.
- Check before landing: `bash skills/bin/skills-lint.sh`, `bash -n` on any script touched, and
  `python3 skills/bin/test_usage_wakeup.py` if you changed the usage wake-up.
- Learned a rule? Add a check, not text. The pre-commit hook (`githooks/pre-commit`, turned on by
  `install.sh`) fails when any agent text exceeds its budget in `text-budget.json`.
- To expose a skill or agent globally, add its name to `skills/global-skills.txt` or
  `skills/global-agents.txt` and re-run `install.sh`.
- Model assignments change only in `skills/_shared/models.md`.

## Licence and credit

MIT, see [`LICENSE`](LICENSE). The orchestrator started from
[CCPM](https://github.com/automazeio/ccpm) by Ran Aroussi / Automaze, and several skills come from
[gstack](https://github.com/garrytan/gstack) by Garry Tan and other open-source projects. Those parts
keep their own licences: see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
