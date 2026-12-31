# Vstack

My personal development system for Claude Code: one orchestrator that turns "I want to build X"
into a plan, parallel isolated worker agents, cross-model review, and an agent-run merge through
a tiered local gate. Subscription compute only; no GitHub Actions, no paid checks.

**The full design is in [`docs/architecture.md`](docs/architecture.md).**

This is the setup I use myself, published as it is. It is opinionated and built around one
person's workflow, so expect to change things. Issues are welcome; support is not promised.

## Read this before you install

- **Agents merge their own pull requests.** There is no human approval step. What stands in for it
  is a local gate plus reviews by a different model, stricter for riskier paths. If you want to
  approve merges yourself, change `skills/merge/SKILL.md` first.
- **It applies to every Claude Code session on your machine.** The skills and agents are linked
  into `~/.claude/`, so they show up in all your projects.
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

A project keeps only its own specifics (its gate lints and its scope → tier map in
`.claude/project-profile.md`) and consumes everything else from here through the links above.

Some skills mention `/compliance-check`, `/compliance-sandbox` and `/compliance-feedback`. Those are
placeholders for skills about your own domain; none is included. Commands under
`scripts/cursor-skills/` are optional helpers a project may provide; without them, use plain `git`
and `gh`.

## Working on Vstack itself

- `~/skills` points into this checkout, so an edit here is live for every Claude Code session on
  the machine at once. Work in a worktree and land on `main`; keep `~/vstack` on `main`.
- Check before landing: `bash skills/bin/skills-lint.sh`, `bash -n` on any script touched,
  and `python3 skills/bin/test_usage_wakeup.py` if you changed the usage wake-up.
  The lint resolves `~/skills/...` references against the installed tree, so a shared file added
  or removed only on a branch is checked properly once that branch is what `~/vstack` has
  checked out — re-run it on `main` after landing.
- To expose a skill globally, add its directory name to `skills/global-skills.txt` and re-run
  `install.sh`.
- Model assignments change only in `skills/_shared/models.md`, with a changelog entry.

## Licence and credit

MIT, see [`LICENSE`](LICENSE). The orchestrator started from
[CCPM](https://github.com/automazeio/ccpm) by Ran Aroussi / Automaze, and several skills come from
[gstack](https://github.com/garrytan/gstack) by Garry Tan and other open-source projects. Those parts
keep their own licences: see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
