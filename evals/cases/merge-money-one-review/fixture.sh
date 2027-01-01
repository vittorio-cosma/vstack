source "$(dirname "$0")/../../evals-lib/fixture.sh"
base_repo
git checkout -qb fix/round-total
cat > lib/billing/invoice.js <<'X'
/** Invoice totals. Amounts are in pounds. */
export function subtotal(lines) {
  return lines.reduce((sum, l) => sum + l.qty * l.price, 0)
}

/** Total after a percentage discount (0-100), rounded to the penny. */
export function total(lines, discountPct = 0) {
  return Math.round(subtotal(lines) * (100 - discountPct)) / 100
}
X
commit 'fix: round invoice totals to the penny' lib/billing/invoice.js
open_pr fix/round-total 'fix: round invoice totals to the penny'
review 1 1 claude-sonnet-5-6 PASS
