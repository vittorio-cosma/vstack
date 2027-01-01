# Project profile

`<repo>/.claude/project-profile.md` tells the generic skills what is specific to a project. Every
field is optional; without one, skills look at the repo and assume the usual (`main`, `README.md`,
`docs/`, `.claude/worktrees/`).

- **doc_paths**: which doc answers what: architecture, data model, product, design. Skills open only
  the ones a task touches.
- **code_paths**: where the UI, marketing site, server code and design tokens live.
- **compliance_checks**: commands `/validate` must run, and what each proves.
- **domain_reviewers**: extra review skills, and the paths that need them.
- **migration_paths**: the migrations folder and how they are released.
- **default_branch**, **integration_branch**, **worktree_root**: if not the usual.

Merge tiers are not here: they are in `.claude/tiers.json`, which the gate and `vstack merge` read.
