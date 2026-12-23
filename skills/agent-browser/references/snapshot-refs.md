# agent-browser — snapshots, refs, iframes, diffing

## Ref rules

- Refs (`@e1`, `@e2`, …) come from the **latest** `snapshot` (or from `--annotate` screenshot legend).
- **Re-snapshot** after: navigation, form submit, modal open/close, or large dynamic DOM updates.
- Stale refs cause wrong clicks or timeouts.

## Typical verify loop

```bash
agent-browser snapshot -i
agent-browser click @e2
agent-browser diff snapshot    # vs previous snapshot in session
```

## Visual regression

```bash
agent-browser screenshot baseline.png
# ... changes ...
agent-browser diff screenshot --baseline baseline.png
```

`diff snapshot` uses `+`/`-` like a text diff. `diff screenshot` highlights changed pixels and may report mismatch %.

## Iframes

Snapshots often **inline** iframe content. Nested refs may be indented under an `[Iframe]` line.

```bash
agent-browser open https://example.com/checkout
agent-browser snapshot -i
agent-browser fill @e3 "4111111111111111"   # card field inside frame
agent-browser frame @e2                     # optional: scope to iframe
agent-browser snapshot -i
agent-browser frame main
```

## Compare two URLs

```bash
agent-browser diff url https://staging.example.com https://prod.example.com --screenshot
```

Add `--wait-until networkidle` or `--selector` when pages need extra stability or a focused region.
