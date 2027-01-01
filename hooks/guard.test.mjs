// Each rule is broken on purpose, next to the near-misses that must stay silent.
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { mkdtempSync, readdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import test, { beforeEach } from 'node:test'
import { fileURLToPath } from 'node:url'
import { after, before, envKeysSet } from './guard.mjs'
import { parse } from './shell.mjs'

let dir
const sh = (cmd, cwd = dir) => execFileSync('bash', ['-c', cmd], { cwd, encoding: 'utf8', stdio: 'pipe' })
beforeEach(() => {
  dir = realpathSync(mkdtempSync(join(tmpdir(), 'guard-')))
  sh(`git init -q -b main && git config user.name t && git config user.email t@example.com
      echo a > a.js && echo a > a.md && git add . && git commit -qm init && git init -q --bare .git/o.git
      git remote add origin .git/o.git && git push -q origin main && git branch feat`)
})
const blocks = (cmd, re, cwd = dir) => assert.match(before(cmd, cwd) ?? '(silent)', re, cmd)
const silent = (cmd, cwd = dir) => assert.equal(before(cmd, cwd), null, cmd)

test('broad git add', () => {
  sh('echo b > b.js')
  for (const c of ['git add -A', 'git add .', 'git add --all', 'git add -Av', 'cd . && git add -- .', `git -C ${dir} add -A`, 'if true; then git add .; fi',
    'x=$(git add -A)', 'git status\ngit add .', '(git add .)', 'git add . > /dev/null 2>&1']) blocks(c, /by name[\s\S]*b\.js/)
  for (const c of ['git add b.js', 'git add -A src/', 'git add -n .', 'echo "git add -A"', 'git commit -m "never git add ."', 'grep -r "git add ." docs',
    "cat > x.md <<'EOF'\ngit add -A\nEOF", 'git log # git add .', 'git commit -m "$(cat <<\'EOF\'\nit\'s "fine"\ngit add .\nEOF\n)"',
    'cat <<\\EOF\ngit add .\nEOF', "echo $'don\\'t; git add .'"]) silent(c)
  silent('git init && git add .', mkdtempSync(join(tmpdir(), 'none-')))
})

test('code commits on main', () => {
  sh('echo b >> a.js && echo b >> a.md')
  for (const c of ['git add a.js && git commit -m x', 'git commit -am x', 'git commit -m x a.js', 'git checkout feat && git checkout main && git commit -am x']) blocks(c, /on `main`[\s\S]*a\.js/)
  for (const c of ['git add a.md && git commit -m x', 'git switch -c fix/x && git commit -am x', 'git checkout -b y && git add a.js && git commit -m x', 'git checkout feat && git commit -am x',
    'VSTACK_ALLOW_MAIN=1 git commit -am x']) silent(c)
  sh('git add a.js')
  blocks('git commit -m x', /on `main`/)
  sh('git switch -q feat')
  silent('git commit -m x')
})

test('changes made in the same command as the commit', () => {
  for (const c of ['echo x > c.js && git add c.js && git commit -m x', "cat > c.js <<'EOF'\nx\nEOF\ngit add c.js && git commit -m x", 'echo b >> a.js && git commit -am x',
    'echo b >> a.js && git add a.js && git commit -m x', 'git rm a.js && git commit -m x', 'git mv a.js b.js && git commit -m x']) blocks(c, /on `main`[\s\S]*\.js/)
  silent('echo x > c.md && git add c.md && git commit -m x')
  silent('echo x > /tmp/c.js && git commit -am x')
  sh('echo b >> a.js')
  blocks('git add -u && git commit -m x', /on `main`/)
})

test('commits that are not code on main', () => {
  sh('git push -q origin main:refs/heads/remote-only && git fetch -q && echo b >> a.js && echo b >> a.md && git add a.js')
  for (const c of ['git checkout remote-only && git commit -am x', 'git switch remote-only && git commit -am x', 'gh pr checkout 3 && git commit -am x', 'git commit -m docs a.md',
    'git commit -m a.js a.md']) silent(c)
  blocks('git commit -i -m docs a.md', /on `main`/)
})

test('directories and subshells', () => {
  const other = realpathSync(mkdtempSync(join(tmpdir(), 'guard-feat-')))
  sh(`git worktree add -q ${other}/wt feat && echo b >> ${other}/wt/a.js && echo b >> a.js`)
  for (const c of [`pushd ${other}/wt && git commit -am x`, `(cd ${other}/wt && git commit -am x)`, `cd ${other}/wt && git commit -am x`]) silent(c)
  for (const c of [`(cd ${other}/wt && ls); git commit -am x`, `pushd ${other}/wt; popd; git commit -am x`, `x=$(cd ${other}/wt && pwd); git commit -am x`]) blocks(c, /on `main`/)
})

test('no remote means no shared main', () => {
  sh('git remote remove origin && echo b >> a.js')
  silent('git commit -am x')
})

test('force pushes', () => {
  for (const c of ['git push --force', 'git push -f origin feat', 'git push -uf origin feat', 'git push origin +feat']) blocks(c.includes('feat') ? c : `git switch feat && ${c}`, /force-with-lease/)
  for (const c of ['git push --force-with-lease origin main', 'git push -f origin HEAD:main', 'git push origin --delete main', 'git push origin :main', 'git push --force']) blocks(c, /Never rewrite/)
  for (const c of ['git push', 'git push -u origin feat', 'git push --force-with-lease origin feat', 'git push origin --delete feat', 'git push --follow-tags origin feat']) silent(c)
})

test('code reaches main only through a PR', () => {
  sh('git switch -q feat && echo b >> a.js && git commit -qam code && git switch -qc notes main && echo b >> a.md && git commit -qam docs && git switch -q main')
  for (const c of ['git merge feat && git push origin main', 'git merge --ff-only feat && git push', 'git push origin feat:main', 'git push origin feat:refs/heads/main', 'git cherry-pick feat && git push',
    'git rebase feat && git push', 'git reset --hard feat && git push', 'git reset feat && git push', 'git reset --mixed feat && git push', 'git cherry-pick -x feat && git push', 'git cherry-pick -s feat && git push',
    'git cherry-pick main..feat && git push', 'git rebase feat main && git push', 'git rebase -x true feat main && git push', 'git merge -m feat feat && git push', 'git merge -s ort -m "x y" feat && git push', 'git switch feat && git push origin HEAD:main', 'git switch feat && git switch main && git merge feat && git push']) blocks(c, /code on `main`[\s\S]*a\.js/)
  for (const c of ['git merge notes && git push origin main', 'git push origin notes:main', 'git cherry-pick notes && git push', 'git push origin feat', 'git switch feat && git merge main && git push',
    'git merge feat && VSTACK_ALLOW_MAIN=1 git push', 'git push -n origin feat:main', 'git push origin main', 'git pull origin main && git push']) silent(c)
  for (const c of ['git merge -m "add notes" notes && git push', 'git reset a.js && git push', 'git rebase main feat && git push', 'git fetch && git merge origin/main && git push', 'git pull && git push', 'git merge v9 && git push origin feat']) silent(c)
  // A branch pushed from another clone, which this one has not fetched.
  sh('git clone -q .git/o.git .git/two && cd .git/two && git switch -qc feat2 && echo c > c.js && git add c.js && git -c user.name=t -c user.email=t@example.com commit -qm c && git push -q origin feat2')
  for (const c of ['git pull -q --no-rebase --no-edit origin feat2 && git push -q origin main', 'git fetch origin feat2 && git merge origin/feat2 && git push', 'git fetch origin feat2 && git merge FETCH_HEAD && git push', 'git fetch origin feat2 && git reset origin/feat2 && git push',
    'git merge origin/feat2 && git push', 'git fetch && git push origin origin/feat2:main']) blocks(c, /Push in a separate command/)
  sh('git switch -q --track -c wip origin/main && echo w >> a.js && git commit -qam w && git config push.default upstream')
  blocks('git push', /code on `main`/)
  sh('git config --unset push.default')
  silent('git push')
  sh('git switch -q main')
  sh('git merge -q feat && git switch -q notes && git config push.default matching')
  blocks('git push', /code on `main`/)
  sh('git config --unset push.default && git switch -q main')
  for (const c of ['git push', 'git push origin HEAD', 'git push --all', 'git push origin main feat']) blocks(c, /code on `main`/)
  silent('git push origin feat')
})

test('direct merges', () => {
  for (const c of ['gh pr merge 3 --squash', 'gh pr merge', 'cd x && gh pr merge 3 --merge --delete-branch', 'gh api -X PUT repos/a/b/pulls/3/merge', 'gh -R a/b pr merge 3', 'gh --repo a/b pr merge 3',
    'timeout 60 gh pr merge 3', 'bash -c "gh pr merge 3"', 'if gh pr merge 3; then echo ok; fi', '/opt/homebrew/bin/gh pr merge 3', 'echo $((1<<n))\ngh pr merge 3']) blocks(c, /vstack merge/)
  for (const c of ['gh pr view 3', 'gh pr merge --help', 'gh pr comment 3 --body "do not gh pr merge"', 'gh api repos/a/b/pulls/3', 'vstack merge 3']) silent(c)
})

test('remote env vars need a local copy', () => {
  assert.deepEqual(envKeysSet('printf x | vercel env add FOO production'), ['FOO'])
  assert.deepEqual(envKeysSet('npx vercel@latest env add FOO; gh secret set BAR --body x; supabase secrets set A=1 B=2'), ['FOO', 'BAR', 'A', 'B'])
  assert.deepEqual(envKeysSet('vercel env ls; vercel env pull; gh secret list; echo "vercel env add X"'), [])
  assert.deepEqual(envKeysSet('gh secret set --env production A; netlify env:set --context production B v; wrangler secret put --env staging C; gh secret set -R a/b D; vercel --token t env add E'), ['A', 'B', 'C', 'D', 'E'])
  assert.match(after('gh secret set BAR --body x', dir), /BAR/)
  writeFileSync(join(dir, '.env.local'), 'BAR=x\n')
  assert.equal(after('gh secret set BAR --body x', dir), null)
  sh('git worktree add -q wt feat')
  assert.equal(after('gh secret set BAR --body x', join(dir, 'wt')), null)
  assert.equal(after(`cd ${dir} && gh secret set BAR --body x`, tmpdir()), null)
})

test('as a hook: exit 2 with the reason, else silent; bad input never blocks', () => {
  const run = (input) => spawnSync('node', [join(dirname(fileURLToPath(import.meta.url)), 'guard.mjs')], { input, encoding: 'utf8' })
  const bad = run(JSON.stringify({ hook_event_name: 'PreToolUse', cwd: dir, tool_input: { command: 'git add -A' } }))
  assert.equal(bad.status, 2)
  assert.match(bad.stderr, /by name/)
  for (const input of [JSON.stringify({ cwd: dir, tool_input: { command: 'git status' } }), 'not json', '{}']) {
    const r = run(input)
    assert.deepEqual([r.status, r.stdout, r.stderr], [0, '', ''])
  }
})

test('parser survives odd input', () => {
  for (const s of ['"', "'", '$(', '`', '<<', '<<EOF', 'a "$(b "c")" d', '((', '))', 'a & b &', '']) parse(s)
  assert.deepEqual(parse('a 2>&1 | b --x="y z" >out').map((c) => c.argv), [['a'], ['b', '--x=y z']])
})

test('register: adds the hook once, keeps other settings, saves the old file', () => {
  const dir = mkdtempSync(join(tmpdir(), 'guard-reg-'))
  const file = join(dir, 'settings.json')
  const other = { matcher: 'Edit', hooks: [{ type: 'command', command: 'mine' }] }
  writeFileSync(file, JSON.stringify({ model: 'x', hooks: { PreToolUse: [other] } }))
  const run = () => execFileSync('node', [new URL('./register.mjs', import.meta.url).pathname, file, '/g/guard.mjs'], { encoding: 'utf8' })
  assert.match(run(), /added/)
  assert.equal(run(), '')
  const s = JSON.parse(readFileSync(file, 'utf8'))
  assert.equal(s.model, 'x')
  assert.deepEqual(s.hooks.PreToolUse[0], other)
  assert.equal(s.hooks.PreToolUse.length, 2)
  assert.equal(s.hooks.PostToolUse.length, 1)
  assert.equal(readdirSync(dir).filter((f) => f.includes('before-vstack')).length, 1)
  writeFileSync(file, '')
  assert.match(run(), /added/)
})
