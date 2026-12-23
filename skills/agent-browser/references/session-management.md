# agent-browser — sessions, cleanup, concurrency

## Named sessions (avoid collisions)

```bash
agent-browser --session agent1 open https://site-a.com
agent-browser --session agent2 open https://site-b.com
agent-browser --session agent1 snapshot -i
agent-browser session list
agent-browser --session agent1 close
```

## Always close when finished

```bash
agent-browser close
agent-browser --session agent1 close
```

If a daemon leaked, `close` helps clean up before new work.

## Idle auto-shutdown (CI / ephemeral)

```bash
AGENT_BROWSER_IDLE_TIMEOUT_MS=60000 agent-browser open https://example.com
```

## Color scheme

```bash
agent-browser --color-scheme dark open https://example.com
# or
AGENT_BROWSER_COLOR_SCHEME=dark agent-browser open https://example.com
agent-browser set media dark   # persists in session
```

## Connect to existing Chrome

```bash
agent-browser --auto-connect open https://example.com
agent-browser --cdp 9222 snapshot
```

Auto-connect tries DevTools discovery and common ports.

## Headed / visual debug

```bash
agent-browser --headed open https://example.com
# or AGENT_BROWSER_HEADED=1
agent-browser highlight @e1
agent-browser inspect
agent-browser record start demo.webm
```

Extensions work in headed and headless per upstream behavior.
