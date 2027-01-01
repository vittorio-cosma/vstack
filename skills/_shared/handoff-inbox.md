# Notes for the next session

One file per project and branch, so parallel sessions never overwrite each other:

```bash
slug="$(basename "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")")"
notes="$HOME/.claude/handoffs/notes-$slug-$(git branch --show-current | tr '/' '-').md"
```

One line per note, written as the state you want, with the detail left in `master-state.md` or
`TODOS.md`:

```markdown
- 2026-01-31T10:00Z · P1 · [closes: #57] — Delete the temporary shim once #57 lands.
- 2026-01-31T10:00Z · P1 · [closes: todos:retry-queue] — Retry queue is half wired; see TODOS.md.
- 2026-01-31T10:00Z · watch — The status resolver shares the guard path; check callers.
```

- Append only, and only to your own branch's file. Each note has a `[closes: …]` key or is `watch`.
  Work with neither belongs in `TODOS.md`.
- `vstack merge` retires `[closes: #N]` when PR N lands. `/update-state` retires `state:` and
  `todos:` notes whose item it just closed. Retire means move the line to
  `~/.claude/handoffs/consumed/`, never delete it, and only on an exact key or the user's word.
