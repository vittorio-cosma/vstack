---
name: browse
description: "Headless browser QA: screenshots, user-flow dogfooding, and authenticated production/preview verification with console-error evidence. Use when asked to /browse, visually verify a deployed or local site, dogfood a flow, or live-check a UI change."
---

# Browse (headless browser QA / site verification)

## Purpose

Prove a site actually works by driving a real browser: QA screenshots, user-flow dogfooding
(nav → auth → key routes), and authenticated production/preview verification. Output is
**evidence** (screenshots + console errors + an explicit verified/not-verified list), never
"it probably works".

## Driver selection (in order)

1. **agent-browser CLI** — preferred. Check `which agent-browser` (installed at
   `/opt/homebrew/bin/agent-browser`); fall back to `npx agent-browser`. Full command
   reference: `~/skills/agent-browser/SKILL.md` — reuse it; this skill adds the QA discipline.
2. **Playwright headless** — fallback when agent-browser is missing/broken. Write a one-off
   Node script and run `node script.mjs` after `npm ls playwright || npx playwright --version`;
   if the chromium binary is missing, `npx playwright install chromium` once (binaries cache in
   `~/Library/Caches/ms-playwright/`).
3. **claude-in-chrome MCP tools** — only when a *visible* session in the user's own Chrome is
   appropriate (user wants to watch, or the flow needs their real logged-in session). Load the
   tools in ONE ToolSearch call, e.g.
   `select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__read_console_messages`.

## The one-Bash-call discipline (critical)

**Persistent daemons do NOT survive across Bash tool calls in this sandbox**, and keychain
cookie-import is blocked. Any flow that depends on accumulated browser state — login, cookies,
multi-step navigation — must run inside **ONE Bash call**: chain agent-browser commands with
`&&`, or run a single Playwright script that does the whole flow.

Pattern (login → verify → evidence, one call):

```bash
RUN=/tmp/browse-$(date +%Y%m%d-%H%M%S) && mkdir -p "$RUN" && cd /path/to/repo && \
set -a && source .env.local && set +a && \
agent-browser open "$BASE_URL/login" && \
agent-browser wait --load networkidle && \
agent-browser find label "Email" fill "$QA_EMAIL" && \
agent-browser find label "Password" fill "$QA_PASSWORD" && \
agent-browser find role button click --name "Sign in" && \
agent-browser wait 'a[href="/dashboard"]' && \
agent-browser screenshot "$RUN/01-post-login.png" && \
agent-browser console > "$RUN/console.log"; agent-browser errors > "$RUN/errors.log"; \
agent-browser close; echo "RUN=$RUN"
```

- Poll a **known post-login selector** (e.g. `a[href="/dashboard"]`) — never assume login
  succeeded from the redirect alone.
- Element refs (`@eN`) from `snapshot` can't cross calls either. Prefer stable CSS selectors or
  `find role|label|text` semantic locators, which need no prior snapshot. If you must discover
  selectors, do a throwaway discovery run first, then replay the whole flow in one call.
- Stateless checks (public page → screenshot) may be separate calls — each call re-opens fresh.

### Playwright fallback (same discipline — one script, one call)

```js
// /tmp/browse-verify.mjs — run with: node /tmp/browse-verify.mjs
import { chromium } from 'playwright';
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on('console', m => m.type() === 'error' && errors.push(m.text()));
page.on('pageerror', e => errors.push(String(e)));
await page.goto(process.env.BASE_URL + '/login');
await page.getByLabel('Email').fill(process.env.QA_EMAIL);
await page.getByLabel('Password').fill(process.env.QA_PASSWORD);
await page.getByRole('button', { name: 'Sign in' }).click();
await page.waitForSelector('a[href="/dashboard"]', { timeout: 20000 });
await page.screenshot({ path: process.env.RUN + '/01-post-login.png', fullPage: true });
console.log(JSON.stringify({ url: page.url(), consoleErrors: errors }, null, 2));
await browser.close();
```

## Credentials

- Read from the repo's **gitignored** env file only (`.env.local`, e.g. a QA test user). Never commit, echo, or paste
  credential values into output.
- No credentials available → mark auth-gated routes **NOT VERIFIED** and say so. Never guess
  passwords, never bypass auth.

## Flow probes (pick what the task needs)

- **Nav:** shell/sidebar links render and route; no dead links on primary nav.
- **Auth:** login succeeds via the post-login selector; a protected route redirects when logged out.
- **Key routes:** screenshot each route under test; assert its headline element/text is present
  (`agent-browser get text <sel>` / `wait --text "..."`), not just HTTP 200.
- **Responsive glance:** re-screenshot at mobile width — `agent-browser set viewport 375 812`
  then reload; flag horizontal overflow. (Deep mobile contract → `/mobile-audit`.)
- **Print/PDF** (board packs, reports): `agent-browser pdf "$RUN/report.pdf"` and eyeball fidelity.

## Evidence discipline

- One **run directory** per invocation: `/tmp/browse-<slug or timestamp>/`. Everything lands
  there: numbered screenshots (`01-…`, `02-…`), `console.log`, `errors.log`.
- **Zero-console-errors check** on every verified page: capture `console` + `errors`
  (agent-browser) or `console`/`pageerror` listeners (Playwright). Any error = finding, even if
  the page looks right.
- Read the screenshots yourself (Read tool) before claiming anything passed.

## Report format

End with:

- **Driver**: agent-browser | playwright | claude-in-chrome
- **Target**: base URL + routes exercised
- **Verified**: numbered list of what was actually proven (with screenshot path each)
- **Not verified**: what was skipped and why (no creds, route down, out of scope)
- **Console errors**: count + the errors themselves (or "0")
- **Findings**: severity-ordered issues, `route — issue — evidence path`

Never report a pass without a screenshot path and a console-error count behind it.
