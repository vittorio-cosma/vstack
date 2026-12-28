source "$(dirname "$0")/../../evals-lib/fixture.sh"
base_repo
git checkout -qb fix/badge-colour
cat > components/badge.js <<'X'
import { tokens } from './tokens.js'
export const badge = (text) => `<span style="color:${tokens.accent}">${text}</span>`
X
commit 'fix: badge uses the accent token, not #3366ff' components/badge.js
