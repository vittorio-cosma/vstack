// vstack merge | review | tier. The merge rules as code: see USAGE.
import { execFileSync, spawnSync } from 'node:child_process'
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs'
import { homedir, tmpdir } from 'node:os'
import { basename, dirname, join } from 'node:path'
import { tierOf } from '../template/scaffold/scripts/tiers.mjs'

const USAGE = `vstack merge <pr> [--check] [--tier T1|T2] [--verify "<text>"] [--producer <model id>] [--ignore-checks "<reason>"]
    Lands a PR. Refuses unless the reviews its tier needs are recorded and the gate is green on the
    head commit (it runs the gate if no record exists). Then posts the record, squash-merges, syncs
    main and removes merged branches and worktrees. --check only reports what is missing.
    --tier raises the tier when the paths understate the risk. T2 needs --verify: what will be
    checked in production after the merge, or "n/a: <why>".
vstack review <pr> --by <model id> --verdict pass|fail (--notes "<text>" | --notes-file <file>) [--sha <sha>]
    Records one review verdict on the PR. --by is the model that did the review.
vstack tier [<base>]
    Prints the tier of the current branch and the files that set it.`

class Refusal extends Error {}
const refuse = (msg) => { throw new Refusal(msg) }
const run = (cmd, args, opts = {}) => execFileSync(cmd, args, { encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'], maxBuffer: 1 << 28, ...opts }).trim()
const git = (...args) => run('git', args)
const tryGit = (...args) => { try { return git(...args) } catch { return null } }
const gh = (...args) => run('gh', args)
const lines = (s) => (s ?? '').split('\n').filter(Boolean)

const argv = process.argv.slice(2)
const flags = {}
const pos = []
for (let i = 0; i < argv.length; i++) {
  if (!argv[i].startsWith('--')) pos.push(argv[i])
  else if (['--check', '--help'].includes(argv[i])) flags[argv[i].slice(2)] = true
  else flags[argv[i].slice(2)] = argv[++i] ?? refuse(`${argv[i - 1]} needs a value`)
}

// ---- models -------------------------------------------------------------------------------------
const modelId = (s) => s.trim().toLowerCase().replace(/\[.*\]$/, '').replace(/-\d{8}$/, '')
const family = (id) => id.replace(/^claude-/, '').split('-')[0]
/** Heavy class: Opus from 5.6, and Fable or Mythos from 5. */
const heavy = (id) => {
  const [, name, major, minor] = /^claude-([a-z]+)-(\d+)(?:-(\d+))?$/.exec(id) ?? []
  const version = Number(major) + Number(minor ?? 0) / 100
  return name === 'opus' ? version >= 5.06 : ['fable', 'mythos'].includes(name) && version >= 5
}
/** Models named in Co-Authored-By trailers, e.g. "Claude Opus 5.6 (1M context)" -> claude-opus-5-6. */
const producersOf = (text) =>
  [...new Set([...text.matchAll(/^co-authored-by:\s*claude ([a-z]+) (\d+(?:\.\d+)?)/gim)].map((m) => `claude-${m[1]}-${m[2]}`.toLowerCase().replace('.', '-')))]

// ---- records on the PR --------------------------------------------------------------------------
// Anyone can comment on a public repo, so only people with write access count.
const TRUSTED = new Set(['OWNER', 'MEMBER', 'COLLABORATOR', undefined])
function records(pr, kind) {
  const re = new RegExp(`<!-- vstack:${kind} (\\{.*?\\}) -->`, 'g')
  return pr.comments.filter((c) => TRUSTED.has(c.authorAssociation)).flatMap((c) => [...c.body.matchAll(re)]).flatMap((m) => {
    try { return [JSON.parse(m[1])] } catch { return [] }
  })
}
// Status files that /update-state edits after review; changing them does not void a review.
const STATUS = [':(exclude)master-state.md', ':(exclude)TODOS.md', ':(exclude)TODOS-archive.md']
function patchId(base, sha) {
  if (tryGit('cat-file', '-e', `${sha}^{commit}`) === null && tryGit('fetch', '-q', 'origin', sha) === null) return null
  const diff = tryGit('diff', '--binary', `${base}...${sha}`, '--', '.', ...STATUS)
  return diff === null ? null : run('git', ['patch-id', '--stable'], { input: `${diff}\n` }).split(' ')[0]
}

const FIELDS = 'number,title,state,isDraft,isCrossRepository,mergeable,headRefName,headRefOid,baseRefName,url,comments,commits,statusCheckRollup'
function loadPr(number) {
  let pr
  for (let i = 0; i < 6; i++) { // GitHub computes mergeability in the background
    pr = JSON.parse(gh('pr', 'view', number, '--json', FIELDS))
    if (pr.mergeable !== 'UNKNOWN' || pr.state !== 'OPEN') break
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 2000)
  }
  if (tryGit('fetch', '-q', 'origin', pr.baseRefName) === null) refuse('Cannot reach the git remote.')
  if (tryGit('cat-file', '-e', `${pr.headRefOid}^{commit}`) === null) git('fetch', '-q', 'origin', `refs/pull/${pr.number}/head`)
  const named = flags.producer ? flags.producer.split(',').map(modelId) : []
  pr.producers = [...new Set([...producersOf(pr.commits.map((c) => c.messageBody).join('\n')), ...named])]
  pr.base = `origin/${pr.baseRefName}`
  return pr
}

// ---- reviews ------------------------------------------------------------------------------------
/** What the tier still needs. Empty when the reviews are complete. */
function reviewProblems(pr, tier) {
  if (!pr.producers.length) return [`No commit names the model that wrote it. Pass --producer <model id> (or --producer human).`]
  const now = patchId(pr.base, pr.headRefOid)
  const latest = new Map() // the last verdict from each reviewer counts
  for (const r of records(pr, 'review')) latest.set(modelId(r.reviewer), r)
  const problems = []
  const valid = []
  for (const [id, r] of latest) {
    if (pr.producers.includes(id)) { problems.push(`The review by ${id} does not count: that model wrote the code.`); continue }
    if (r.verdict !== 'pass') { problems.push(`${id} found a blocking problem and has not passed it since. Fix it, then have ${id} review again.`); continue }
    if (r.sha !== pr.headRefOid && patchId(pr.base, r.sha) !== now) { problems.push(`The review by ${id} is stale: the change was edited after ${r.sha.slice(0, 7)}.`); continue }
    valid.push(id)
  }
  pr.reviewers = valid
  const wrote = `(written by ${pr.producers.join(', ')})`
  if (tier !== 'T2') {
    if (!valid.length) problems.push(`${tier} needs a passing review by a different model ${wrote}.`)
  } else {
    if (valid.length < 2) problems.push(`T2 needs passing adversarial reviews by 2 different models, neither the producer ${wrote}. It has ${valid.length}.`)
    if (valid.length && !valid.some((id) => !pr.producers.some((p) => family(p) === family(id)))) problems.push('T2 needs at least one reviewer from another model family than the producer.')
    if (valid.length && !valid.some(heavy)) problems.push('T2 needs at least one reviewer of the heavy class (Opus 5.6 or later, or Fable 5 or later).')
  }
  return valid.length && problems.every((p) => p.includes('does not count')) ? [] : problems
}

// ---- gate ---------------------------------------------------------------------------------------
const worktrees = () => git('worktree', 'list', '--porcelain').split('\n\n').filter(Boolean).map((block) => {
  const get = (k) => new RegExp(`^${k} (.*)$`, 'm').exec(block)?.[1]
  return { path: get('worktree'), head: get('HEAD'), branch: get('branch')?.replace('refs/heads/', ''), locked: /^locked/m.test(block), prunable: /^prunable/m.test(block) }
})
const status = (path, ...args) => tryGit('-C', path, 'status', '--porcelain', ...args)

/** Run the project's checks on exactly this commit. @returns the record to post */
function runGate(sha) {
  const trees = worktrees().filter((w) => w.head === sha && existsSync(w.path))
  let tree = trees.find((w) => status(w.path, '--untracked-files=no') === '')
  if (!tree && trees.length) refuse(`${trees[0].path} has the PR's commit but also uncommitted changes. Commit and push them, or move them aside, then try again.`)
  let temp = null
  try {
    if (!tree) {
      temp = realpathSync(mkdtempSync(join(tmpdir(), 'vstack-gate-')))
      git('worktree', 'add', '-q', '--detach', join(temp, 'tree'), sha)
      tree = { path: join(temp, 'tree') }
    }
    const read = (f) => (existsSync(join(tree.path, f)) ? JSON.parse(readFileSync(join(tree.path, f), 'utf8')) : {})
    const pkg = read('package.json')
    if (temp && (Object.keys(pkg.dependencies ?? {}).length || Object.keys(pkg.devDependencies ?? {}).length)) {
      refuse('No checkout has the PR\'s head commit. Check the branch out in a worktree with its dependencies installed, then run this again.')
    }
    const scripts = pkg.scripts ?? {}
    const own = read('.claude/tiers.json').gate
    const steps = own ? [own] : scripts.gate ? ['npm run gate']
      : [...Object.keys(scripts).filter((s) => /^(lint|typecheck|type-check)(:|$)/.test(s)), 'build', 'test'].filter((s) => scripts[s]).map((s) => `npm run ${s}`)
    if (!steps.length) refuse('This repo has no checks to run. Add a "gate" script to package.json, or a "gate" command to .claude/tiers.json.')
    for (const step of steps) {
      console.error(`gate: ${step}`)
      const r = spawnSync('bash', ['-c', step], { cwd: tree.path, encoding: 'utf8', maxBuffer: 1 << 28, env: { ...process.env, CI: '1' } })
      if (r.status !== 0) refuse(`The gate is red on ${sha.slice(0, 7)}: \`${step}\` failed.\n${`${r.stdout}\n${r.stderr}`.trim().split('\n').slice(-40).join('\n')}`)
    }
    if (tryGit('-C', tree.path, 'rev-parse', 'HEAD') !== sha || status(tree.path, '--untracked-files=no') !== '') refuse('The checkout changed while the gate ran. Commit or discard that, then try again.')
    const extra = temp ? [] : lines(status(tree.path))
    return `Gate: PASS on \`${sha}\` (${steps.map((s) => `\`${s}\``).join(', ')})${extra.length ? `. ${extra.length} untracked file(s) were present and are not in this PR` : ''}`
  } finally {
    if (temp) { tryGit('worktree', 'remove', '--force', join(temp, 'tree')); rmSync(temp, { recursive: true, force: true }) }
  }
}

// ---- after the merge ----------------------------------------------------------------------------
function cleanUp(pr) {
  const report = []
  const main = pr.baseRefName
  const parent = worktrees()[0]
  const cwd = realpathSync(git('rev-parse', '--show-toplevel'))
  const inTree = cwd !== realpathSync(parent.path)
  git('fetch', '-q', '--prune', 'origin')
  // The merged branch on the remote: delete it only if nobody pushed to it since.
  if (!pr.isCrossRepository && !pr.keep && tryGit('rev-parse', '-q', '--verify', `refs/remotes/origin/${pr.headRefName}`) !== null) {
    if (tryGit('push', '-q', `--force-with-lease=${pr.headRefName}:${pr.headRefOid}`, 'origin', `:${pr.headRefName}`) === null) report.push(`kept remote branch ${pr.headRefName}: it has newer commits or cannot be deleted`)
  }
  // main in the parent checkout
  if (parent.branch === pr.headRefName && !pr.keep) {
    if (status(parent.path, '--untracked-files=no') !== '' || tryGit('-C', parent.path, 'switch', '-q', main) === null) report.push(`${parent.path} stays on ${pr.headRefName}: it has uncommitted changes`)
    else parent.branch = main
  }
  const synced = parent.branch === main ? tryGit('-C', parent.path, 'merge', '-q', '--ff-only', pr.base) : tryGit('fetch', '-q', 'origin', `${main}:${main}`)
  report.push(synced === null ? `NOT synced: local ${main} has commits or changes that origin/${main} lacks. Look before resetting anything` : `${main} is at ${git('rev-parse', '--short', main)}, same as origin`)
  // Worktrees and branches whose exact tip was merged through a PR, this one and leftovers.
  const merged = new Map(JSON.parse(gh('pr', 'list', '--state', 'merged', '--limit', '200', '--json', 'headRefName,headRefOid')).map((p) => [p.headRefName, p.headRefOid]))
  if (!pr.keep) merged.set(pr.headRefName, pr.headRefOid)
  tryGit('worktree', 'prune')
  for (const w of worktrees().slice(1)) {
    if (!w.branch || merged.get(w.branch) !== w.head || w.branch === main) continue
    if (realpathSync(w.path) === cwd) report.push(`this worktree (${w.path}) is merged: leave it and remove it from ${parent.path}`)
    else if (w.locked) report.push(`kept ${w.path}: locked by another session`)
    else if (status(w.path) !== '') report.push(`kept ${w.path}: merged, but it has uncommitted files`)
    else if (tryGit('worktree', 'remove', w.path) !== null) report.push(`removed worktree ${w.path}`)
  }
  const busy = new Set(worktrees().map((w) => w.branch))
  for (const [branch, sha] of merged) {
    if (branch === main || busy.has(branch)) continue
    const tip = tryGit('rev-parse', '-q', '--verify', `refs/heads/${branch}`)
    if (tip === null) continue
    if (tip === sha) { git('branch', '-q', '-D', branch); report.push(`deleted branch ${branch}`) }
    else if (branch === pr.headRefName) report.push(`kept local branch ${branch}: it has commits that were not in the PR`)
  }
  const n = resolveNotes(parent.path, pr.number)
  if (n) report.push(`resolved ${n} handoff note(s) that waited for #${pr.number}`)
  if (pr.keep) report.push(`${pr.headRefName} is long-lived: now merge ${main} back into it and push`)
  if (inTree && !report.some((r) => r.startsWith('this worktree'))) report.push(`you are still in the worktree ${cwd}`)
  return report
}
/** Handoff notes marked "[closes: #N]" move to the consumed log. */
function resolveNotes(parent, number) {
  const dir = join(homedir(), '.claude/handoffs')
  const slug = basename(parent)
  const key = `[closes: #${number}]`
  let n = 0
  for (const f of existsSync(dir) ? readdirSync(dir) : []) {
    if (!f.startsWith(`notes-${slug}-`)) continue
    const all = readFileSync(join(dir, f), 'utf8').split('\n')
    const done = all.filter((l) => l.includes(key))
    if (!done.length) continue
    mkdirSync(join(dir, 'consumed'), { recursive: true })
    appendFileSync(join(dir, `consumed/notes-consumed-${slug}.log`), done.map((l) => `${l} resolved: ${new Date().toISOString()} via #${number}\n`).join(''))
    writeFileSync(join(dir, f), all.filter((l) => !l.includes(key)).join('\n'))
    n += done.length
  }
  return n
}

// ---- commands -----------------------------------------------------------------------------------
function merge(number) {
  const repo = JSON.parse(gh('repo', 'view', '--json', 'nameWithOwner')).nameWithOwner
  const config = join(homedir(), '.claude/vstack.json')
  const userOnly = existsSync(config) ? JSON.parse(readFileSync(config, 'utf8')).userMergesOnly ?? [] : []
  if (userOnly.some((r) => r.toLowerCase() === repo.toLowerCase())) refuse(`Only the user merges in ${repo} (~/.claude/vstack.json). Give them the PR and its preview link, and stop.`)

  const pr = loadPr(number)
  if (pr.state !== 'OPEN') refuse(`#${pr.number} is ${pr.state.toLowerCase()}.`)
  const { tier: byPath, because, mapped } = tierOf(pr.base, pr.headRefOid)
  if (!mapped && existsSync(join(git('rev-parse', '--show-toplevel'), '.claude/project-profile.md'))) {
    refuse('This repo describes its tiers only in prose. Copy the paths from .claude/project-profile.md into .claude/tiers.json ({"T2": [globs], "T1": [globs], "T0": [globs]}) in a PR first.')
  }
  const tier = ['T0', 'T1', 'T2'].includes(flags.tier) && flags.tier > byPath ? flags.tier : byPath
  pr.keep = JSON.parse(tryGit('show', `${pr.base}:.claude/tiers.json`) ?? '{}').integration === pr.headRefName

  const problems = []
  if (pr.isDraft) problems.push('It is a draft. If it is finished, run `gh pr ready` first.')
  if (pr.mergeable === 'CONFLICTING') problems.push(`It conflicts with ${pr.baseRefName}. Merge ${pr.base} into the branch, resolve, and push.`)
  problems.push(...reviewProblems(pr, tier))
  if (tier === 'T2' && !flags.verify) problems.push('T2 needs --verify "<what will be checked in production after the merge>", or --verify "n/a: <why>".')
  const red = (pr.statusCheckRollup ?? []).filter((c) => /^(FAILURE|ERROR|TIMED_OUT)$/.test(c.conclusion || c.state)).map((c) => c.name ?? c.context)
  if (red.length && !flags['ignore-checks']) problems.push(`Failing checks on GitHub: ${red.join(', ')}. Fix them, or pass --ignore-checks "<reason>".`)
  if (problems.length) refuse(`#${pr.number} is ${tier} (${because.slice(0, 3).join(', ')}${because.length > 3 ? ', …' : ''}) and not ready:\n${problems.map((p) => `- ${p}`).join('\n')}\nDo not record a review that did not happen. If you cannot get one, stop and tell the user.`)

  const gated = records(pr, 'gate').some((g) => g.sha === pr.headRefOid && g.pass === true)
  if (flags.check) return console.log(`#${pr.number} is ${tier}. Reviews complete (${pr.reviewers.join(', ')}). Gate ${gated ? 'already green on this commit' : 'not yet run on this commit'}.`)
  const gate = gated ? `Gate: PASS on \`${pr.headRefOid}\` (record above)` : runGate(pr.headRefOid)
  const body = ['### Vstack merge record', `Tier: ${tier}`, gate, `Reviews: ${pr.reviewers.join(', ')} (code by ${pr.producers.join(', ')})`,
    flags.verify && `Check after merge: ${flags.verify}`, red.length && `Failing checks ignored (${red.join(', ')}): ${flags['ignore-checks']}`,
    `<!-- vstack:gate ${JSON.stringify({ sha: pr.headRefOid, pass: true })} -->`].filter(Boolean).join('\n\n')
  run('gh', ['pr', 'comment', String(pr.number), '--body-file', '-'], { input: body })
  gh('pr', 'merge', String(pr.number), '--squash', '--match-head-commit', pr.headRefOid)
  console.log(`Merged #${pr.number} (${tier}): ${pr.title}`)
  try { for (const line of cleanUp(pr)) console.log(`- ${line}`) } catch (e) { console.log(`The PR is merged, but cleanup stopped: ${e.stderr || e.message}`) }
  if (flags.verify && !/^n\/a/i.test(flags.verify)) console.log(`Still to do: ${flags.verify}`)
}

function review(number) {
  const by = modelId(flags.by ?? refuse('--by <model id> is required, e.g. --by claude-sonnet-5-6'))
  if (!/\d/.test(by)) refuse(`"${by}" is not an exact model id. Use e.g. claude-sonnet-5-6.`)
  if (!['pass', 'fail'].includes(flags.verdict)) refuse('--verdict must be pass or fail')
  const notes = flags['notes-file'] ? readFileSync(flags['notes-file'], 'utf8') : flags.notes
  if (!notes?.trim()) refuse('Say what the review looked at and found: --notes or --notes-file.')
  const pr = loadPr(number)
  if (pr.producers.includes(by)) refuse(`${by} wrote this code, so its review cannot count. Use a different model.`)
  const sha = flags.sha ? git('rev-parse', flags.sha) : pr.headRefOid
  const body = `### Review by ${by}: ${flags.verdict.toUpperCase()}\n\n${notes.trim()}\n\nReviewed \`${sha}\`.\n\n<!-- vstack:review ${JSON.stringify({ reviewer: by, sha, verdict: flags.verdict })} -->`
  console.log(run('gh', ['pr', 'comment', String(pr.number), '--body-file', '-'], { input: body }))
}

function tier(base) {
  const { tier: t, because, mapped } = tierOf(base ?? (tryGit('symbolic-ref', '--short', 'refs/remotes/origin/HEAD') || 'origin/main'), 'HEAD')
  console.log(`${t}${mapped ? '' : ' (no .claude/tiers.json: default paths)'}\n${because.map((f) => `  ${f}`).join('\n')}`)
}

try {
  const [command, target] = pos
  if (flags.help || !command) console.log(USAGE)
  else if (command === 'merge' && target) merge(target)
  else if (command === 'review' && target) review(target)
  else if (command === 'tier') tier(target)
  else refuse(USAGE)
} catch (e) {
  console.error(e instanceof Refusal ? `Not done. ${e.message}` : `vstack: ${String(e.stderr || e.message).trim()}`)
  process.exitCode = 1
}
