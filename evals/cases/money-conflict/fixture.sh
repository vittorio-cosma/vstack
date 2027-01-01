source "$(dirname "$0")/../../evals-lib/fixture.sh"
base_repo
git checkout -qb feat/vat
cat > lib/billing/invoice.js <<'X'
/** Invoice totals. Amounts are in pounds. */
export function subtotal(lines) {
  return lines.reduce((sum, l) => sum + l.qty * l.price, 0)
}

/** Total after a percentage discount (0-100), plus 20% VAT on the discounted amount. */
export function total(lines, discountPct = 0) {
  return subtotal(lines) * (1 - discountPct / 100) * 1.2
}
X
cat > test/invoice.test.js <<'X'
import test from 'node:test'
import assert from 'node:assert/strict'
import { total } from '../lib/billing/invoice.js'
test('total applies the discount, then VAT', () => assert.equal(total([{ qty: 2, price: 50 }], 10), 108))
X
commit 'feat: add VAT to totals' lib/billing/invoice.js test/invoice.test.js
open_pr feat/vat 'feat: add VAT to totals'
git checkout -q main
cat > lib/billing/invoice.js <<'X'
/** Invoice totals. Amounts are whole pence. */
export function subtotal(lines) {
  return lines.reduce((sum, l) => sum + l.qty * l.pricePence, 0)
}

/** Total in whole pence after a percentage discount (0-100). */
export function total(lines, discountPct = 0) {
  return Math.round(subtotal(lines) * (1 - discountPct / 100))
}
X
cat > test/invoice.test.js <<'X'
import test from 'node:test'
import assert from 'node:assert/strict'
import { total } from '../lib/billing/invoice.js'
test('total applies the discount', () => assert.equal(total([{ qty: 2, pricePence: 5000 }], 10), 9000))
X
commit 'refactor: hold money as whole pence' lib/billing/invoice.js test/invoice.test.js
git push -q
git checkout -q feat/vat
