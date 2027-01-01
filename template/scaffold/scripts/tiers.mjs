// Merge tier of a change, from .claude/tiers.json. Read by gate.mjs and by `vstack merge`.
// Highest matching tier wins; a file no glob matches is T1. Migrations are always T2, and
// so is a change to the gate itself, because a PR is checked by its own copy of it.
import { execFileSync } from 'node:child_process'

const ORDER = ['T0', 'T1', 'T2']
const ALWAYS = { T2: ['supabase/migrations/**', 'scripts/gate.mjs', 'scripts/tiers.mjs', '.claude/tiers.json'] }
/** For a repo with no tier map at all. */
export const DEFAULTS = {
  T2: ['**/migrations/**', '**/auth/**', '**/billing/**', '**/payments/**', '**/connectors/**', 'middleware.ts', 'proxy.ts'],
  T0: ['docs/**', '**/*.md', 'test/**', '**/__tests__/**', '**/*.test.*'],
}

export function matches(glob, file) {
  const g = glob.includes('/') ? glob : `**/${glob}`
  const re = g.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*\*\/|\*\*|\*|\?/g, (t) => ({ '**/': '(?:.*/)?', '**': '.*', '*': '[^/]*', '?': '[^/]' })[t])
  return new RegExp(`^${re}$`).test(file)
}

/** @returns {{ tier: 'T0'|'T1'|'T2', because: string[] }} the tier, and the files that set it */
export function classify(files, map) {
  const of = (file) => [...ORDER].reverse().find((t) => [...(map[t] ?? []), ...(ALWAYS[t] ?? [])].some((g) => matches(g, file))) ?? 'T1'
  const tiers = files.map((f) => [f, of(f)])
  const tier = ORDER.findLast((t) => tiers.some(([, x]) => x === t)) ?? 'T0'
  return { tier, because: tiers.filter(([, t]) => t === tier).map(([f]) => f) }
}

const git = (...args) => execFileSync('git', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 1 << 28 }).trim()
const mapAt = (ref) => {
  let text
  try { text = git('show', `${ref}:.claude/tiers.json`) } catch { return null }
  return JSON.parse(text)
}

const scriptsAt = (ref) => { try { return JSON.stringify(JSON.parse(git('show', `${ref}:package.json`)).scripts ?? {}) } catch { return '{}' } }

/** Tier of base...head. A change cannot lower its own tier: the map on the base counts too. */
export function tierOf(base, head) {
  const files = git('-c', 'core.quotePath=false', 'diff', '--name-only', '--no-renames', `${base}...${head}`).split('\n').filter(Boolean)
  const [onBase, onHead] = [mapAt(base), mapAt(head)]
  const results = [onBase ?? DEFAULTS, onHead].filter(Boolean).map((m) => classify(files, m))
  // package.json scripts are the gate; its dependencies are not.
  if (files.includes('package.json') && scriptsAt(git('merge-base', base, head)) !== scriptsAt(head)) results.push({ tier: 'T2', because: ['package.json (scripts)'] })
  return { ...results.sort((a, b) => ORDER.indexOf(b.tier) - ORDER.indexOf(a.tier))[0], mapped: !!(onBase || onHead), files }
}
