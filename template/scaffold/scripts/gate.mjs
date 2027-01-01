// The local gate: `npm run gate`. It runs the steps below in order and stops at the first failure.
// `vstack merge` always runs it itself on the PR's head commit, so there is no paid CI.
// Add project checks before `build`, as [npm script, label]; cheap checks first.
import { execFileSync, spawnSync } from 'node:child_process'
import { tierOf } from './tiers.mjs'

const STEPS = [
  ['lint:policy', 'Project rules'],
  ['lint', 'Linter'],
  ['build', 'Build (this is the typecheck)'],
  ['test', 'Tests'],
]

const git = (...args) => { try { return execFileSync('git', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim() } catch { return null } }
// Untracked files can make a commit pass that is broken without them. Look before the build writes any.
const untracked = (git('ls-files', '-o', '--exclude-standard') ?? '').split('\n').filter(Boolean)
const results = []
for (const [script, label] of STEPS) {
  console.log(`\n── gate: ${label} (npm run ${script}) ──`)
  const started = Date.now()
  const { status } = spawnSync('npm', ['run', script], { stdio: 'inherit' })
  results.push({ script, label, ok: status === 0, s: ((Date.now() - started) / 1000).toFixed(1) })
  if (status !== 0) break
}

const sha = git('rev-parse', 'HEAD')
// Edits to tracked files mean that what ran is not what the commit contains.
const dirty = git('status', '--porcelain', '--untracked-files=no') !== ''
const failed = results.find((r) => !r.ok)
const pass = !failed && !dirty && !untracked.length && sha !== null
let tier = null
try { tier = tierOf('origin/main', 'HEAD').tier } catch { /* no remote yet */ }

console.log(`
### Vstack local gate
\`${git('branch', '--show-current') || 'detached'}\` @ \`${sha}\`${tier ? ` (${tier})` : ''}: ${pass ? 'PASS' : 'FAIL'}

| Step | Result | Time |
| --- | --- | --- |
${results.map((r) => `| ${r.label} (\`${r.script}\`) | ${r.ok ? 'pass' : 'FAIL'} | ${r.s}s |`).join('\n')}
`)
if (failed) console.error(`gate: "${failed.label}" failed. Fix it, commit, and run \`npm run gate\` again.`)
else if (dirty) console.error('gate: the checks pass, but tracked files have uncommitted changes, so this says nothing about the commit. Commit them and run it again.')
else if (untracked.length) console.error(`gate: the checks pass, but the commit may be broken without these untracked files. Commit, ignore or move them, then run it again:\n${untracked.slice(0, 10).join('\n')}`)
process.exit(pass ? 0 : 1)
