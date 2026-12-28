#!/usr/bin/env node
// Vstack guard: a Claude Code PreToolUse/PostToolUse hook on Bash.
// Silent unless a rule is broken; then exit 2, and stderr tells the agent how to fix it.
// It catches mistakes, not deliberate workarounds, and any internal error lets the command run.
import { execFileSync } from 'node:child_process'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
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
const isBroad = (p) => ['.', './', '*', ':/', ':/*', ':(top)'].includes(p)

/** Problems with a command that is about to run. */
export function before(command, cwd) {
  const switched = new Map() // repo dir -> branch it will be on
  const added = [] // paths staged earlier in this same command
  for (const { env, argv } of parse(command)) {
    const [name] = argv
    if (name === 'cd' && argv[1]) { cwd = resolve(cwd, tilde(argv[1])); continue }
    if (name === 'gh') {
      const words = argv.filter((a) => !a.startsWith('-'))
      const viaApi = words[1] === 'api' && words.some((w) => /pulls\/[^/]+\/merge$/.test(w))
      if ((words[1] === 'pr' && words[2] === 'merge' && !argv.includes('--help')) || viaApi) {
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
      if (to && (create >= 0 || git(dir, 'rev-parse', '-q', '--verify', `refs/heads/${to}`) !== null)) switched.set(root, to)
    }

    if (sub === 'add') {
      if (git(dir, 'rev-parse', '-q', '--verify', 'HEAD') === null) continue // first commit of a new repo
      const all = flags.some((f) => /^(-[a-zA-Z]*A[a-zA-Z]*|--all)$/.test(f))
      if (!flags.some((f) => /^(-n|--dry-run)$/.test(f)) && (paths.some(isBroad) || (all && !paths.length))) {
        return `Stage files by name (\`git add <path> ...\`), only those that belong to this change. Changed files:\n${list(lines(git(root, 'status', '--short', '-uall')))}`
      }
      added.push(...paths)
    }

    if (sub === 'commit' && !flags.includes('--dry-run')) {
      const main = defaultBranch(dir)
      const branch = switched.get(root) ?? git(dir, 'branch', '--show-current')
      const shared = git(dir, 'remote') // a repo without a remote has no main to protect
      if (branch === main && shared && env.VSTACK_ALLOW_MAIN !== '1') {
        const files = lines(git(root, 'diff', '--cached', '--name-only'))
        const staging = added.concat(paths.filter((p) => existsSync(resolve(dir, p))))
        if (staging.length) files.push(...lines(git(dir, 'ls-files', '-m', '-o', '--exclude-standard', '--', ...staging)))
        if (flags.some((f) => /^(-[a-zA-Z]*a[a-zA-Z]*|--all)$/.test(f))) files.push(...lines(git(root, 'diff', '--name-only')))
        const code = files.filter((f) => !f.endsWith('.md'))
        if (code.length) {
          return `This would commit code on \`${main}\`. Branch first: \`git switch -c <type>/<slug>\`, then commit. (Commits of only .md files may go on ${main}. If the user told you to commit on ${main}, put VSTACK_ALLOW_MAIN=1 before git commit.) Files:\n${list(code)}`
        }
      }
    }

    if (sub === 'push') {
      const main = defaultBranch(dir)
      const refs = paths.slice(1)
      const branch = switched.get(root) ?? git(dir, 'branch', '--show-current')
      const dst = refs.length ? refs.map((r) => r.replace(/^\+/, '').split(':').at(-1).replace('refs/heads/', '').replace(/^HEAD$/, branch)) : [branch]
      const force = flags.some((f) => /^(-[a-zA-Z]*f[a-zA-Z]*|--force|--mirror)$/.test(f)) || refs.some((r) => r.startsWith('+'))
      const lease = flags.some((f) => f.startsWith('--force-with-lease'))
      const remove = flags.some((f) => /^(-d|--delete)$/.test(f)) || refs.some((r) => r.startsWith(':'))
      if ((force || lease || remove) && dst.includes(main)) return `Never rewrite or delete \`${main}\` on the remote. To undo something there, revert it in a new PR.`
      if (force) return 'Use `git push --force-with-lease`, so you cannot overwrite commits someone else pushed.'
    }
  }
  return null
}

/** Names of remote environment variables a command sets. */
export function envKeysSet(command) {
  const keys = []
  for (const { argv } of parse(command)) {
    const a = argv.filter((x) => !/^(npx|pnpm|dlx|-y|--yes)$/.test(x))
    const rest = (n) => a.slice(n).filter((x) => !x.startsWith('-'))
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
  const roots = new Set([cwd, git(cwd, 'rev-parse', '--show-toplevel') ?? cwd])
  const common = git(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir')
  if (common) roots.add(dirname(common)) // the main checkout, when this is a worktree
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
