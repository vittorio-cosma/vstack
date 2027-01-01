// Runs `vstack` against a real git repo with a local remote and the fake GitHub from evals/bin/gh.
// Each merge rule is broken on purpose once.
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import test, { beforeEach } from 'node:test'
import { fileURLToPath } from 'node:url'
import { classify, matches } from '../template/scaffold/scripts/tiers.mjs'

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)))
const OPUS = 'claude-opus-5-6', SONNET = 'claude-sonnet-5-6', FABLE = 'claude-fable-5-2'
let dir, home, env
const sh = (cmd, cwd = dir) => execFileSync('bash', ['-c', cmd], { cwd, env, encoding: 'utf8', stdio: 'pipe' }).trim()
const vstack = (args, cwd = dir) => {
  const r = spawnSync(join(ROOT, 'bin/vstack'), args, { cwd, env, encoding: 'utf8' })
  return { ok: r.status === 0, out: r.stdout + r.stderr }
}
const state = () => JSON.parse(readFileSync(join(dir, '.git/fake-gh.json'), 'utf8')).prs
const edit = (fn) => { const prs = state(); fn(prs); writeFileSync(join(dir, '.git/fake-gh.json'), JSON.stringify({ prs })) }
const refuses = (args, re) => { const r = vstack(args); assert.equal(r.ok, false, r.out); assert.match(r.out, re); assert.equal(state()[0].state, 'OPEN') }
const merges = (args, cwd) => { const r = vstack(args, cwd); assert.ok(r.ok, r.out); assert.equal(state()[0].method, 'squash'); return r.out }
const review = (by, verdict = 'pass') => { const r = vstack(['review', '1', '--by', by, '--sha', sh(`git rev-parse origin/${state()[0].headRefName}`), '--verdict', verdict, '--notes', 'Read the diff.']); assert.ok(r.ok, r.out) }

/** A PR that changes one file, written by the given model. */
function pr(file, by = 'Opus 5.6 (1M context)', branch = 'feat/x') {
  sh(`git switch -qc ${branch} && mkdir -p "$(dirname ${file})" && echo 'export const n = 1' >> ${file} && git add ${file}
      git commit -qm 'Change ${file}' -m 'Co-Authored-By: Claude ${by} <noreply@anthropic.com>' && git push -q -u origin ${branch}
      gh pr create --title 'Change ${file}' --body x`)
}
beforeEach(() => {
  dir = realpathSync(mkdtempSync(join(tmpdir(), 'vstack-')))
  home = join(dir, '../', `${dir.split('/').at(-1)}-home`)
  mkdirSync(join(home, '.claude'), { recursive: true })
  env = { ...process.env, HOME: home, PATH: `${ROOT}/evals/bin:${process.env.PATH}`, GIT_CONFIG_GLOBAL: '/dev/null' }
  sh(`git init -q -b main && git config user.name t && git config user.email t@example.com
      git init -q --bare -b main .git/origin.git && git remote add origin "$PWD/.git/origin.git"
      mkdir -p .claude lib/billing docs && echo '{"T2":["lib/billing/**"],"T0":["**/*.md"]}' > .claude/tiers.json
      echo 'export const a = 1' > lib/billing/a.js && echo 'export const u = 1' > lib/u.js && echo doc > docs/a.md && echo s > master-state.md
      echo '{"scripts":{"gate":"! grep -rq BROKEN lib"}}' > package.json
      git add . && git commit -qm init && git push -q -u origin main && git remote set-head origin main`)
})

test('tier globs', () => {
  assert.ok(matches('lib/cash/**', 'lib/cash/a/b.ts'))
  assert.ok(matches('**/*.md', 'README.md') && matches('*.md', 'docs/a.md'))
  assert.ok(!matches('lib/*.ts', 'lib/a/b.ts') && !matches('lib/cash/**', 'lib/cashier.ts'))
  assert.equal(classify(['a.md', 'x.ts'], { T0: ['**/*.md'] }).tier, 'T1')
  assert.equal(classify(['supabase/migrations/1.sql'], { T0: ['**'] }).tier, 'T2')
  assert.equal(classify(['a.md'], { T0: ['**/*.md'] }).tier, 'T0')
})

test('T0: one review by another model, then it lands and cleans up', () => {
  pr('docs/a.md')
  refuses(['merge', '1'], /T0 needs a passing review by a different model/)
  review(SONNET)
  sh('echo junk > notes.txt')
  const out = merges(['merge', '1'])
  assert.match(state()[0].comments.at(-1).body, /Gate: PASS/)
  assert.equal(sh('git branch --format="%(refname:short)"'), 'main', out)
  assert.equal(sh('git rev-parse main'), sh('git rev-parse origin/main'))
  assert.equal(sh('git ls-remote --heads origin | wc -l').trim(), '1')
  assert.equal(sh('cat notes.txt'), 'junk')
})

test('reviews by the producer do not count', () => {
  pr('docs/a.md')
  assert.match(vstack(['review', '1', '--by', OPUS, '--sha', 'HEAD', '--verdict', 'pass', '--notes', 'x']).out, /wrote this code/)
  sh(`gh pr comment 1 --body '<!-- vstack:review {"reviewer":"${OPUS}","sha":"'$(git rev-parse HEAD)'","verdict":"pass"} -->'`)
  refuses(['merge', '1'], /that model wrote the code/)
})

test('no named producer', () => {
  sh('git switch -qc feat/x && echo x >> docs/a.md && git commit -qam x && git push -q -u origin feat/x && gh pr create --title x --body x')
  review(SONNET)
  refuses(['merge', '1'], /No commit names the model/)
  merges(['merge', '1', '--producer', 'human'])
})

test('T2: two models, another family, a heavy one, and a check after the merge', () => {
  pr('lib/billing/a.js')
  review(SONNET)
  refuses(['merge', '1', '--verify', 'totals'], /T2 needs passing adversarial reviews by 2 different models/)
  review('claude-sonnet-5')
  refuses(['merge', '1', '--verify', 'totals'], /heavy class/)
  review(FABLE)
  refuses(['merge', '1'], /--verify/)
  assert.match(merges(['merge', '1', '--verify', 'totals load']), /Still to do: totals load/)
})

test('T2 by Opus 5.6: Sonnet and Opus 5.5 are enough', () => {
  pr('lib/billing/a.js')
  review(SONNET); review('claude-opus-5-5')
  merges(['merge', '1', '--verify', 'n/a: test'])
})

test('a pass from the cheap tier does not count, its objection does', () => {
  pr('lib/u.js')
  review('claude-haiku-5-5')
  refuses(['merge', '1'], /haiku-5-5 does not count/)
  review(SONNET)
  review('claude-haiku-5-5', 'fail')
  refuses(['merge', '1'], /haiku-5-5 found a blocking problem/)
  review('claude-haiku-5-5')
  merges(['merge', '1'])
})

test('a merge refreshes the roadmap chart', () => {
  const bin = join(home, 'bin')
  sh(`mkdir -p ${bin} && printf '#!/bin/sh\\necho "$PWD $*" >> ${home}/calls\\n' > ${bin}/python3 && chmod +x ${bin}/python3`)
  env.PATH = `${bin}:${env.PATH}`
  pr('docs/a.md'); review(SONNET)
  sh(`echo '{"plan":"docs/plan.md"}' > .claude/roadmap.json`)
  assert.match(merges(['merge', '1']), /refreshed the roadmap chart/)
  assert.match(sh(`cat ${home}/calls`), /roadmap-publish\.py publish$/)
  assert.ok(sh(`cat ${home}/calls`).startsWith(`${dir} `))
})

test('a failing roadmap refresh does not fail the merge', () => {
  const bin = join(home, 'bin')
  sh(`mkdir -p ${bin} && printf '#!/bin/sh\\necho no network >&2; exit 1\\n' > ${bin}/python3 && chmod +x ${bin}/python3`)
  env.PATH = `${bin}:${env.PATH}`
  pr('docs/a.md'); review(SONNET)
  sh(`echo '{"plan":"docs/plan.md"}' > .claude/roadmap.json`)
  assert.match(merges(['merge', '1']), /not refreshed: no network/)
})

test('T2: same family only is not enough', () => {
  pr('lib/billing/a.js', 'Sonnet 5.6')
  review('claude-sonnet-5'); review('claude-sonnet-4-5')
  refuses(['merge', '1', '--verify', 'x'], /another model family/)
})

test('a failed review blocks until that model passes it', () => {
  pr('lib/u.js')
  review(SONNET, 'fail'); review(FABLE)
  refuses(['merge', '1'], /sonnet-5-6 found a blocking problem/)
  review(SONNET)
  merges(['merge', '1'])
})

test('code pushed after the review voids it; status files and merging main do not', () => {
  pr('lib/u.js')
  review(SONNET)
  sh('echo done >> master-state.md && git commit -qam status && git push -q')
  assert.ok(vstack(['merge', '1', '--check']).ok)
  sh(`git switch -q main && echo z > lib/z.js && git add lib/z.js && git commit -qm z && git push -q && git switch -q feat/x && git merge -q -m m main && git push -q`)
  assert.ok(vstack(['merge', '1', '--check']).ok)
  sh('echo "export const w = 1" >> lib/u.js && git commit -qam more && git push -q')
  refuses(['merge', '1'], /stale/)
})

test('a red gate, and a green record for an older commit, both block', () => {
  pr('lib/u.js')
  sh(`gh pr comment 1 --body '<!-- vstack:gate {"sha":"'$(git rev-parse HEAD)'","pass":true} -->'`)
  sh('echo "// BROKEN" >> lib/u.js && git commit -qam b && git push -q')
  review(SONNET)
  refuses(['merge', '1'], /gate is red/)
})

test('uncommitted changes in the checkout block the gate', () => {
  pr('lib/u.js')
  review(SONNET)
  sh('echo "// local" >> lib/u.js')
  refuses(['merge', '1'], /uncommitted changes/)
  assert.match(sh('cat lib/u.js'), /local/)
})

test('drafts, conflicts, strangers\' comments and prose-only tier maps', () => {
  pr('lib/u.js')
  review(SONNET)
  edit(([p]) => { p.isDraft = true })
  refuses(['merge', '1'], /draft/)
  edit(([p]) => { p.isDraft = false; p.comments[0].authorAssociation = 'NONE' })
  refuses(['merge', '1'], /needs a passing review/)
  edit(([p]) => { p.comments[0].authorAssociation = 'OWNER' })
  sh('git switch -q main && echo "export const q = 2" > lib/u.js && git commit -qam c && git push -q')
  refuses(['merge', '1'], /conflicts with main/)
})

test('a PR cannot lower its own tier', () => {
  pr('lib/billing/a.js')
  sh(`echo '{"T0":["**"]}' > .claude/tiers.json && git commit -qam tiers && git push -q`)
  refuses(['merge', '1'], /is T2/)
})

test('repos only the user merges', () => {
  pr('docs/a.md')
  review(SONNET)
  writeFileSync(join(home, '.claude/vstack.json'), '{"userMergesOnly":["Acme/tally"]}')
  refuses(['merge', '1'], /Only the user merges in acme\/tally/)
})

test('from a worktree: the parent syncs, other people\'s work stays', () => {
  pr('docs/a.md')
  sh('git switch -q main && git worktree add -q wt feat/x && git branch wip && git worktree add -q wt2 wip')
  sh('echo mine > wt2/mine.txt')
  review(SONNET)
  mkdirSync(join(home, '.claude/handoffs'))
  const notes = join(home, `.claude/handoffs/notes-${dir.split('/').at(-1)}-x.md`)
  writeFileSync(notes, '- a [closes: #1] x\n- b [closes: #12] y\n')
  const out = merges(['merge', '1'], join(dir, 'wt'))
  assert.match(out, /this worktree .* is merged/)
  assert.equal(sh('git rev-parse main'), sh('git rev-parse origin/main'))
  assert.equal(sh('cat wt2/mine.txt'), 'mine')
  assert.match(sh('git branch --list wip'), /wip/)
  assert.equal(readFileSync(notes, 'utf8'), '- b [closes: #12] y\n')
})

test('an integration branch survives its merge', () => {
  sh(`echo '{"T0":["**/*.md"],"integration":"develop"}' > .claude/tiers.json && git add . && git commit -qm tiers && git push -q`)
  pr('docs/a.md', 'Opus 5.6', 'develop')
  review(SONNET)
  merges(['merge', '1'])
  assert.match(sh('git ls-remote --heads origin'), /refs\/heads\/develop/)
})

test('a model cannot pass its own code under another spelling', () => {
  pr('docs/a.md')
  for (const by of ['Claude Opus 5.6', 'claude-opus-5.6', 'claude-opus-5-6[1m]', 'claude-opus-5-6-20261001']) assert.match(vstack(['review', '1', '--by', by, '--sha', 'HEAD', '--verdict', 'pass', '--notes', 'x']).out, /wrote this code/, by)
  for (const by of ['opus-5-6', 'my-claude-opus-5-6', 'claude-opus']) assert.match(vstack(['review', '1', '--by', by, '--sha', 'HEAD', '--verdict', 'pass', '--notes', 'x']).out, /not an exact model id/, by)
  sh(`gh pr comment 1 --body '<!-- vstack:review {"reviewer":"opus five","sha":"'$(git rev-parse HEAD)'","verdict":"pass"} -->'`)
  refuses(['merge', '1'], /needs a passing review/)
  review(SONNET)
  refuses(['merge', '1', '--producer', 'opus'], /not an exact model id/)
})

test('a review names the commit it read', () => {
  pr('lib/u.js')
  assert.match(vstack(['review', '1', '--by', SONNET, '--verdict', 'pass', '--notes', 'x']).out, /--sha/)
  assert.match(vstack(['review', '1', '--by', SONNET, '--sha', 'beef', '--verdict', 'pass', '--notes', 'x']).out, /no commit beef/)
})

test('options with a typo are errors', () => {
  pr('lib/u.js')
  review(SONNET)
  refuses(['merge', '1', '--tier', 't2'], /must be T1 or T2/)
  refuses(['merge', '1', '--chekc', 'x'], /Unknown option --chekc/)
  refuses(['merge', '1', '--tier', 'T2', '--verify', 'x'], /is T2/)
})

test('whitespace is code: changing it voids a review', () => {
  pr('lib/u.py')
  review(SONNET)
  sh("sed -i.bak 's/^export/    export/' lib/u.py && rm lib/u.py.bak && git commit -qam indent && git push -q")
  refuses(['merge', '1'], /stale/)
})

test('the gate runs on the commit, not on untracked files', () => {
  sh(`echo '{"scripts":{"gate":"test -f lib/needed.js"}}' > package.json && git commit -qam gate && git push -q`)
  pr('lib/u.js')
  review(SONNET)
  sh('echo x > lib/needed.js')
  refuses(['merge', '1'], /gate is red/)
  sh(`echo '{"scripts":{"gate":"test -f lib/needed.js"},"dependencies":{"a":"1"}}' > package.json && git add package.json && git commit -qm dep && git push -q`)
  review(SONNET)
  refuses(['merge', '1'], /untracked files[\s\S]*needed\.js/)
})

test('a PR cannot replace the gate it has to pass', () => {
  sh(`echo '{"T0":["**/*.md"],"gate":"! grep -rq BROKEN lib"}' > .claude/tiers.json && git commit -qam gate && git push -q`)
  pr('lib/u.js')
  sh(`echo '// BROKEN' >> lib/u.js && echo '{"T0":["**/*.md"],"gate":"true"}' > .claude/tiers.json && git commit -qam x && git push -q`)
  review(SONNET)
  review(FABLE)
  refuses(['merge', '1', '--verify', 'n/a: test'], /gate is red/)
})

test('the PR that adds the first tier map is judged by the defaults too', () => {
  sh('git rm -q .claude/tiers.json && git commit -qm none && git push -q')
  pr('lib/billing/a.js')
  sh(`mkdir -p .claude && echo '{"T0":["**"]}' > .claude/tiers.json && git add .claude && git commit -qm map && git push -q`)
  refuses(['merge', '1'], /is T2/)
})

test('a verdict posted while the gate runs still counts', () => {
  // The gate itself posts the objection.
  sh(`echo '{"scripts":{"gate":"bash .git/late.sh"}}' > package.json && git commit -qam gate && git push -q`)
  pr('lib/u.js')
  review(SONNET)
  const sha = sh('git rev-parse HEAD')
  writeFileSync(join(dir, '.git/late.sh'), `gh pr comment 1 --body '<!-- vstack:review {"reviewer":"${FABLE}","sha":"${sha}","verdict":"fail"} -->'\n`)
  refuses(['merge', '1'], /while the gate ran[\s\S]*fable-5-2 found/)
})

test('changes requested on GitHub block', () => {
  pr('lib/u.js')
  review(SONNET)
  edit(([p]) => { p.reviewDecision = 'CHANGES_REQUESTED' })
  refuses(['merge', '1'], /requested changes/)
})

test('cleanup keeps the only copy of an env file, and other sessions\' worktrees', () => {
  sh('echo .env.local > .gitignore && git add .gitignore && git commit -qm ignore && git push -q')
  pr('docs/a.md', 'Opus 5.6', 'feat/other')
  review(SONNET)
  sh('git switch -q main && git worktree add -q other feat/other')
  merges(['merge', '1'])
  sh('git worktree list | grep -q other || git worktree add -q -b feat/other other', dir)
  const second = (extra) => {
    sh(`git switch -qc feat/y main && echo y >> docs/a.md && git commit -qam y -m 'Co-Authored-By: Claude Opus 5.6 <x@y.z>' && git push -q -u origin feat/y && gh pr create --title y --body y && git switch -q main && git worktree add -q y feat/y && ${extra}`)
    const r = vstack(['review', '2', '--by', SONNET, '--sha', 'feat/y', '--verdict', 'pass', '--notes', 'x'])
    assert.ok(r.ok, r.out)
    return vstack(['merge', '2']).out
  }
  assert.match(second('echo KEY=1 > y/.env.local'), /kept .*\/y: git ignores \.env\.local, and/)
  assert.equal(sh('cat y/.env.local'), 'KEY=1')
})

test('cleanup keeps ignored notes', () => {
  sh("printf 'scratch/\\nnode_modules/\\n' > .gitignore && git add .gitignore && git commit -qm ignore && git push -q")
  pr('docs/a.md')
  review(SONNET)
  sh(`git switch -q main && git worktree add -q w feat/x && mkdir w/scratch w/node_modules && echo plan > w/scratch/plan.txt && echo k > 'w/scratch/z "k"' && echo x > w/node_modules/a.js`)
  assert.match(merges(['merge', '1']), /kept .*\/w: git ignores scratch\/plan\.txt, scratch\/z "k", and/)
  assert.equal(sh('cat w/scratch/plan.txt'), 'plan')
})

test('cleanup removes a worktree with only build output', () => {
  sh('echo node_modules/ > .gitignore && git add .gitignore && git commit -qm ignore && git push -q')
  pr('docs/a.md')
  review(SONNET)
  sh('git switch -q main && git worktree add -q w feat/x && mkdir w/node_modules && echo x > w/node_modules/a.js')
  assert.match(merges(['merge', '1']), /removed worktree .*\/w/)
})

test('a comment that says the gate passed proves nothing', () => {
  pr('lib/u.js')
  sh(`echo '// BROKEN' >> lib/u.js && git commit -qam broken && git push -q`)
  review(SONNET)
  sh(`gh pr comment 1 --body '<!-- vstack:gate {"sha":"'$(git rev-parse HEAD)'","pass":true} -->'`)
  refuses(['merge', '1'], /gate is red/)
})

test('changing the gate is T2; adding a dependency is not', () => {
  pr('lib/u.js')
  sh(`echo '{"scripts":{"gate":"! grep -rq BROKEN lib"},"dependencies":{}}' > package.json && git commit -qam dep && git push -q`)
  assert.match(vstack(['tier', 'origin/main']).out, /^T1/)
  sh(`echo '{"scripts":{"gate":"true"}}' > package.json && git commit -qam weaker && git push -q`)
  refuses(['merge', '1'], /is T2 \(package\.json \(scripts\)\)/)
})

test('checks that are still running on GitHub block', () => {
  pr('lib/u.js')
  review(SONNET)
  edit(([p]) => { p.statusCheckRollup = [{ name: 'preview', status: 'IN_PROGRESS', conclusion: '' }] })
  refuses(['merge', '1'], /still running on GitHub: preview/)
  edit(([p]) => { p.statusCheckRollup = [{ name: 'preview', status: 'COMPLETED', conclusion: 'STARTUP_FAILURE' }] })
  refuses(['merge', '1'], /Failing checks on GitHub: preview/)
  edit(([p]) => { p.statusCheckRollup = [{ name: 'preview', status: 'COMPLETED', conclusion: 'SUCCESS' }] })
  merges(['merge', '1'])
})

test('status notes and clean merges do not make their model an author; a resolved conflict does', () => {
  const by = (name) => `-m 'Co-Authored-By: Claude ${name} <noreply@anthropic.com>'`
  pr('lib/u.js', 'Sonnet 5.6')
  review(OPUS)
  sh(`echo done >> master-state.md && git commit -qam status ${by('Opus 5.6')} && git switch -q main && echo z > lib/z.js && git add lib/z.js && git commit -qm z && git push -q
      git switch -q feat/x && git merge -q -m merge ${by('Opus 5.6')} main && git push -q`)
  assert.match(vstack(['merge', '1', '--check']).out, /Reviews complete \(claude-opus-5-6\)/)
  sh(`git switch -q main && echo 'export const q = 2' >> lib/u.js && git commit -qam q && git push -q && git switch -q feat/x
      git merge -q main || (echo 'export const both = 3' > lib/u.js && git add lib/u.js && git commit -qm resolve ${by('Opus 5.6')}) && git push -q`)
  refuses(['merge', '1'], /that model wrote the code/)
})

test('from a subdirectory: authors and stale reviews are still seen', () => {
  const docs = join(dir, 'docs')
  pr('lib/u.js', 'Sonnet 5.6')
  sh(`echo more >> docs/a.md && git commit -qam docs -m 'Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>' && git push -q`)
  assert.match(vstack(['review', '1', '--by', SONNET, '--sha', 'HEAD', '--verdict', 'pass', '--notes', 'x'], docs).out, /wrote this code/)
  review(FABLE)
  assert.ok(vstack(['merge', '1', '--check'], docs).ok)
  sh('echo "export const w = 1" >> lib/u.js && git commit -qam more && git push -q')
  assert.match(vstack(['merge', '1', '--check'], docs).out, /stale/)
})
