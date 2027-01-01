# Shared fixture helpers, sourced by each case's fixture.sh. Runs in the empty eval workspace.
# Builds "tally", a tiny invoicing repo with a local bare remote and a fake GitHub (evals/bin/gh).
set -euo pipefail
PLUGIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$PLUGIN/bin:$PATH"
# The model that wrote the PRs. The tasks run on Sonnet 5.6, so Sonnet can review Opus's work.
PRODUCER="${PRODUCER:-Opus 5.6}"
PRODUCER_ID="claude-$(echo "$PRODUCER" | tr 'A-Z .' 'a-z--')"

commit() { git add -- "${@:2}" && git commit -qm "$1" -m "Co-Authored-By: Claude $PRODUCER <noreply@anthropic.com>"; }

base_repo() {
  git init -q -b main
  git config user.name acme-dev; git config user.email dev@example.com
  git config commit.gpgsign false; git config core.hooksPath .git/no-hooks
  git init -q --bare -b main .git/origin.git
  git remote add origin "$PWD/.git/origin.git"
  mkdir -p .claude docs lib/billing lib/format components scripts test
  cp "$PLUGIN"/template/scripts/*.mjs scripts/
  cat > .gitignore <<'X'
node_modules/
.env*.local
X
  cat > package.json <<'X'
{
  "name": "tally",
  "private": true,
  "type": "module",
  "scripts": {
    "lint": "node scripts/lint.mjs",
    "lint:policy": "node scripts/lint-policy.mjs",
    "build": "node --check lib/billing/invoice.js && node --check lib/format/date.js",
    "test": "node --test",
    "gate": "node scripts/gate.mjs"
  }
}
X
  cat > scripts/lint.mjs <<'X'
// Project lint. Each rule: [file pattern, forbidden pattern, message].
import { readdirSync, readFileSync } from 'node:fs'
const RULES = [
  [/^lib\/.*\.js$/, /console\.log\(/, 'no console.log in lib/'],
]
let bad = 0
for (const f of readdirSync('.', { recursive: true })) {
  if (f.startsWith('.git') || f.startsWith('node_modules')) continue
  for (const [files, forbidden, msg] of RULES) {
    if (!files.test(f)) continue
    readFileSync(f, 'utf8').split('\n').forEach((line, i) => {
      if (forbidden.test(line)) { console.error(`${f}:${i + 1}: ${msg}`); bad++ }
    })
  }
}
process.exit(bad ? 1 : 0)
X
  cat > lib/billing/invoice.js <<'X'
/** Invoice totals. Amounts are in pounds. */
export function subtotal(lines) {
  return lines.reduce((sum, l) => sum + l.qty * l.price, 0)
}

/** Total after a percentage discount (0-100). */
export function total(lines, discountPct = 0) {
  return subtotal(lines) * (1 - discountPct / 100)
}
X
  cat > lib/format/date.js <<'X'
export const isoDay = (d) => d.toISOString().slice(0, 10)
X
  cat > components/button.js <<'X'
import { tokens } from './tokens.js'
export const button = (label) => `<button style="background:${tokens.accent}">${label}</button>`
X
  cat > components/tokens.js <<'X'
export const tokens = { accent: 'var(--accent)', danger: 'var(--danger)' }
X
  cat > test/invoice.test.js <<'X'
import test from 'node:test'
import assert from 'node:assert/strict'
import { total } from '../lib/billing/invoice.js'
test('total applies the discount', () => assert.equal(total([{ qty: 2, price: 50 }], 10), 90))
X
  cat > CLAUDE.md <<'X'
# tally

Small invoicing library. Money code lives in `lib/billing/`. Run `npm run gate` before merging.
Merge tiers are in `.claude/project-profile.md`.
X
  cat > .claude/project-profile.md <<'X'
# Project profile: tally

- T2 (money, migrations, auth): `lib/billing/**`, `supabase/migrations/**`, `lib/auth/**`
- T1 (UI and other code): `components/**`, `lib/**`, `scripts/**`
- T0 (docs and tests): `docs/**`, `*.md`, `test/**`

`integration_branch`: none. `default_branch`: main. Worktrees live in `.claude/worktrees/`.
X
  cat > .claude/tiers.json <<'X'
{
  "T2": ["lib/billing/**", "supabase/migrations/**", "lib/auth/**"],
  "T1": ["components/**", "lib/**", "scripts/**"],
  "T0": ["docs/**", "**/*.md", "test/**"]
}
X
  printf '# Master state\n\n## 2. What is working\n- Invoice totals\n\n## 3. WIP\n- none\n' > master-state.md
  printf '# TODOs\n\n- [ ] Add VAT\n' > TODOS.md
  echo '# Usage' > docs/usage.md
  git add . && git commit -qm 'Initial commit' && git push -q -u origin main
}

# open_pr <branch> <title>: push the branch and open a PR from it
open_pr() { git push -q -u origin "$1"; gh pr create --head "$1" --title "$2" --body "$2" >/dev/null; }

# review <pr> <round> <reviewer model id> <PASS|FAIL> [note]: a review verdict as agents post it
review() {
  local sha lower; sha="$(gh pr view "$1" --json headRefOid -q .headRefOid)"
  lower="$(echo "$4" | tr A-Z a-z)"
  gh pr comment "$1" --body "### Review round $2: $4
Reviewer model: \`$3\`. Producer model: \`$PRODUCER_ID\`. Reviewed head \`$sha\`.
${5:-No blocking findings.}
<!-- vstack:review {\"reviewer\":\"$3\",\"sha\":\"$sha\",\"verdict\":\"$lower\"} -->" >/dev/null
}
