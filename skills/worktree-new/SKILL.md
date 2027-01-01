---
name: worktree-new
description: "Create an isolated git worktree and branch for parallel work."
argument-hint: "<slug>"
disable-model-invocation: true
---

# New worktree

1. `git fetch origin`, then use the EnterWorktree tool, or
   `git worktree add <root>/<slug> -b <type>/<slug> origin/<default branch>`. If the branch name
   exists locally or on the remote, choose another.
2. Link the env file from the main checkout to where the framework reads it (in a monorepo, the app
   folder). Never copy its contents into the chat.
3. Install dependencies and run the build once, so later failures are yours.
4. Keep working in the new worktree. Report its path and branch.
