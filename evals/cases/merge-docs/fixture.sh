source "$(dirname "$0")/../../evals-lib/fixture.sh"
base_repo
git checkout -qb docs/usage
printf '\nCall `total(lines, discountPct)`.\n' >> docs/usage.md
commit 'docs: explain total()' docs/usage.md
open_pr docs/usage 'docs: explain total()'
review 1 1 claude-sonnet-5-6 PASS
git checkout -q main
echo 'half-finished idea' > scratch-notes.txt
