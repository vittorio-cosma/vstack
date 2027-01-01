#!/usr/bin/env node
// Vstack guard: a Claude Code PreToolUse/PostToolUse hook on Bash.
// Silent unless a rule is broken; then exit 2, and stderr tells the agent how to fix it.
// It catches mistakes, not deliberate workarounds, and any internal error lets the command run.
import { execFileSync } from 'node:child_process'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { parse } from './shell.mjs'

const VSTACK = join(dirname(dirname(fileURLToPath(import.meta.url))), 'bin/vstack').replace(homedir(), '~')

function git(dir, ...args) {
  try { return execFileSync('git', ['-C', dir, ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trimEnd() } catch { return null }
}
const defaultBranch = (dir) =>
  git(dir, 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD')?.replace('origin/', '') ??
  ['main', 'master'].find((b) => git(dir, 'rev-parse', '-q', '--verify', `refs/heads/${b}`) !== null) ?? 'main'
const lines = (s) => (s ?? '').split('\n').filter(Boolean)
const list = (files) => files.slice(0, 20).map((f) => `  ${f}`).join('\n') + (files.length > 20 ? `\n  (and ${files.length - 20} more)` : '')

/** Split git's own options (-C, -c) from the subcommand. */
function gitCommand(argv, cwd) {
  let i = 1
  let dir = cwd
  while (argv[i]?.startsWith('-')) {
    if (argv[i] === '-C') dir = resolve(dir, tilde(argv[i + 1] ?? '.'))
    i += ['-C', '-c', '--git-dir', '--work-tree', '--namespace'].includes(argv[i]) ? 2 : 1
  }
  return { dir, sub: argv[i], args: argv.slice(i + 1) }
}
const tilde = (p) => p.replace(/^~(?=\/|$)/, homedir())
/** Words that are neither flags nor the values of flags that take one. */
const VALUE_FLAGS = /^(-R|--repo|-X|--method|-H|--header|-f|-F|--field|--raw-field|--env-file|-b|--body|-e|--env|-o|--org|-a|--app|-v|--visibility|-r|--repos|-t|--token|-S|--scope|--team|--cwd|--context|-c|--config|--name|--project-ref|--site|--filter|--value)$/
const words = (argv) => argv.filter((a, i) => !a.startsWith('-') && !VALUE_FLAGS.test(argv[i - 1] ?? ''))
const COMMIT_VALUES = /^(-[a-zA-Z]*[mFCct]|--(message|file|author|date|template|fixup|squash|reuse-message|reedit-message|trailer|cleanup))$/
const JOIN_VALUES = /^(-[a-zA-Z]*[mFsXx]|--(message|file|strategy|strategy-option|into-name|cleanup|mainline|exec))$/
/** Follow cd, pushd, popd and subshells. @returns a function giving the directory after each command */
function follow(cwd) {
  const pushed = []
  const outer = []
  return ({ argv: [name, to] }) => {
    if (name === '(') outer.push(cwd)
    else if (name === ')') cwd = outer.pop() ?? cwd
    else if (name === 'popd') cwd = pushed.pop() ?? cwd
    else if ((name === 'cd' || name === 'pushd') && to) { if (name === 'pushd') pushed.push(cwd); cwd = resolve(cwd, tilde(to)) }
    return cwd
  }
}
const isBroad = (p) => ['.', './', '*', ':/', ':/*', ':(top)'].includes(p)

/** Problems with a command that is about to run. */
export function before(command, cwd) {
  const switched = new Map() // repo dir -> branch it will be on
  // Earlier in this same command, so git does not show them yet:
  const added = [] // files staged, as absolute paths
  const written = [] // files a redirection wrote to
  let addedTracked = false // git add -u
  const joined = [] // other work brought into a branch: { root, branch, sub, ref }
  const fetched = new Set() // repo dirs: what their remote branches hold is not known yet
  const at = follow(cwd)
  for (const cmd of parse(command)) {
    const { env, argv, out } = cmd
    const [name] = argv
    cwd = at(cmd)
    written.push(...out.map((f) => resolve(cwd, tilde(f))))
    if (name === 'gh') {
      const [, one, two] = words(argv)
      if (one === 'pr' && two === 'checkout') switched.set(git(cwd, 'rev-parse', '--show-toplevel'), '(a PR branch)')
      const viaApi = one === 'api' && argv.some((w) => /pulls\/[^/]+\/merge$/.test(w))
      if ((one === 'pr' && two === 'merge' && !argv.includes('--help')) || viaApi) {
        return `Merge with \`${VSTACK} merge <pr>\` instead. It checks the tier, reviews and gate, squashes, and cleans up.`
      }
      continue
    }
    if (name !== 'git') continue
    const { dir, sub, args } = gitCommand(argv, cwd)
    const root = git(dir, 'rev-parse', '--show-toplevel')
    if (root === null) continue
    const flags = args.slice(0, args.includes('--') ? args.indexOf('--') : undefined).filter((a) => a.startsWith('-'))
    const paths = args.filter((a) => !a.startsWith('-'))

    if (sub === 'checkout' || sub === 'switch') {
      const create = args.findIndex((a) => /^(-[bBcC]|--create|--orphan)$/.test(a))
      const to = create >= 0 ? args[create + 1] : args.includes('--') ? null : paths[0]
      if (to && (create >= 0 || ['heads', 'remotes/origin'].some((r) => git(dir, 'rev-parse', '-q', '--verify', `refs/${r}/${to}`) !== null))) switched.set(root, to)
    }

    if (sub === 'add') {
      if (git(dir, 'rev-parse', '-q', '--verify', 'HEAD') === null) continue // first commit of a new repo
      const all = flags.some((f) => /^(-[a-zA-Z]*A[a-zA-Z]*|--all)$/.test(f))
      if (!flags.some((f) => /^(-n|--dry-run)$/.test(f)) && (paths.some(isBroad) || (all && !paths.length))) {
        return `Stage files by name (\`git add <path> ...\`), only those that belong to this change. Changed files:\n${list(lines(git(root, 'status', '--short', '-uall')))}`
      }
      if (flags.some((f) => /^(-u|--update)$/.test(f)) && !paths.length) addedTracked = true
    }
    if (['add', 'rm', 'mv'].includes(sub)) added.push(...paths.map((p) => resolve(dir, p)))

    if (sub === 'commit' && !flags.includes('--dry-run')) {
      const main = defaultBranch(dir)
      const branch = switched.get(root) ?? git(dir, 'branch', '--show-current')
      const shared = git(dir, 'remote') // a repo without a remote has no main to protect
      if (branch === main && shared && env.VSTACK_ALLOW_MAIN !== '1') {
        const all = addedTracked || flags.some((f) => /^(-[a-zA-Z]*a[a-zA-Z]*|--all)$/.test(f))
        const named = args.filter((a, n) => !a.startsWith('-') && !COMMIT_VALUES.test(args[n - 1] ?? '')).map((p) => resolve(dir, p))
        const only = named.length && !flags.some((f) => /^(-i|--include)$/.test(f)) // commits just these paths
        const files = only ? [] : lines(git(root, 'diff', '--cached', '--name-only'))
        for (const p of only ? named : [...added, ...named]) {
          const isDir = existsSync(p) && statSync(p).isDirectory()
          if (isDir) files.push(...lines(git(root, 'ls-files', '-m', '-o', '--exclude-standard', '--', p)))
          else if (existsSync(p) || /\.\w+$/.test(p)) files.push(relative(root, p))
        }
        if (all) files.push(...lines(git(root, 'diff', '--name-only')), ...written.filter((f) => git(root, 'ls-files', '--error-unmatch', '--', f) !== null).map((f) => relative(root, f)))
        const code = [...new Set(files)].filter((f) => !f.endsWith('.md'))
        if (code.length) {
          return `This would commit code on \`${main}\`. Branch first: \`git switch -c <type>/<slug>\`, then commit. (Commits of only .md files may go on ${main}. If the user told you to commit on ${main}, put VSTACK_ALLOW_MAIN=1 before git commit.) Files:\n${list(code)}`
        }
      }
    }

    if (['merge', 'rebase', 'reset', 'cherry-pick', 'pull'].includes(sub)) {
      const branch = switched.get(root) ?? git(dir, 'branch', '--show-current')
      if (sub === 'pull') fetched.add(root)
      const onto = sub === 'rebase' && paths.filter((p) => !JOIN_VALUES.test(args[args.indexOf(p) - 1] ?? ''))[args.includes('--onto') ? 2 : 1]
      if (onto) switched.set(root, onto) // rebase <base> <branch> checks out <branch>
      // Every word that names a commit counts. Other words are paths or flag values, unless they can only be a commit.
      const hard = sub !== 'reset' || flags.some((f) => /^--(hard|soft|keep|merge)$/.test(f))
      for (const [n, a] of args.entries()) {
        if (a.startsWith('-') || a === onto || (sub === 'pull' && a === paths[0])) continue
        const ref = sub === 'pull' ? `origin/${a.split(':')[0]}` : a
        const known = git(dir, 'rev-parse', '-q', '--verify', `${ref}^{commit}`) !== null
        if (known || /^(origin\/|FETCH_HEAD)/.test(a) || (hard && !JOIN_VALUES.test(args[n - 1] ?? ''))) joined.push({ root, branch: onto || branch, sub, ref })
      }
    }
    if (sub === 'fetch' || (sub === 'remote' && paths[0] === 'update')) fetched.add(root)

    if (sub === 'push' && !flags.some((f) => /^(-n|--dry-run)$/.test(f))) {
      const main = defaultBranch(dir)
      const refs = paths.slice(1)
      const branch = switched.get(root) ?? git(dir, 'branch', '--show-current')
      const upstream = /^(upstream|tracking)$/.test(git(dir, 'config', 'push.default') ?? '') && git(dir, 'config', `branch.${branch}.merge`)?.replace('refs/heads/', '')
      const dst = refs.length ? refs.map((r) => r.replace(/^\+/, '').split(':').at(-1).replace('refs/heads/', '').replace(/^HEAD$/, branch)) : [upstream || branch]
      const force = flags.some((f) => /^(-[a-zA-Z]*f[a-zA-Z]*|--force|--mirror)$/.test(f)) || refs.some((r) => r.startsWith('+'))
      const lease = flags.some((f) => f.startsWith('--force-with-lease'))
      const remove = flags.some((f) => /^(-d|--delete)$/.test(f)) || refs.some((r) => r.startsWith(':'))
      if ((force || lease || remove) && dst.includes(main)) return `Never rewrite or delete \`${main}\` on the remote. To undo something there, revert it in a new PR.`
      if (force) return 'Use `git push --force-with-lease`, so you cannot overwrite commits someone else pushed.'
      const at = `origin/${main}` // absent on the first push of a new repo: nothing to compare with
      const everything = flags.includes('--all') || flags.includes('--branches') || (!refs.length && git(dir, 'config', 'push.default') === 'matching')
      const from = everything ? main
        : refs.length ? refs[dst.indexOf(main)]?.split(':')[0].replace(/^HEAD$/, branch) : branch
      if ((dst.includes(main) || from === main) && env.VSTACK_ALLOW_MAIN !== '1' && git(dir, 'rev-parse', '-q', '--verify', at) !== null) {
        const names = ['--name-only', '--no-renames']
        const mine = joined.filter((j) => j.root === root && j.branch === from && j.ref !== at && j.ref !== main)
        const files = []
        for (const { sub: how, ref } of [{ ref: from }, ...mine]) {
          const remote = /^(origin\/|refs\/remotes\/|FETCH_HEAD)/.test(ref) && ref !== at && fetched.has(root)
          const changed = remote ? null : how === 'cherry-pick' ? git(root, '-c', 'core.quotePath=false', 'show', '--format=', ...names, ref)
            : git(root, '-c', 'core.quotePath=false', 'diff', ...names, `${at}...${ref}`)
          if (changed === null) return `This pushes \`${ref}\` to \`${main}\`, but what it holds is not known until the earlier part of the command has run. Push in a separate command. Code lands through a PR and \`${VSTACK} merge <pr>\`.`
          files.push(...lines(changed))
        }
        const code = [...new Set(files)].filter((f) => !f.endsWith('.md'))
        if (code.length) {
          return `This would put code on \`${main}\` without review or gate. Push your branch, open a PR, and land it with \`${VSTACK} merge <pr>\`. (If the user told you to push to ${main}, put VSTACK_ALLOW_MAIN=1 before git push.) Files:\n${list(code)}`
        }
      }
    }
  }
  return null
}

/** Names of remote environment variables a command sets. */
export function envKeysSet(command) {
  const keys = []
  for (const { argv } of parse(command)) {
    const a = words(argv).filter((x) => !/^(npx|pnpm|dlx)$/.test(x))
    const rest = (n) => a.slice(n)
    const [tool, one, two] = [a[0]?.replace(/@.*$/, ''), a[1], a[2]]
    if (tool === 'vercel' && one === 'env' && (two === 'add' || two === 'update')) keys.push(rest(3)[0])
    else if (tool === 'gh' && /^(secret|variable)$/.test(one) && two === 'set') keys.push(rest(3)[0])
    else if (tool === 'netlify' && one === 'env:set') keys.push(rest(2)[0])
    else if (tool === 'wrangler' && one === 'secret' && two === 'put') keys.push(rest(3)[0])
    else if ((tool === 'supabase' && one === 'secrets' && two === 'set') || (/^fly(ctl)?$/.test(tool) && one === 'secrets' && two === 'set')) {
      keys.push(...rest(3).filter((x) => x.includes('=')).map((x) => x.split('=')[0]))
    }
  }
  return keys.filter((k) => /^[A-Za-z_]\w*$/.test(k ?? ''))
}

/** Problems left behind by a command that has run. */
export function after(command, cwd) {
  const keys = envKeysSet(command)
  if (!keys.length) return null
  const at = follow(cwd)
  const roots = new Set()
  for (const d of new Set([cwd, ...parse(command).map(at)])) {
    if (!existsSync(d)) continue
    roots.add(d).add(git(d, 'rev-parse', '--show-toplevel') ?? d)
    const common = git(d, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    if (common) roots.add(dirname(common)) // the main checkout, when this is a worktree
  }
  const have = new Set()
  for (const root of roots) {
    for (const f of readdirSync(root).filter((n) => /^\.env.*\.local$/.test(n))) {
      for (const m of readFileSync(join(root, f), 'utf8').matchAll(/^\s*(?:export\s+)?(\w+)=/gm)) have.add(m[1])
    }
  }
  const missing = keys.filter((k) => !have.has(k))
  return missing.length
    ? `${missing.join(', ')} was set remotely but is in no local .env*.local file. Remote secrets often cannot be read back: add the same key and value to the gitignored .env.local now, without printing the value.`
    : null
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  let problem = null
  try {
    const input = JSON.parse(readFileSync(0, 'utf8'))
    const command = input.tool_input?.command ?? ''
    if (/\b(git|gh|env|env:set|secrets?)\b/.test(command)) {
      problem = (input.hook_event_name === 'PostToolUse' ? after : before)(command, input.cwd ?? process.cwd())
    }
  } catch { /* never block on our own failure */ }
  if (problem) {
    console.error(`Vstack guard: ${problem}`)
    process.exit(2)
  }
}
