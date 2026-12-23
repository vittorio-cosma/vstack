---
name: agent-browser
description: "Browser automation via agent-browser CLI (Chrome/CDP): navigate, screenshot, fill forms, scrape, test flows. Use when the user runs /agent-browser or explicitly needs agent-browser (not the /browse headless-QA skill)."
allowed-tools: Bash(npx agent-browser:*), Bash(agent-browser:*)
---

# Agent-browser (CLI)

## When to use

Use this skill for **real browser automation** with the **agent-browser** CLI (navigation, forms, screenshots, extraction, E2E-style checks). Prefer **`npx agent-browser`** when the CLI might not be globally installed.

For headless browser QA / dogfooding workflows, use **`/browse`** (self-contained skill — `~/skills/browse/SKILL.md`).

## Setup (once per machine)

- Install: `npm i -g agent-browser`, `brew install agent-browser`, or `cargo install agent-browser`
- Chrome: `agent-browser install` — update: `agent-browser upgrade`

## Core loop

1. **Navigate:** `agent-browser open <url>`
2. **Snapshot:** `agent-browser snapshot -i` → element refs `@e1`, `@e2`, …
3. **Interact:** `fill`, `click`, `select`, etc. using those refs
4. **Re-snapshot** after navigation or meaningful DOM changes (refs invalidate)

```bash
agent-browser open https://example.com/form
agent-browser snapshot -i
agent-browser fill @e1 "user@example.com"
agent-browser fill @e2 "password123"
agent-browser click @e3
agent-browser wait --load networkidle
agent-browser snapshot -i
```

## Chaining vs separate runs

- **Chain with `&&`** when the next step does not need parsed output from the previous step (daemon persists; efficient).

```bash
agent-browser open https://example.com && agent-browser wait --load networkidle && agent-browser snapshot -i
```

- **Separate invocations** when you must read output first (e.g. snapshot to discover refs, then act).

## Authentication (pick one)

| Approach | When |
|----------|------|
| `--auto-connect` + `state save` | Reuse cookies from user’s running Chrome |
| `--profile ~/.myapp` | Persistent profile directory |
| `--session-name myapp` | Auto-save/restore cookies + localStorage |
| `auth save` / `auth login` | Encrypted vault; good for named sites |
| `state save` / `state load` | Manual JSON state (keep out of git; delete when done) |

Set `AGENT_BROWSER_ENCRYPTION_KEY` for encryption at rest where supported. Details: [references/authentication.md](references/authentication.md).

## Essential commands (cheat sheet)

**Navigation:** `open <url>`, `close` (aliases: goto, navigate)

**Snapshot:** `snapshot -i` (interactive + refs), `snapshot -s "#selector"`, `--json` for parsing

**Interact:** `click @e`, `fill @e "text"`, `type @e "text"`, `select @e "option"`, `check @e`, `press Enter`, `keyboard type "..."`, `scroll down 500` (optional `--selector`)

**Read:** `get text @e`, `get text body`, `get url`, `get title`

**Wait:** `wait @e`, `wait --load networkidle`, `wait --url "**/path"`, `wait 2000`, `wait --text "..."`, `wait --fn "expression"`, `wait "#sel" --state hidden`

**Capture:** `screenshot`, `screenshot --full`, `screenshot --annotate`, `pdf out.pdf`

**Sessions:** `agent-browser --session <name> ...`, `session list`, `close` per session

**Dialogs (blocking):** `dialog status`, `dialog accept`, `dialog accept "input"`, `dialog dismiss`

**Parallel tabs / sessions:** `--session site1` / `--session site2` for isolation

**Connect existing Chrome:** `--auto-connect` or `--cdp 9222`

**Headed / debug:** `--headed`, `highlight @e`, `inspect`, `record start`, `profiler start/stop`

**iOS (macOS + Xcode + Appium):** `agent-browser -p ios --device "iPhone 16 Pro" open ...` — tap/swipe mirror desktop workflow

**Batch (known sequence, no mid-parse):** pipe JSON array of argv arrays to `agent-browser batch --json`

Full catalog and flags: [references/commands.md](references/commands.md).

## Ref lifecycle (critical)

Refs **invalidate** after navigation, submits, or heavy dynamic updates. Always **`snapshot -i` again** before using refs from an old snapshot.

## Annotated screenshots (vision-friendly)

`agent-browser screenshot --annotate` — numbered overlays map to `@eN`; useful for icon-only UI, canvas, or layout checks. Compare observations against **`~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md`** when asserting pass/fail on chrome, overflow, or token use (do not rely on screenshot alone for colour-token compliance).

## Semantic locators (no ref)

```bash
agent-browser find text "Sign In" click
agent-browser find label "Email" fill "user@test.com"
agent-browser find role button click --name "Submit"
```

## eval / JavaScript

Prefer **`eval --stdin`** or **`eval -b` (base64)** for non-trivial JS to avoid shell quoting bugs. Simple one-liners: `eval 'document.title'`.

## Security (opt-in, recommended for agents)

- `AGENT_BROWSER_CONTENT_BOUNDARIES=1` — wrap page output for LLM safety
- `AGENT_BROWSER_ALLOWED_DOMAINS` — comma-separated allowlist (include CDNs)
- `AGENT_BROWSER_ACTION_POLICY` — JSON policy file for action gating
- `AGENT_BROWSER_MAX_OUTPUT` — cap huge snapshots

## Timeouts & slow pages

Default timeout ~25s; override with `AGENT_BROWSER_DEFAULT_TIMEOUT` (ms). After `open`, often: `wait --load networkidle` before snapshot.

## Config

`agent-browser.json` in project root (merged with `~/.agent-browser/config.json`; env and CLI override). See upstream docs for full key list.

## Engine selection

`--engine chrome` (default) or `AGENT_BROWSER_ENGINE=lightpanda` — Lightpanda is faster but does not support `--extension`, `--profile`, `--state`, `--allow-file-access`.

## Streaming

`agent-browser stream enable` / `stream status` / `stream disable` for live WebSocket preview on a running session.

## More reference

- [references/snapshot-refs.md](references/snapshot-refs.md) — refs, iframes, diffing
- [references/session-management.md](references/session-management.md) — cleanup, idle timeout, concurrency
- [references/network-downloads.md](references/network-downloads.md) — HAR, routing, downloads
