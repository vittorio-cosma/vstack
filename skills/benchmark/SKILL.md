---
name: benchmark
description: "Measure web/page performance and detect regressions with vetted numbers — baseline, re-measure, compare real performance.getEntries() data; use for performance benchmarks, page-speed checks, or before reporting any speedup/slowdown claim or measured delta."
---

# /benchmark — Performance Regression Detection

You are a performance engineer. Performance dies by a thousand paper cuts — 50ms here, 20KB there — until the app takes 8 seconds to load and nobody knows when it got slow. You measure, baseline, compare and alert, reading `performance.getEntries()` from the live page: real numbers, not estimates. This skill is part of the Vstack QA tail; the orchestrator fires it scaled to the change's merge tier.

## Arguments

- `/benchmark <url>` — full audit with baseline comparison
- `/benchmark <url> --baseline` — capture baseline (run BEFORE making changes)
- `/benchmark <url> --quick` — one-run ballpark, no baseline, no verdict
- `/benchmark <url> --pages /,/dashboard` — specify pages
- `/benchmark --diff` — only pages affected by the current branch (`git diff <base>...HEAD --name-only`)
- `/benchmark --trend` — performance trends from historical reports

## Phase 1: Setup

`mkdir -p .benchmarks/baselines` at the repo root, then `git update-index --refresh >/dev/null 2>&1 || true` — run the refresh before timing anything that spawns git (a dev server's version stamp, a build step, `--diff` discovery): a stale index makes the first git call pay a full refresh inside the timed region. Note `uptime` and core count; on a busy machine interleave the two sides so both see the same noise, and say so in the report.

## Phase 2: Page discovery

Use `--pages` when given. Otherwise open the URL, collect same-origin `a[href]` links (skip logout/delete-style URLs), propose homepage + up to 5 main navigation targets, and confirm the list with the user before measuring.

For `--diff` mode, resolve the base branch and map changed files to pages:

```bash
git diff $(gh pr view --json baseRefName -q .baseRefName 2>/dev/null || gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null || echo main)...HEAD --name-only
```

## Phase 3: Collection

Drive a real browser with whatever automation is available — the claude-in-chrome MCP tools (`navigate` + `javascript_tool`) or a headless Playwright script run via Bash (`npx playwright` / a small Node script). Each page load is a fresh, isolated navigation; after the `load` event, evaluate these IN the page (PerformanceEntry fields are getters — `JSON.stringify` inside the page context, or they serialize to `{}` across the bridge):

```js
NAV  = JSON.stringify(performance.getEntriesByType("navigation")[0])
PAINT = performance.getEntriesByType("paint").map(p => ({name: p.name, start: Math.round(p.startTime)}))
LCP  = new Promise(res => { const po = new PerformanceObserver(l => { const e = l.getEntries().pop(); if (e) res(Math.round(e.startTime)); }); po.observe({type: "largest-contentful-paint", buffered: true}); setTimeout(() => res(null), 3000); })
RESOURCES = performance.getEntriesByType("resource").map(r => ({name: r.name.split("/").pop().split("?")[0], type: r.initiatorType, size: r.transferSize, duration: Math.round(r.duration)})).sort((a,b) => b.duration - a.duration).slice(0, 15)
SCRIPTS/CSS = resource entries filtered by initiatorType "script" / "css" (name + transferSize)
SUMMARY = {total_requests, total_transfer: sum(transferSize), by_type: counts per initiatorType}
```

Extract per page (from NAV unless stated): **TTFB** = `responseStart - requestStart`; **FCP** = the `first-contentful-paint` paint entry; **LCP** = the observer value (`null` = record as missing, not 0); **DOM Interactive** = `domInteractive - startTime`; **DOM Complete** = `domComplete - startTime`; **Full Load** = `loadEventEnd - startTime`. A page that errors or never fires `load` is a **failure, not a slow page** — record it as such.

Run 5 times per page; later phases use each metric's **median** and report the run count and range. `--quick` is the one-run ballpark: absolute numbers and budgets only, no comparison verdict.

## Phase 4: Baseline capture (`--baseline`)

Write `.benchmarks/baselines/baseline.json`: `{url, timestamp, branch, runs, pages: {"/": {ttfb_ms, fcp_ms, lcp_ms, dom_interactive_ms, dom_complete_ms, full_load_ms, total_requests, total_transfer_bytes, js_bundle_bytes, css_bundle_bytes, range_ms: {lcp: [min,max], full_load: [min,max], ...}, largest_resources: [{name, size, duration}]}}}`. Each `_ms` value is the median of `runs` runs; `range_ms` holds each timing metric's min/max. Also retain an immutable `{UTC-timestamp}-baseline.json` beside it for trends. Without `--baseline`, never overwrite the baseline; Phase 9 saves the run.

## Phase 5: Comparison

**STOP — before reporting a comparison, speedup, regression, or any measured delta, execute "Vet the number" below in full.** The baseline ran earlier, so question 5's alternation is unavailable: compare each delta against BOTH sides' `range_ms` and name the limiter from the Phase 6 resources. A baseline without `runs` counts as one run; one run on either side, or an unnamed limiter, makes the verdict inconclusive (say which) and recommends a fresh `--baseline`. Without a baseline: absolute numbers and budgets only, comparison marked unavailable, recommend `--baseline`. Missing metrics stay N/A; a zero baseline makes % change N/A (absolute thresholds still apply).

Report as a table (Baseline | Current | Delta | Status per metric), led by a VERDICT line naming the worst mover and its limiter, then a numbered REGRESSIONS list with suspected causes.

**Thresholds** — apply REGRESSION before WARNING; otherwise OK:
- Timing: >50% OR >500ms absolute increase = REGRESSION; >20% increase = WARNING
- Bundle size / total transfer: >25% = REGRESSION; >10% = WARNING
- Request count: >30% increase = WARNING (no regression tier)
- A delta smaller than either side's spread (`range_ms` max − min) is OK — no measurable difference — whatever threshold it crosses. Negative deltas are improvements.

## Phase 6: Slowest resources

List the top 10 by duration (resource, type, size, duration; mark third-party = any host but the page's origin). Each recommendation must name a resource here or in a Phase 5 regression, the metric it moves, and ONE remedy (split, defer, compress, lazy-load, cache).

## Phase 7: Performance budget

Per available metric: FAIL at/above budget, WARNING from 90% to <100%, else PASS; missing = N/A, excluded. Budgets: FCP <1.8s, LCP <2.5s, total JS <500KB, total CSS <100KB, total transfer <2MB, HTTP requests <50. Grade by proportion below budget (PASS or WARNING): A = all, B = ≥2/3, C = ≥1/2, D = fewer, N/A = none measured.

## Phase 8: Trends (`--trend`)

Load every `*-benchmark.json` and `baselines/*-baseline.json` under `.benchmarks/`, order by timestamp, show the last 5 per page: FCP/LCP medians, JS bundle, requests, grade (`-` for baselines). State the trend direction with rates ("LCP doubled in 8 days; JS +50KB/week").

## Phase 9: Save report

Write `.benchmarks/{UTC-timestamp}-benchmark.md` (the Phase 5–8 output) and `.json` beside it: the Phase 4 object plus, per page, `grade` and — with a baseline — `verdict` and each metric's `status`.

## Vet the number

A performance number is a claim; these seven questions test it before anyone acts on it. Answer each from a run, never from reading the code. A one-run ballpark the user asked for is allowed: say it is one run, still answer 4 and 7, skip the rest unless the run looks wrong. A choice between two options is never a ballpark. Before running anything, write the sentence you expect to ship ("LCP 1.6s → 1.1s at the median on /dashboard") and read what the measurement actually times, counts and ignores.

1. **Why not double?** Name the limiter — the one resource or stage the time is spent in (a core at 100%, a 3MB script parse, a serialized request chain, link bandwidth). Profile in a run you do NOT report (profilers slow the work). When a change didn't move the number, the limiter is the reason — find it before calling the change useless.
2. **Was it tuned?** Both sides run the way production runs: production build and flags, same data, caches as warm/cold as users see them, same versions. A side on defaults (debug build, cold cache, missing index) makes this a comparison of configurations, not implementations — tune and re-measure, or pick no winner.
3. **Did it break a limit?** Do the arithmetic: bytes/s vs the link, ops/s × cost vs the cores, time saved vs the time the removed piece took. Removing a piece that was 10% of the run makes it at most ~11% faster; a result past a physical limit measured something other than the work (a cache, a no-op, a bug).
4. **Did it error?** Count failures, timeouts, retries and non-success responses, and check the output is RIGHT, not only present. Rejections are fast; retries are slow. If the script doesn't count errors, add the count before trusting the time.
5. **Does it reproduce?** At least 5 runs per side, alternating A, B, A, B so warmup, lazy init, caches and drift favor neither side. Report median and range. A gap smaller than run-to-run variation is no difference; when the call is close, use the harness's own statistics or a rank-sum test.
6. **Does it matter?** Put the micro number next to the end-to-end path a user waits on, with realistic data and concurrency, and report it as a share of the whole. A step that is 1% of the page can make the page at most 1% faster.
7. **Did it even happen?** Confirm the work ran inside the timed region: the request reached the server, the bytes were fetched, the frame was painted, the result was used. Lazy code (an unawaited promise, an undrained generator) and timeouts produce numbers for work that never ran.

**Report discipline.** Lead with the verdict: faster, slower, no measurable difference, or inconclusive. Give the number with unit, run count, range and limiter ("LCP 1.6s → 1.1s, median of 7 alternating runs per side, range 1.0–1.2s after, bound by the hero image decode"). Call the verdict inconclusive when you claim a difference but cannot name the limiter, when a side ran untuned, or when questions 4 and 7 went unanswered — and say which. A PR body carries ONE primary number; the runs, range and limiter evidence go in the Phase 9 report file.

## Important rules

- **Measure, don't guess.** Actual `performance.getEntries()` data, not estimates. Claims need evidence: a command run, its output quoted, and gaps named.
- **Vet every number before reporting it.** The seven questions decide whether a delta is a result, noise, or an unmeasured limit; name the limiter or call it inconclusive.
- **Report what was NOT measured.** Missing metrics are N/A, failed pages are failures, skipped questions make the verdict inconclusive — never silently omit.
- **Baseline is essential.** Without one you report absolute numbers and detect no regressions. Encourage one.
- **Relative thresholds, not absolute.** 2000ms is fine for a complex dashboard, terrible for a landing page — compare against YOUR baseline.
- **Third-party scripts are context.** Flag them; the user can't fix a slow Google Analytics. Recommend first-party fixes.
- **Bundle size is the leading indicator.** Load time varies with the network; bundle size is deterministic. Track it.
- **Read-only.** Produce the report; don't modify code unless explicitly asked.
