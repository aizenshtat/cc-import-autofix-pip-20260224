# Platform Authentication & Credentials

## Authentication (Platform-Handled)

**DO NOT build login/register pages, JWT tokens, or session management.**
The platform handles all authentication. Every request to your app includes:

| Header | Value | Description |
|--------|-------|-------------|
| `X-User-Email` | User's email | Current authenticated user |
| `X-CC-Session-ID` | Session token | For platform API callbacks |

Read the user's identity from the request header:

```python
# FastAPI
@app.get("/api/me")
def get_me(request: Request):
    email = request.headers.get("X-User-Email", "anonymous")
    return {"email": email}
```

```javascript
// Express
app.get('/api/me', (req, res) => {
  const email = req.headers['x-user-email'] || 'anonymous';
  res.json({ email });
});
```

For per-user data, use X-User-Email as the user identifier (e.g., foreign key in your database).
No password hashing, no auth middleware, no token refresh logic needed.

## Credential Headers (Automatic Injection)

If your app needs service credentials, declare them in `cc-app.json` and the platform injects tokens as request headers automatically -- no API calls needed.

**cc-app.json:**
```json
{
  "runtime": "python",
  "port": 3000,
  "credentials": ["authdb", "jira"]
}
```

**Injected headers:**

| Service | Header | Value |
|---------|--------|-------|
| `authdb` | `X-AuthDB-Token` | OAuth access token (auto-refreshed) |
| `jira` | `X-Jira-Token` | User's personal JIRA token |
| `confluence` | `X-Confluence-Token` | User's personal Confluence token |
| `gemini` | `X-Gemini-Key` | Shared Gemini API key |
| `marketdata` | `X-MarketData-Key` | `api_key:api_secret` format |

**Backend usage (Python):**
```python
@app.get("/api/data")
async def get_data(request: Request):
    token = request.headers.get("X-AuthDB-Token")
    if not token:
        return {"error": "Not authenticated or AuthDB not linked"}
    # Use token directly for external API calls
```

**Backend usage (Node.js):**
```javascript
app.get('/api/data', (req, res) => {
  const token = req.headers['x-authdb-token'];
  if (!token) return res.status(401).json({ error: 'Not authenticated' });
  // Use token directly
});
```

**Important:**
- Headers are only injected for **authenticated HTTP requests** (valid session cookie)
- If a user hasn't configured a service token (e.g., Jira), that header is simply omitted
- **WebSocket** connections do NOT receive credential headers -- use `/internal/credentials` for WebSocket apps
- The `/internal/credentials` API still works for backward compatibility and edge cases

## Platform Services & Credentials (API Fallback)

> **Prefer credential header injection above for HTTP apps.** Use this API approach for WebSocket apps, background tasks, or when you need the full credential response object.

Apps can retrieve credentials for external services via the platform credentials API.
The platform authenticates these requests using the user's session.

**Endpoint:** `GET https://{CC_DOMAIN}/internal/credentials?service=SERVICE_NAME`
Use the `CC_DOMAIN` environment variable (injected into all containers) to build this URL.
For manual checks inside a workspace container, use `cc-credentials` (it forwards `X-CC-Session-ID` automatically from `~/.claude/.cc_session`).

| Service | Returns | User Setup Required |
|---------|---------|---------------------|
| `authdb` (default) | OAuth access_token + refresh_token | Link internal account in Settings |
| `jira` | Personal access token | Configure in Settings |
| `confluence` | Personal access token | Configure in Settings |
| `gemini` | API key | None (platform-configured) |
| `marketdata` | API key + secret | None (platform-configured) |

### How credential fetching works

When a user visits your app, the platform proxy injects `X-CC-Session-ID` into the request headers.
Your **backend** must forward this header when calling the credentials API.

**IMPORTANT:** The credential URL MUST be an absolute URL (`https://...`), NOT a relative path.
The `CC_DOMAIN` environment variable is injected into all app containers.

**Backend usage (Python -- FastAPI):**

```python
import httpx, os

CC_DOMAIN = os.environ.get("CC_DOMAIN", "cc.exante.eu")
CREDENTIALS_URL = f"https://{CC_DOMAIN}/internal/credentials"

@app.get("/api/data")
async def get_data(request: Request):
    session_id = request.headers.get("X-CC-Session-ID")
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{CREDENTIALS_URL}?service=authdb",
            headers={"X-CC-Session-ID": session_id},
        )
        token = resp.json()["credentials"]["access_token"]
    # Use token for external API calls
```

**Backend usage (Node.js -- Express):**

```javascript
const CC_DOMAIN = process.env.CC_DOMAIN || 'cc.exante.eu';
const CREDENTIALS_URL = `https://${CC_DOMAIN}/internal/credentials`;

app.get('/api/data', async (req, res) => {
  const sessionId = req.headers['x-cc-session-id'];
  const resp = await fetch(`${CREDENTIALS_URL}?service=authdb`, {
    headers: { 'X-CC-Session-ID': sessionId }
  });
  const { credentials } = await resp.json();
  // credentials.access_token is the OAuth token
});
```

**Frontend usage (browser):** Can also fetch directly -- the browser cookie provides auth:

```javascript
const resp = await fetch('/internal/credentials?service=gemini');
const { credentials } = await resp.json();
// credentials.api_key is the Gemini API key
```

### Key rules

- Backend code MUST use absolute URL with `CC_DOMAIN` env var: `https://{CC_DOMAIN}/internal/credentials`
- Backend code MUST forward `X-CC-Session-ID` from the incoming request headers
- Frontend code CAN use relative URL `/internal/credentials` (browser cookie handles auth)
- Credentials are per-user -- only available within a user's request context (not in background tasks)
- If a service returns 404, the user needs to configure their token in the platform Settings page
- Credential failures expose structured error codes in the response detail (`missing_session`, `invalid_session`, `account_not_linked`)

### Platform-injected environment variables

These env vars are available in ALL deployed app containers (run `cc-context` for the full list):

| Variable | Example | Description |
|----------|---------|-------------|
| `PORT` | `3000` | Port your app should listen on |
| `APP_NAME` | `hot-leads` | App identifier |
| `CC_DOMAIN` | `cc.exante.eu` | Platform domain (use for credential URL) |
| `NODE_ENV` | `production` | Environment mode |
| `VITE_APP_BASE_PATH` | `/a/hot-leads` | Frontend subpath (build-time only) |
| `DATABASE_URL` | `postgresql://...` | If postgres dependency enabled |
| `REDIS_URL` | `redis://...` | If redis dependency enabled |

## E2E Testing with Browser

The workspace Chrome browser (visible in Xpra) is pre-authenticated with your
platform session. Playwright MCP connects to it via CDP, so you can test deployed
apps through the full proxy auth path -- no login steps needed.

**How it works:**
- The Xpra Chrome has `--remote-debugging-port=9222` and a pre-planted `cc_session` cookie
- Playwright MCP connects via `--cdp-endpoint http://localhost:9222`
- When you navigate to your app's preview URL, the cookie authenticates the request
- The proxy injects `X-User-Email` and credential headers as it would for a real user
- The user can see everything the agent does in the Xpra browser window

**Testing your app:**
```
# Navigate to your dev preview (browser_navigate)
https://{CC_DOMAIN}/a/dev/{APP_NAME}/

# Use any Playwright MCP tool -- the browser is already authenticated
browser_navigate -> browser_snapshot -> browser_click -> verify behavior
```

**Key points:**
- This is the same Chrome visible in Xpra -- user can watch and interact
- If you get a login redirect, the session token may not be ready yet -- wait a few seconds and retry
- Check `/tmp/.agent-chrome-ready` sentinel file to confirm the cookie was injected
- Cookie domain matches `CC_DOMAIN` env var with leading dot for subdomain matching

## cc-curl -- Authenticated HTTP Testing

`cc-curl` sends authenticated HTTP requests to deployed apps through the full
proxy auth path. Use it for quick API testing without opening a browser.

**Usage:**
```bash
# GET request to dev preview
cc-curl /api/tasks

# POST with JSON body
cc-curl -X POST --json '{"title": "test"}' /api/tasks

# Other HTTP methods
cc-curl -X PUT --json '{"done": true}' /api/tasks/1
cc-curl -X DELETE /api/tasks/1

# Target production deploy
cc-curl --prod /api/tasks

# Target branch preview
cc-curl --branch feature-x /api/tasks

# Pass any curl flags
cc-curl -v /api/tasks           # Verbose output
cc-curl -s /api/tasks | jq .    # Silent + format JSON
```

**How it works:**
- Reads session token from `~/.claude/.cc_session`
- Sends requests as `https://{CC_DOMAIN}/a/dev/{APP_NAME}/path`
- Attaches `cc_session` cookie for proxy authentication
- The proxy adds `X-User-Email` and credential headers to the forwarded request

**When to use cc-curl vs browser:**

| Scenario | Tool |
|----------|------|
| Quick API response check | `cc-curl` |
| Form submission / UI flow | Browser (Playwright MCP) |
| Testing response headers | `cc-curl -v` |
| Testing visual rendering | Browser (screenshot) |
| Load testing / scripting | `cc-curl` in a loop |
