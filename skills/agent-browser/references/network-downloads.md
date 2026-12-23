# agent-browser — network, downloads, HAR

## Inspect traffic

```bash
agent-browser network requests
agent-browser network requests --type xhr,fetch
agent-browser network requests --method POST
agent-browser network requests --status 2xx
agent-browser network request <requestId>
```

## Block routes

```bash
agent-browser network route "**/api/*" --abort
```

## HAR capture

```bash
agent-browser network har start
agent-browser network har stop ./capture.har
```

## Downloads

Click-to-download:

```bash
agent-browser download @e ./file.pdf
```

Wait for any download:

```bash
agent-browser wait --download ./output.zip
```

Default download directory for the session:

```bash
agent-browser --download-path ./downloads open <url>
```
