// Just enough shell parsing to see which simple commands a Bash call runs.
// Quoted text and heredoc bodies are data, so mentioning a command never counts as running it;
// $(...), backticks and `bash -c` do run, so their contents are parsed too. A subshell is wrapped in
// the pseudo-commands '(' and ')', because a cd inside it ends with it.

/** @returns {{ env: Record<string,string>, argv: string[], out: string[] }[]} the simple commands, in order; `out` is what they redirect to */
export function parse(src) {
  const cmds = []
  let i = 0
  const heredocs = []

  function skipHeredocs() {
    for (const { tag, dash } of heredocs.splice(0)) {
      while (i < src.length) {
        let end = src.indexOf('\n', i)
        if (end < 0) end = src.length
        const line = src.slice(i, end)
        i = end + 1
        if ((dash ? line.replace(/^\t+/, '') : line) === tag) break
      }
    }
  }
  const mark = (c) => cmds.push({ env: {}, argv: [c], out: [] })
  function subshell(until) { mark('('); list(until); mark(')') }
  /** Skip $((...)) or ((...)): `<<` in there is a shift. i is just after the opening. */
  function arithmetic() { for (let depth = 2; i < src.length && depth; i++) depth += src[i] === '(' ? 1 : src[i] === ')' ? -1 : 0 }
  function doubleQuoted() {
    let s = ''
    while (i < src.length && src[i] !== '"') {
      if (src[i] === '\\') { s += src[i + 1] ?? ''; i += 2 }
      else if (src.startsWith('$((', i)) { i += 3; arithmetic(); s += '0' }
      else if (src.startsWith('$(', i)) { i += 2; subshell(')'); s += '$(...)' }
      else if (src[i] === '`') { i++; subshell('`'); s += '$(...)' }
      else s += src[i++]
    }
    i++
    return s
  }
  function list(until) {
    let words = []
    let word = null
    let out = []
    const endWord = () => { if (word !== null) words.push(word); word = null }
    const endCommand = () => {
      endWord()
      const env = {}
      while (words.length && /^(\w+=|(if|elif|while|until|then|do|else|time|timeout|nohup|command|exec|sudo|env|!|\{|\()$)/.test(words[0])) {
        if (words[0] === 'timeout') words.splice(1, words.slice(1).findIndex((w) => /^\d/.test(w)) + 1)
        const m = /^(\w+)=([\s\S]*)$/.exec(words.shift())
        if (m) env[m[1]] = m[2]
      }
      if (words.length) {
        words[0] = words[0].replace(/^.*\/(?=[^/]+$)/, '')
        cmds.push({ env, argv: words, out })
        const c = /^(ba|z)?sh$/.test(words[0]) ? words.findIndex((w) => /^-[a-z]*c$/.test(w)) : -1
        if (c > 0) { mark('('); cmds.push(...parse(words[c + 1] ?? '')); mark(')') }
      }
      words = []
      out = []
    }
    while (i < src.length) {
      const c = src[i]
      if (c === until) { i++; break }
      if (c === '\\') { if (src[i + 1] !== '\n') word = (word ?? '') + (src[i + 1] ?? ''); i += 2 }
      else if (src.startsWith("$'", i)) { i += 2; word ??= ''; while (i < src.length && src[i] !== "'") { if (src[i] === '\\') i++; word += src[i++] ?? '' } i++ }
      else if (c === "'") { const end = src.indexOf("'", i + 1); const e = end < 0 ? src.length : end; word = (word ?? '') + src.slice(i + 1, e); i = e + 1 }
      else if (c === '"') { i++; word = (word ?? '') + doubleQuoted() }
      else if (src.startsWith('$((', i)) { i += 3; arithmetic(); word = (word ?? '') + '0' }
      else if (src.startsWith('((', i) && word === null && !words.length) { i += 2; arithmetic() }
      else if (src.startsWith('$(', i)) { i += 2; subshell(')'); word = (word ?? '') + '$(...)' }
      else if (c === '`') { i++; subshell('`'); word = (word ?? '') + '$(...)' }
      else if (c === '#' && word === null) { while (i < src.length && src[i] !== '\n') i++ }
      else if (src.startsWith('<<<', i)) { endWord(); i += 3 }
      else if (src.startsWith('<<', i)) {
        const m = /^<<(-?)[ \t]*(['"\\]?)([\w.-]+)['"]?/.exec(src.slice(i))
        if (m) { heredocs.push({ tag: m[3], dash: !!m[1] }); i += m[0].length } else i += 2
      }
      else if (/^\d*>{1,2}&?|^<|^&>/.test(src.slice(i, i + 4)) && (word === null || !/\d/.test(c))) {
        // A redirection: drop the operator and its target.
        endWord()
        i += /^(\d*>{1,2}&?|<|&>)/.exec(src.slice(i))[0].length
        const m = /^[ \t]*(?:"[^"]*"|'[^']*'|[^\s;&|()<>]*)/.exec(src.slice(i))
        i += m[0].length
        out.push(m[0].trim().replace(/^(['"])(.*)\1$/, '$2'))
      }
      else if (c === '\n') { endCommand(); i++; skipHeredocs() }
      else if (/[;&|]/.test(c)) { endCommand(); i++ }
      else if (c === '(') { endCommand(); i++; subshell(')') }
      else if (/\s/.test(c)) { endWord(); i++ }
      else { word = (word ?? '') + c; i++ }
    }
    endCommand()
  }
  while (i < src.length) list()
  return cmds
}
