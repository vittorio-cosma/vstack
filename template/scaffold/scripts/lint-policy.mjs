// Project rules as checks. An agent hears about a rule only when it breaks it, so when a review or
// a correction teaches a new rule, add it here (or to ESLint, or to the types), not to CLAUDE.md.
// A justified exception: put `policy-ok: <reason>` in a comment on the line, or on the line above.
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { matches } from './tiers.mjs'

const UI = ['app', 'components', 'src'].flatMap((d) => [`${d}/**/*.tsx`, `${d}/**/*.jsx`])
const CODE = ['**/*.ts', '**/*.tsx', '**/*.js', '**/*.jsx', '**/*.mjs']

/** files: globs; bad: what a line must not contain; only: skip files whose text does not match; fix: what to do instead. */
export const RULES = [
  { name: 'color-token', files: UI, bad: /(?<!href=\{?)["'`:[(]#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})\b(?!-)|\s#(?!\d+\b)(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})\b(?!-)|\b(?:rgba?|hsla?)\(\s*\d/i, fix: 'use a color token, not a literal color' },
  { name: 'color-class', files: UI, fix: 'use a class for a token (e.g. text-muted-foreground), not a palette class',
    bad: /\b(?:bg|text|border|ring|fill|stroke|from|via|to|divide|outline|shadow)-(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b/ },
  { name: 'next-image', files: UI, bad: /<img\s/, fix: 'use next/image' },
  { name: 'public-secret', files: [...CODE, '.env*'], bad: /\bNEXT_PUBLIC_\w*(?:SECRET|SERVICE_ROLE|PRIVATE_KEY|PASSWORD)\w*/, fix: 'NEXT_PUBLIC_ values are sent to every browser; keep this one on the server' },
  { name: 'client-secret', files: CODE, only: /^\s*['"]use client['"]/, bad: /process\.env\.(?!NEXT_PUBLIC_|NODE_ENV\b)\w+/, fix: 'client components cannot read server env vars; read it on the server' },
  { name: 'committed-secret', files: ['**'], fix: 'remove it, move it to .env.local, and rotate it',
    bad: /\b(?:sk-ant-[\w-]{20,}|sk_live_\w{16,}|whsec_[\w+/]{20,}|sbp_[0-9a-f]{20,}|sb_secret_[\w-]{20,}|gh[pousr]_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[\w-]{20,})|-----BEGIN [A-Z ]*PRIVATE KEY-----/ },
]
const NOT_CODE = /\.(png|jpe?g|gif|webp|avif|ico|pdf|woff2?|ttf|otf|mp4|zip)$|(^|\/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock)$/

/** @returns {string[]} "file:line: message (rule)" for each broken rule */
export function lintText(file, text) {
  const out = []
  const lines = text.split('\n')
  for (const r of RULES) {
    if (!r.files.some((g) => matches(g, file)) || (r.only && !r.only.test(text))) continue
    lines.forEach((line, i) => {
      if (r.bad.test(line) && !/policy-ok: \S/.test(line + (lines[i - 1] ?? ''))) out.push(`${file}:${i + 1}: ${r.fix} (${r.name})`)
    })
  }
  return out
}

/** Migrations: unique versions, no edits once on main, and row level security on every new public table. */
export function lintMigrations(files, all, changedOnMain) {
  const out = changedOnMain.map((f) => `${f}: already on main, so it may have run in production; add a new migration instead (migration-frozen)`)
  const seen = new Map()
  for (const f of files) {
    const version = f.split('/').at(-1).split('_')[0]
    if (seen.has(version)) out.push(`${f}: same version as ${seen.get(version)}; renumber the one that is not on main (migration-version)`)
    seen.set(version, f)
  }
  const sql = Object.entries(all).map(([f, text]) => [f, text.replace(/--(?!.*policy-ok).*$/gm, '')])
  const secured = sql.map(([, text]) => text).join('\n')
  for (const [f, text] of sql) {
    for (const m of text.matchAll(/create\s+table\s+(?:if\s+not\s+exists\s+)?(?:"?public"?\.)?"?(\w+)"?\s*\((?!.*policy-ok: \S)/gi)) {
      const rls = new RegExp(`alter\\s+table\\s+(?:if\\s+exists\\s+)?(?:only\\s+)?(?:"?public"?\\.)?"?${m[1]}"?\\s+enable\\s+row\\s+level\\s+security`, 'i')
      if (!rls.test(secured)) out.push(`${f}: table ${m[1]} never enables row level security (migration-rls)`)
    }
  }
  return out
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const git = (...args) => execFileSync('git', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 1 << 28 }).split('\0').filter(Boolean)
  const read = (f) => { try { return readFileSync(f, 'utf8') } catch { return '' } } // deleted or a submodule
  const files = git('ls-files', '-z')
  const migrations = files.filter((f) => /^supabase\/migrations\/[^/]+\.sql$/.test(f))
  let edited = []
  try { edited = git('diff', '-z', '--name-only', '--diff-filter=MDR', '--no-renames', 'origin/main', '--', 'supabase/migrations') } catch { /* no remote yet */ }
  // A migration that main gained after this branch started is not an edit made here.
  try { const mine = new Set(git('diff', '-z', '--name-only', '--no-renames', execFileSync('git', ['merge-base', 'origin/main', 'HEAD'], { encoding: 'utf8' }).trim(), '--', 'supabase/migrations')); edited = edited.filter((f) => mine.has(f)) } catch { /* no remote yet */ }
  const problems = files.filter((f) => !NOT_CODE.test(f)).flatMap((f) => lintText(f, read(f)))
    .concat(lintMigrations(migrations, Object.fromEntries(migrations.map((f) => [f, read(f)])), edited))
  if (problems.length) {
    console.error(problems.join('\n'))
    process.exit(1)
  }
}
