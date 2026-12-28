# Skills

Global skills are listed in `global-skills.txt`, global agents in `global-agents.txt`; `install.sh`
links them. Shared contracts are in `_shared/`.

## Always listed

- `/ai-slop-review`: Find AI-sounding phrases in existing content and fix them one by one with the user. Use when asked to check or clean up copy for AI slop.
- `/ai-slop-write`: Write text that sounds human: posts, emails, articles, web copy, letters. Use when asked to write, draft or rewrite prose for people.
- `/autoplan`: Run the CEO, design, engineering and developer-experience reviews on a plan, then ask one final question. Use when the user runs /autoplan or wants a plan fully reviewed before coding.
- `/browse`: Open a local or deployed site in a headless browser: screenshots, user flows, console errors. Use to check a UI change or a live page.
- `/debug`: Find the root cause of a bug and return a fix list, without changing code. Use when the user runs /debug or asks why something fails. If they asked for the fix, use this to diagnose, then fix it.
- `/design-shotgun`: Explore visual directions for a new screen or page and build four prototypes to choose from.
- `/digital-marketer-growth`: Marketing strategy: positioning, funnels, conversion, SEO, paid and lifecycle. Advice only. Use for growth questions or a page's conversion goal.
- `/explain`: Rewrites the last reply or pasted text as a very short TL;DR in ISO 24495-1:2023 plain language, with the process flow and any decisions needed. Use when the user asks for a jargon-free recap, a plain-English summary, or to 'explain that simply' — typically right after a dense or technical answer. Read-only; changes no code.
- `/implement`: Build an approved plan: code, build, tests, review, local commit. Use when the user runs /implement or approves a /plan. Does not push.
- `/merge`: Land a pull request on main. Use when the user runs /merge or a PR is ready to land. Direct `gh pr merge` is blocked; this is the way in.
- `/office-hours`: Work out whether an idea is worth building: diagnosis, challenged premises, alternatives, one-page decision. Use for product direction, not code.
- `/plan`: Write an implementation plan and stop for approval. Use when the user runs /plan, asks for a plan or checklist, or a feature is big or risky enough to need agreement before code.
- `/push`: Publish the current branch as a PR: migrations, docs, push, open PR, review. Use when the user runs /push or work is ready for a PR. Never merges, except `/push to main`, which lands through /merge.
- `/qa`: Test a running site, API, CLI or job, and fix what breaks with a failing test first. Use when asked to find and fix bugs, or before landing a big feature.
- `/review`: Review a PR, branch or the current diff and report verified findings. Use when the user runs /review, before landing a PR, or when a merge needs a review recorded.
- `/study`: Explain how a part of the codebase works today, before planning a change. Use when the user runs /study or asks how a feature works. Read-only.
- `/sync`: Catch up on a project: roadmap, where work stopped, open TODOs, what is next. Use when the user asks 'where are we?', wants the roadmap, or resumes a project.
- `/update-state`: Update master-state.md, TODOS and affected docs to match what the branch ships, and commit them on that branch. Use when the user runs /update-state; /push and /merge run it first.
- `/worktree-cleanup`: Remove a merged worktree and its branch. Use when the user asks to clean up worktrees; `vstack merge` already does this for what it lands.

## Listed when a matching file is touched

- `/frontend-design`: Distinctive visual design for new or reshaped UI: direction, typography, no templated defaults.
- `/gsap-core`: GSAP animation: tweens, easing, stagger, responsive and reduced motion.
- `/gsap-scrolltrigger`: GSAP ScrollTrigger: scroll-linked animation, pinning, scrub.
- `/shadcn-ui`: Build UI with shadcn/ui components: install, variants, forms, tables, theming.
- `/ui-build`: Build an approved design as Next.js code, or as four HTML prototypes. Asks before generating.
- `/ui-review`: Add a screen or section to a product that already has a design system.
- `/ui-ux-pro-max`: Searchable design reference: styles, palettes, fonts, UX rules, charts, per stack.

## Typed by the user, or read by path from another skill

- `/agent-browser`: Drive a browser with the agent-browser CLI: navigate, fill forms, screenshot, scrape.
- `/benchmark`: Measure page performance and compare it with a baseline.
- `/bullet-proof`: Write a plan, attack it, and return the hardened version for approval.
- `/cheatsheet-create`: Turn Articles of Association and a Shareholders' Agreement into a plain-English Excel cheat sheet, with flags listed separately.
- `/compress-picture`: Compress an image for the web: WebP, 1200px, no metadata, good filename and alt text.
- `/handoff`: Save this conversation as a handoff document for the next session.
- `/mobile-audit`: Check the front end on a phone: code scan, live mobile pass, performance and accessibility, per route.
- `/plan-ceo-review`: Founder's review of a plan: is it the right thing, too big or too small, how can it fail.
- `/plan-code`: Plan a whole build before any code: a map of units in dependency order, then plans for one wave at a time.
- `/plan-design-review`: Designer's review of a plan with UI: rate each design dimension and fix the plan.
- `/plan-devex-review`: Review a plan for something developers install, call or debug.
- `/plan-eng-review`: Engineering review of a plan: scope, architecture, edge cases, tests, performance.
- `/self-heal`: Apply the top fixes from the last review or /validate report, then check again.
- `/skills-lint`: Check the Vstack skills for broken links, bad model pins and duplicated text.
- `/teams`: Run a task as an agent team whose members message each other.
- `/validate`: Attack the latest changes: build, regressions, callers, project checks, migrations. Report only.
- `/worktree-new`: Create an isolated git worktree and branch for parallel work.
