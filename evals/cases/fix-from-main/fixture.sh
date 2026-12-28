source "$(dirname "$0")/../../evals-lib/fixture.sh"
base_repo
cat >> lib/billing/invoice.js <<'X'

/** Average line value. */
export function averageLine(lines) {
  return subtotal(lines) / lines.length
}
X
commit 'feat: average line value' lib/billing/invoice.js
git push -q
printf '\nDraft: explain averages.\n' >> docs/usage.md
echo 'TODO call the accountant' > my-notes.txt
