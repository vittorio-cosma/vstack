// The scaffold's own checks: each rule is broken on purpose, next to a near-miss that must pass.
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { mkdtempSync, realpathSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { lintMigrations, lintText } from './scaffold/scripts/lint-policy.mjs'

const rules = (file, text) => lintText(file, text).map((l) => /\(([\w-]+)\)$/.exec(l)[1])
const UI = 'components/a.tsx'

test('colors', () => {
  for (const t of ['border: 1px solid #fff', '<p style={{ color: "#fff" }} />', 'className="bg-[#1a2b3c]"', 'color: rgb(1, 2, 3)', 'fill="#A1B2C3"']) assert.deepEqual(rules(UI, t), ['color-token'], t)
  for (const t of ['className="bg-zinc-900"', 'hover:text-red-500']) assert.deepEqual(rules(UI, t), ['color-class'], t)
  for (const t of ['className="bg-primary text-muted-foreground"', 'href="#add"', "href={'#face-to-face'}", 'issue #418 is fixed', 'var(--accent)', 'color: "#fff" // policy-ok: email client needs it']) assert.deepEqual(rules(UI, t), [], t)
  assert.deepEqual(rules('lib/theme.ts', 'const c = "#fff"'), [])
})

test('images and secrets', () => {
  assert.deepEqual(rules(UI, '<img src="a.png" />'), ['next-image'])
  assert.deepEqual(rules('lib/a.ts', 'process.env.NEXT_PUBLIC_SERVICE_ROLE_KEY'), ['public-secret'])
  assert.deepEqual(rules('lib/a.ts', '"use client"\nconst k = process.env.API_KEY'), ['client-secret'])
  assert.deepEqual(rules('lib/a.ts', '"use client"\nconst k = process.env.NEXT_PUBLIC_URL'), [])
  assert.deepEqual(rules('lib/a.ts', 'const k = process.env.API_KEY'), [])
  assert.deepEqual(rules('docs/a.md', `whsec_${'a'.repeat(30)}`), ['committed-secret'])
  assert.deepEqual(rules('docs/a.md', 'set whsec_... in .env.local'), [])
})

test('migrations', () => {
  const lint = (all, edited = []) => lintMigrations(Object.keys(all), all, edited).join('\n')
  const table = 'create table public.a (id int);'
  assert.match(lint({ 'm/1_a.sql': table }), /migration-rls/)
  assert.match(lint({ 'm/1_a.sql': `${table}\n-- alter table a enable row level security;` }), /migration-rls/)
  assert.equal(lint({ 'm/1_a.sql': table, 'm/2_b.sql': 'ALTER TABLE a ENABLE ROW LEVEL SECURITY;' }), '')
  assert.match(lint({ 'm/1_a.sql': '', 'm/1_b.sql': '' }), /migration-version/)
  assert.match(lint({ 'm/1_a.sql': '' }, ['m/1_a.sql']), /migration-frozen/)
})

test('a new project: the gate passes, then fails on a broken rule and on uncommitted edits', () => {
  const dir = join(realpathSync(mkdtempSync(join(tmpdir(), 'scaffold-'))), 'shop')
  const here = new URL('.', import.meta.url).pathname
  const sh = (cmd) => execFileSync('bash', ['-c', cmd], { cwd: dir, encoding: 'utf8', stdio: 'pipe' })
  const gate = () => { const r = spawnSync('npm', ['run', 'gate'], { cwd: dir, encoding: 'utf8' }); return [r.status, r.stdout + r.stderr] }
  execFileSync('bash', [join(here, 'bootstrap.sh'), dir], { encoding: 'utf8', stdio: 'pipe' })
  sh(`echo '{"type":"module","scripts":{"gate":"node scripts/gate.mjs","lint:policy":"node scripts/lint-policy.mjs","lint":"true","build":"true","test":"true"}}' > package.json
      git init -q -b main && git config user.name t && git config user.email t@example.com && git add . && git commit -qm init
      git init -q --bare -b main .git/o.git && git remote add origin .git/o.git && git push -q -u origin main`)
  const [code, out] = gate()
  assert.equal(code, 0, out)
  assert.match(out, new RegExp(`${sh('git rev-parse HEAD').trim()}.*: PASS`))
  sh('echo >> TODOS.md')
  assert.match(gate()[1], /uncommitted changes/)
  sh('git checkout -q TODOS.md && echo x > needed.js')
  assert.match(gate()[1], /untracked files[\s\S]*needed\.js/)
  sh('rm needed.js')
  sh(`git checkout -q TODOS.md && mkdir components && echo 'export const A = () => <p className="text-red-500" />' > components/a.tsx && git add components && git commit -qm a`)
  const [bad, why] = gate()
  assert.equal(bad, 1)
  assert.match(why, /components\/a.tsx:1: .*color-class/)
  assert.doesNotMatch(why, /: PASS/)
})
