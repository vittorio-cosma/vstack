// The Vstack local gate — the single `npm run gate` entrypoint that stands in for
// server-side required checks (~/vstack/docs/architecture.md § "PR checks — local, free,
// terminal-run"). No paid GitHub features, nothing in Actions: the merging agent runs
// this on the PR's final tree and pastes the summary below into a PR comment as the
// merge's audit trail. `/merge` refuses to land a PR without a green gate record on the
// current head SHA — this script IS that required check.
//
// Order (fail-fast): the policy lints (cheap) → the build (the typecheck — for TS
// projects a test runner's esbuild does NOT typecheck, so the build is where type errors
// surface) → the test run. Stops at the first failing step; green means every step passed.
//
// Zero dependencies: a single Node script over `npm run <script>`, so package.json stays
// the one source of truth for what each step does. Run locally with `npm run gate`.
//
// ── Customise STEPS for your repo ──
// This template ships the three steps every project has. Add your project-specific policy
// lints BEFORE `build` (lints are cheap and should fail fast). Each entry is
// [npm-script-name, 'Human label']; the npm script must exist in package.json. Example
// from the reference project, for illustration — delete what you don't have:
//   ['lint:naming', 'Naming policy'],
//   ['lint:design', 'Design policy'],
//   ['lint:migrations', 'Migration policy'],
//   ['lint:import-fence', 'Import fence'],
//   ['lint:cron-methods', 'Cron methods'],
//   ['lint:route-names', 'Route names'],
//   ['lint:brand', 'Brand tokens'],

import { spawnSync, execFileSync } from 'node:child_process'
import { performance } from 'node:perf_hooks'

// [npm script, human label] — the build/test tail runs only after every lint is green.
const STEPS = [
  ['lint', 'ESLint'],
  // add project policy lints here (see header) ──┘
  ['build', 'build (typecheck)'],
  ['test', 'test run'],
]

const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm'

function tryGit(args) {
  try {
    return execFileSync('git', args, { encoding: 'utf8' }).trim()
  } catch {
    return '(unknown)'
  }
}

function runStep(script) {
  const started = performance.now()
  const res = spawnSync(npm, ['run', script], { stdio: 'inherit' })
  const ms = Math.round(performance.now() - started)
  return { ok: res.status === 0, ms }
}

const headSha = tryGit(['rev-parse', '--short', 'HEAD'])
const branch = tryGit(['rev-parse', '--abbrev-ref', 'HEAD'])
// A gate record is only a valid merge audit trail if it corresponds to a COMMITTED tree: the record
// stamps `branch @ sha`, but uncommitted edits to TRACKED files mean what ran is not what that SHA
// contains. Detect it and refuse a merge-valid green — the agent must commit (or stash) and re-run.
// `--untracked-files=no` on purpose: untracked scratch (plan dirs, local notes) is not part of any
// commit and does not make the SHA stale, so it must not perpetually flag the tree dirty. ('(unknown)'
// = git unavailable, already reflected in the SHA; don't also claim dirty.)
const porcelain = tryGit(['status', '--porcelain', '--untracked-files=no'])
const treeDirty = porcelain !== '' && porcelain !== '(unknown)'

const results = []
let failed = false
for (const [script, label] of STEPS) {
  if (failed) {
    results.push({ script, label, status: 'skip', ms: 0 })
    continue
  }
  console.log(`\n── gate: ${label} (npm run ${script}) ──`)
  const { ok, ms } = runStep(script)
  results.push({ script, label, status: ok ? 'pass' : 'fail', ms })
  if (!ok) failed = true
}

const icon = { pass: '✅', fail: '❌', skip: '—' }
const fmt = (ms) => (ms >= 1000 ? `${(ms / 1000).toFixed(1)}s` : `${ms}ms`)

// A green gate on a dirty tree is not merge-valid: all checks may pass, but the record's SHA does not
// describe what ran. Report the checks honestly AND withhold the merge-valid verdict.
const mergeValid = !failed && !treeDirty && headSha !== '(unknown)'

// The gate record — copy this block into a PR comment as the merge's audit trail.
const lines = []
lines.push('### Vstack local gate')
lines.push(`\`${branch}\` @ \`${headSha}\` — ${mergeValid ? '✅ PASS' : '❌ NOT MERGE-VALID'}`)
if (treeDirty) lines.push('> ⚠️ **Dirty working tree** — uncommitted changes mean this record does not match a committed tree. Commit (or stash) and re-run before using it as a merge audit trail.')
lines.push('')
lines.push('| Step | Result | Time |')
lines.push('| --- | --- | --- |')
for (const r of results) {
  lines.push(`| ${r.label} (\`${r.script}\`) | ${icon[r.status]} ${r.status} | ${r.status === 'skip' ? '—' : fmt(r.ms)} |`)
}
const record = lines.join('\n')

console.log(`\n${record}\n`)

if (failed) {
  const firstFail = results.find((r) => r.status === 'fail')
  console.error(`gate: FAILED at "${firstFail.label}" — fix it and re-run \`npm run gate\`. Do not merge without a green record.`)
  process.exit(1)
}
if (treeDirty) {
  console.error('gate: all checks passed, but the working tree is DIRTY — this record is not a merge-valid audit trail. Commit (or stash) your changes and re-run `npm run gate`.')
  process.exit(1)
}
console.log('gate: all steps passed. Paste the record above into the PR as the merge audit trail.')
