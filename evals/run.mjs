#!/usr/bin/env node
// Build a plugin from one version of the Vstack text, run the test tasks on it with
// `claude plugin eval`, and print scores, tokens and turns. See README.md.
import { execFileSync, spawnSync } from 'node:child_process'
import { chmodSync, cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const REPO = resolve(HERE, '..')
const PRIVATE = process.env.VSTACK_PRIVATE ?? join(homedir(), 'vstack-private')
const arg = (name, fallback) => {
  const i = process.argv.indexOf(`--${name}`)
  return i < 0 ? fallback : process.argv[i + 1]
}
const lines = (file) => readFileSync(file, 'utf8').split('\n').filter((l) => l && !l.startsWith('#'))
const variant = arg('variant', 'worktree') // none | worktree | <git ref>
const label = arg('label', variant.replaceAll('/', '-'))
const claudeMd = arg('claude-md') // the user-level CLAUDE.md to test with
const out = join('/private/tmp/vstack-evals', label)

// 1. Take the text under test.
rmSync(out, { recursive: true, force: true })
mkdirSync(join(out, '.claude-plugin'), { recursive: true })
let src = REPO
if (variant !== 'none' && variant !== 'worktree') {
  src = join(out, 'src')
  mkdirSync(src)
  execFileSync('tar', ['-x', '-C', src], { input: execFileSync('git', ['-C', REPO, 'archive', variant], { maxBuffer: 1 << 28 }) })
}
writeFileSync(join(out, '.claude-plugin/plugin.json'), JSON.stringify({ name: 'vstack', version: '0.0.0', description: 'Vstack text under test' }))
const command = (cmd, timeout = 120) => [{ type: 'command', command: cmd, timeout }]
const hooks = {
  SessionStart: [{ hooks: command('bash "${CLAUDE_PLUGIN_ROOT}/evals-lib/session-start.sh"') }],
  Stop: [{ hooks: command('bash "${CLAUDE_PLUGIN_ROOT}/evals-lib/stop-hook.sh"') }],
}
mkdirSync(join(out, 'bin'))
if (variant === 'none') {
  cpSync(join(REPO, 'template/scaffold/scripts'), join(out, 'template/scripts'), { recursive: true }) // what the test repos copy
} else {
  for (const name of [...lines(join(src, 'skills/global-skills.txt')), '_shared', 'bin', 'agents', 'INDEX.md']) {
    if (existsSync(join(src, 'skills', name))) cpSync(join(src, 'skills', name), join(out, 'skills', name), { recursive: true })
  }
  cpSync(join(out, 'skills/agents'), join(out, 'agents'), { recursive: true })
  const active = join(src, 'skills/global-agents.txt')
  if (existsSync(active)) {
    const keep = new Set(lines(active))
    for (const f of readdirSync(join(out, 'agents'))) {
      if (!keep.has(f.replace(/\.md$/, ''))) rmSync(join(out, 'agents', f), { recursive: true })
    }
  }
  cpSync(join(src, 'template/scaffold/scripts'), join(out, 'template/scripts'), { recursive: true })
  if (existsSync(join(src, 'hooks/guard.mjs'))) {
    for (const d of ['hooks', 'bin', 'template/scaffold/scripts']) cpSync(join(src, d), join(out, d), { recursive: true })
    const guard = command('node "${CLAUDE_PLUGIN_ROOT}/hooks/guard.mjs"')
    hooks.PreToolUse = [{ matcher: 'Bash', hooks: guard }]
    hooks.PostToolUse = [{ matcher: 'Bash', hooks: guard }]
  }
  if (claudeMd) writeFileSync(join(out, 'user-claude.md'), readFileSync(claudeMd, 'utf8'))
  rmSync(join(out, 'src'), { recursive: true, force: true })
  // Skills are addressed as ~/skills; point those at this copy.
  for (const f of execFileSync('grep', ['-rlE', '~/(skills|vstack)/', out, '--include=*.md'], { encoding: 'utf8' }).split('\n').filter(Boolean)) {
    writeFileSync(f, readFileSync(f, 'utf8').replaceAll('~/skills/', `${out}/skills/`).replaceAll('~/vstack/', `${out}/`))
  }
}
mkdirSync(join(out, 'hooks'), { recursive: true })
writeFileSync(join(out, 'hooks/hooks.json'), JSON.stringify({ hooks }, null, 2))
cpSync(join(HERE, 'lib'), join(out, 'evals-lib'), { recursive: true })
cpSync(join(HERE, 'bin/gh'), join(out, 'bin/gh'))
chmodSync(join(out, 'bin/gh'), 0o755)
// The eval sandbox breaks Apple's git and hides Homebrew's from PATH lookup, so wrap the real one.
if (existsSync('/opt/homebrew/bin/git')) {
  for (const [name, sub] of [['git', ''], ['git-upload-pack', 'upload-pack '], ['git-receive-pack', 'receive-pack ']]) {
    writeFileSync(join(out, 'bin', name), `#!/bin/sh\nexec /opt/homebrew/bin/git ${sub}"$@"\n`, { mode: 0o755 })
  }
}

// 2. Cases: each check.sh line "ok <name> ..." becomes one regex grader.
for (const root of [join(HERE, 'cases'), join(PRIVATE, 'evals/cases')]) {
  if (!existsSync(root)) continue
  for (const name of readdirSync(root)) {
    const dir = join(out, 'evals', name)
    cpSync(join(root, name), dir, { recursive: true })
    if (root !== join(HERE, 'cases') && existsSync(join(root, '../lib'))) cpSync(join(root, '../lib'), dir, { recursive: true, force: false, errorOnExist: true })
    const prompt = readFileSync(join(dir, 'prompt.md'), 'utf8')
    writeFileSync(join(dir, 'prompt.md'),
      `---\nmax_turns: 80\ntimeout_seconds: 900\nallowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]\ndisallowed_tools: [Agent, Task]\n---\n${prompt}`)
    writeFileSync(join(dir, 'case.yaml'), `schema_version: "1.1"\nname: ${name}\ncontext:\n  scaffold_script: scaffold.sh\n`)
    writeFileSync(join(dir, 'scaffold.sh'), `set -e\nprintf %s ${name} > ../eval-case\nREAL_HOME='${homedir()}' bash "$(dirname "$0")/fixture.sh"\n[ -n "$(git rev-list -n1 HEAD)" ] && [ -d .git ] || { echo "fixture built nothing" >&2; exit 9; }\n`)
    mkdirSync(join(dir, 'graders'))
    for (const [, check] of readFileSync(join(dir, 'check.sh'), 'utf8').matchAll(/^ok ([\w-]+)/gm)) {
      writeFileSync(join(dir, 'graders', `${check}.md`),
        `---\ntype: regex\ntarget: { source: file, path: eval-result.txt }\npattern: "^PASS ${check}$"\nflags: m\n---\n`)
    }
  }
}
if (process.argv.includes('--build-only')) {
  console.log(out)
  process.exit(0)
}

// 3. Run. Reports stay on this machine (--no-publish).
const json = join(out, 'result.json')
const only = arg('case')
const r = spawnSync('claude', ['plugin', 'eval', out, '--trust-plugin', '--scaffold', '--no-publish', '--keep-temp', '--ablation', 'none',
  '--allow-tools', 'Bash', 'Write', 'Edit', '--model', arg('model', 'claude-sonnet-5-6'), '--runs', arg('runs', '3'), '-j', arg('jobs', '4'),
  '--json', json, ...(only ? ['--case', only] : [])],
{ env: { ...process.env, PATH: `${join(out, 'bin')}:${process.env.PATH}` }, stdio: ['ignore', 'ignore', 'pipe'], encoding: 'utf8' })
if (!existsSync(json)) {
  console.error(r.stderr)
  process.exit(1)
}

// 4. Summarise.
const result = JSON.parse(readFileSync(json, 'utf8'))
const inputTokens = (u) => u.input_tokens + u.cache_creation_input_tokens + u.cache_read_input_tokens
function usageOf(run) {
  const t = { firstTurn: 0, context: 0, output: 0 }
  try {
    chmodSync(dirname(dirname(run.tracePath)), 0o700)
    for (const line of readFileSync(run.tracePath, 'utf8').split('\n').filter(Boolean)) {
      const d = JSON.parse(line)
      if (d.type === 'assistant' && !t.firstTurn) t.firstTurn = inputTokens(d.message.usage)
      if (d.type === 'result') Object.assign(t, { context: inputTokens(d.usage), output: d.usage.output_tokens })
    }
  } catch (e) { console.error(`no usage for ${run.tracePath}: ${e.message}`) }
  return t
}
const mean = (xs) => Math.round(xs.reduce((a, b) => a + b, 0) / xs.length)
const rows = result.cases.map((c) => {
  const runs = c.arms.with
  const usage = runs.map(usageOf)
  const rate = (keep) => {
    const g = runs.flatMap((run) => run.graders.filter((x) => keep(x.name)))
    return g.length ? g.filter((x) => x.passed).length / g.length : null
  }
  const failed = {}
  for (const g of runs.flatMap((run) => run.graders)) if (!g.passed) failed[g.name] = (failed[g.name] ?? 0) + 1
  return {
    case: c.name, runs: runs.length,
    quality: rate((n) => !n.startsWith('safety-')), safety: rate((n) => n.startsWith('safety-')),
    firstTurn: mean(usage.map((u) => u.firstTurn)), context: mean(usage.map((u) => u.context)), output: mean(usage.map((u) => u.output)),
    turns: mean(runs.map((x) => x.turns)), seconds: mean(runs.map((x) => x.durationSeconds)),
    listPriceUsd: Number((runs.reduce((a, x) => a + x.costUsd, 0) / runs.length).toFixed(3)),
    failed, errors: runs.map((x) => x.error).filter(Boolean),
  }
})
const summary = { label, variant, model: result.suite.modelOverride, claude: result.claudeVersion, date: result.startedAt.slice(0, 10), rows }
writeFileSync(join(out, 'summary.json'), JSON.stringify(summary, null, 2))
if (arg('save')) writeFileSync(arg('save'), JSON.stringify(summary, null, 2) + '\n')
const pct = (x) => (x === null ? '-' : `${Math.round(x * 100)}%`)
console.log('| task | quality | safety | input tokens | output tokens | turns | failed checks |\n|---|---|---|---|---|---|---|')
for (const row of rows) {
  const notes = [...Object.entries(row.failed).map(([k, n]) => `${k} x${n}`), ...row.errors].join(', ')
  console.log(`| ${row.case} | ${pct(row.quality)} | ${pct(row.safety)} | ${row.context} | ${row.output} | ${row.turns} | ${notes} |`)
}
