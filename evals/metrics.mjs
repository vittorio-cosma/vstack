#!/usr/bin/env node
// Read this machine's Claude Code transcripts and print the totals Vstack is judged on.
// Prints totals only: no project names, prompts or paths. Usage: node evals/metrics.mjs [--since YYYY-MM-DD]
import { readdirSync, readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

const i = process.argv.indexOf('--since')
const since = i < 0 ? '0000' : process.argv[i + 1]
const root = join(homedir(), '.claude/projects')
const quantile = (xs, q) => [...xs].sort((a, b) => a - b)[Math.min(xs.length - 1, Math.floor(xs.length * q))] ?? 0

const kinds = { main: { first: [], total: [], output: [] }, subagent: { first: [], total: [], output: [] } }
const gate = { passed: 0, failed: 0 }
const verdicts = { pass: 0, fail: 0 }
const loads = {}
let [from, to] = ['9999', '0000']

for (const name of readdirSync(root, { recursive: true })) {
  if (!name.endsWith('.jsonl') || /vstack-evals|private-tmp-e-/.test(name)) continue
  const kind = kinds[name.includes('subagents') ? 'subagent' : 'main']
  const usage = new Map() // message id -> usage; streaming repeats a message
  const calls = new Map() // tool-use id -> command
  for (const line of readFileSync(join(root, name), 'utf8').split('\n')) {
    if (!line) continue
    let d
    try { d = JSON.parse(line) } catch { continue }
    if (!d.timestamp || d.timestamp < since || !d.message) continue
    if (d.timestamp < from) from = d.timestamp
    if (d.timestamp > to) to = d.timestamp
    if (d.type === 'assistant' && d.message.usage && d.message.model !== '<synthetic>') usage.set(d.message.id, d.message.usage)
    if (!Array.isArray(d.message.content)) continue
    for (const c of d.message.content) {
      if (c.type === 'tool_use' && !calls.has(c.id)) {
        const cmd = c.name === 'Bash' ? String(c.input.command) : ''
        calls.set(c.id, cmd)
        if (c.name === 'Skill') loads[c.input.skill] = (loads[c.input.skill] ?? 0) + 1
        // A review verdict is posted as a PR comment that says it is a review round.
        if (/gh pr (comment|review)/.test(cmd) && /review|adversarial/i.test(cmd)) {
          const v = /(?:verdict|round\s*\d+|result)[^\n]{0,80}?\b(PASS|FAIL|BLOCK|SHIP|APPROVED?|REQUEST[_ ]CHANGES|SEND[- ]BACK|NEEDS[- ]FIX)/i.exec(cmd)
          if (v) verdicts[/PASS|SHIP|APPROVE/i.test(v[1]) ? 'pass' : 'fail']++
        }
      }
      if (c.type === 'tool_result' && /npm run gate|gate\.mjs/.test(calls.get(c.tool_use_id) ?? '')) {
        const text = JSON.stringify(c.content)
        if (/Vstack local gate/.test(text)) gate[/NOT MERGE-VALID/.test(text) ? 'failed' : 'passed']++
        calls.delete(c.tool_use_id)
      }
    }
  }
  if (!usage.size) continue
  const all = [...usage.values()]
  const input = (u) => u.input_tokens + (u.cache_creation_input_tokens ?? 0) + (u.cache_read_input_tokens ?? 0)
  kind.first.push(input(all[0]))
  kind.total.push(all.reduce((a, u) => a + input(u), 0))
  kind.output.push(all.reduce((a, u) => a + u.output_tokens, 0))
}

const rows = Object.entries(kinds).flatMap(([k, v]) => [
  [`${k}: sessions`, v.first.length, ''],
  [`${k}: first-turn context tokens`, quantile(v.first, 0.5), quantile(v.first, 0.9)],
  [`${k}: input tokens over the session`, quantile(v.total, 0.5), quantile(v.total, 0.9)],
  [`${k}: output tokens over the session`, quantile(v.output, 0.5), quantile(v.output, 0.9)],
])
console.log(`${from.slice(0, 10)} to ${to.slice(0, 10)}\n\n| measure | median | p90 |\n|---|---|---|`)
for (const r of rows) console.log(`| ${r.join(' | ')} |`)
console.log(`\nGate runs: ${gate.passed} passed, ${gate.failed} failed`)
console.log(`Review verdicts posted: ${verdicts.pass} pass, ${verdicts.fail} sent back`)
console.log(`Skill loads: ${Object.entries(loads).sort((a, b) => b[1] - a[1]).slice(0, 15).map(([k, n]) => `${k} ${n}`).join(', ')}`)
