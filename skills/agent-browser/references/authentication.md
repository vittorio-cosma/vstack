# agent-browser — authentication

State files can contain secrets in plaintext — **gitignore**, delete when done, never commit. Prefer `AGENT_BROWSER_ENCRYPTION_KEY` for encrypted storage where supported.

## Option 1: Import from running Chrome

```bash
agent-browser --auto-connect state save ./auth.json
agent-browser --state ./auth.json open https://app.example.com/dashboard
```

## Option 2: Persistent profile

```bash
agent-browser --profile ~/.myapp open https://app.example.com/login
# log in once (manual or automated)
agent-browser --profile ~/.myapp open https://app.example.com/dashboard
```

## Option 3: Session name (cookies + localStorage)

```bash
agent-browser --session-name myapp open https://app.example.com/login
# complete login
agent-browser close   # auto-saved under ~/.agent-browser/sessions/
agent-browser --session-name myapp open https://app.example.com/dashboard
```

Encrypt at rest:

```bash
export AGENT_BROWSER_ENCRYPTION_KEY=$(openssl rand -hex 32)
agent-browser --session-name secure open https://app.example.com
```

Manage: `state list`, `state show`, `state clear`, `state clean --older-than 7`.

## Option 4: Auth vault (encrypted credentials by name)

```bash
echo "$PASSWORD" | agent-browser auth save myapp \
  --url https://app.example.com/login --username user --password-stdin
agent-browser auth login myapp
```

`auth login` waits for login UI (better on SPAs). List/show/delete: `auth list`, `auth show`, `auth delete`. Vault flows still respect domain allowlist if set.

## Option 5: Manual state save/load

```bash
# after successful login
agent-browser state save ./auth.json
# later
agent-browser state load ./auth.json
agent-browser open https://app.example.com/dashboard
```

## OAuth, 2FA, cookie refresh

- **OAuth / SSO:** Often easiest with **profile** or **session-name** after one manual completion, or **auto-connect** to the user’s logged-in Chrome.
- **2FA:** Usually requires a human step once; persist with profile/session/state afterward.
- **Token refresh:** Rely on normal browser storage in profile/session; re-save state after renewal if using JSON state files.
