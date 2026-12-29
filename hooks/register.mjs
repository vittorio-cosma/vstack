// register.mjs <settings.json> <guard.mjs>: add the guard hook to Claude Code's settings, once.
// Keeps every other setting, and saves the old file as settings.json.before-vstack-<time>.
import { copyFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs'

const [file, guard] = process.argv.slice(2)
const settings = JSON.parse((existsSync(file) && readFileSync(file, 'utf8').trim()) || '{}')
const command = `node "${guard}"`
let changed = false
settings.hooks ??= {}
for (const event of ['PreToolUse', 'PostToolUse']) {
  const entries = (settings.hooks[event] ??= [])
  if (entries.some((e) => e.hooks?.some((h) => h.command === command))) continue
  entries.push({ matcher: 'Bash', hooks: [{ type: 'command', command, timeout: 20 }] })
  changed = true
}
if (changed) {
  if (existsSync(file)) copyFileSync(file, `${file}.before-vstack-${Date.now()}`)
  writeFileSync(file, JSON.stringify(settings, null, 2) + '\n')
  console.log(`guard hook added to ${file}`)
}
