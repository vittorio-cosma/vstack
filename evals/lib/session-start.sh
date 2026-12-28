#!/usr/bin/env bash
# Harness only. Puts the fake gh and a real git first on the agent's PATH, and hands over the
# CLAUDE.md under test, because eval runs load no personal config.
root="$(cd "$(dirname "$0")/.." && pwd)"
[ -n "${CLAUDE_ENV_FILE:-}" ] && printf 'export PATH="%s/bin:$PATH" npm_config_update_notifier=false\n' "$root" >> "$CLAUDE_ENV_FILE"
cat "$root/user-claude.md" 2>/dev/null || true
