# agent-browser — command reference (condensed)

Global flags (examples): `--headed`, `--session <name>`, `--session-name`, `--profile`, `--state`, `--auto-connect`, `--cdp <port>`, `--config`, `--engine`, `--allow-file-access`, `--color-scheme dark`, `--download-path`, `-p ios` (mobile).

## Navigation

| Command | Notes |
|--------|--------|
| `open <url>` | goto / navigate aliases |
| `close` | Close browser / session |

## Snapshot

| Command | Notes |
|--------|--------|
| `snapshot -i` | Interactive elements + `@eN` refs |
| `snapshot -s "#sel"` | Scope to selector |
| `snapshot -i --json` | Machine-readable |

## Interaction (prefer refs from latest snapshot)

| Command | Notes |
|--------|--------|
| `click @e` | `--new-tab` opens in new tab |
| `fill @e "text"` | Clear then type |
| `type @e "text"` | Type without clear |
| `select @e "opt"` | Dropdown |
| `check @e` | Checkbox |
| `press Enter` | Key |
| `keyboard type "..."` | Focused element |
| `keyboard inserttext "..."` | No key events |
| `scroll down N` | Optional `--selector` for scrollable region |

## Read

| Command | Notes |
|--------|--------|
| `get text @e` | `--json` optional |
| `get text body` | Full body text |
| `get url` / `get title` | |
| `get cdp-url` | WebSocket URL |

## Wait

| Command | Notes |
|--------|--------|
| `wait @e` / `wait "#sel"` | Element present |
| `wait --load networkidle` | Network settled |
| `wait --url "**/path"` | URL glob |
| `wait N` | Ms |
| `wait --text "sub"` | Substring |
| `wait --fn "js"` | Until expression true |
| `wait "#sel" --state hidden` | Until gone |

## Downloads

```bash
agent-browser download @e ./file.pdf
agent-browser wait --download ./out.zip
agent-browser --download-path ./dl open <url>
```

## Network

```bash
agent-browser network requests
agent-browser network requests --type xhr,fetch
agent-browser network requests --method POST
agent-browser network requests --status 2xx
agent-browser network request <id>
agent-browser network route "**/api/*" --abort
agent-browser network har start
agent-browser network har stop ./out.har
```

## Viewport / device

```bash
agent-browser set viewport 1920 1080        # width height
agent-browser set viewport 1920 1080 2      # + devicePixelRatio
agent-browser set device "iPhone 14"
agent-browser set media dark                 # prefers-color-scheme
```

## Capture

```bash
agent-browser screenshot
agent-browser screenshot --full
agent-browser screenshot --annotate
agent-browser screenshot --screenshot-dir ./shots
agent-browser screenshot --screenshot-format jpeg --screenshot-quality 80
agent-browser pdf output.pdf
```

## Clipboard

`clipboard read`, `clipboard write "..."`, `clipboard copy`, `clipboard paste`

## Diff

```bash
agent-browser diff snapshot
agent-browser diff snapshot --baseline before.txt
agent-browser diff screenshot --baseline before.png
agent-browser diff url <u1> <u2> [--wait-until networkidle] [--selector "#main"]
```

## Frame / iframe

`frame @e` (iframe ref), `frame main` — snapshot scoped to iframe when needed. Many workflows: refs in nested frames work without switching (see snapshot-refs).

## eval

`eval 'expr'`, `eval --stdin`, `eval -b <base64>` — prefer stdin/base64 for complex JS.

## find (semantic)

`find text|label|role|placeholder|testid ...` + action (`click`, `fill`, etc.).

## batch

Pipe JSON array of argv arrays: `echo '[["open","https://..."],["snapshot","-i"]]' | agent-browser batch --json`  
`--bail` stops on first error.

## stream

`stream enable [--port]`, `stream status`, `stream disable`

## Local files

`agent-browser --allow-file-access open file:///path/to/file.pdf`

## iOS

`device list`, `-p ios --device "Name"`, `tap` (= click), `swipe up`, `screenshot`, `close`
