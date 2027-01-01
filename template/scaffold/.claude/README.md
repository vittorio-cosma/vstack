# `.claude/`

| File | Role |
| --- | --- |
| `tiers.json` | Which paths make a change T0, T1 or T2. Read by `npm run gate` and `vstack merge`. **Set the money paths for this repo.** |
| `project-profile.md` | Where this repo's docs, UI, checks and migrations are. |
| `settings.json` | Permissions that deny deleting the repo and production deploys. The guard hook handles force pushes. |
| `roadmap.json` | Local settings for the roadmap chart, written by `ccpm`'s `roadmap-init.sh`. Gitignored. |

The `ccpm` skill and the other Vstack skills are installed once per machine by
`bash ~/vstack/install.sh`, not copied into each project.
