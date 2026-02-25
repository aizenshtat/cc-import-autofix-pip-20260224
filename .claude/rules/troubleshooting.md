# Troubleshooting Guide

## Exit Codes

When a container exits with a non-zero code, check `cc-inspect` for the exit code and use this reference:

| Exit Code | Meaning | Action |
|-----------|---------|--------|
| **137** | Out of memory (OOM kill) | Reduce build complexity, split build steps, check if Tailwind/Vite is doing unnecessary work. Platform has increased memory limits but very large builds may still hit them. |
| **1** | Generic crash | Run `cc-logs --type runtime --lines 100` to see the stack trace (includes app stderr). Fix the error in your code. |
| **3** | Startup crash (Python) | App started but crashed during init (e.g., DB migration failure). Check `cc-logs --type runtime` for the Python traceback in the "App Stderr" section. |
| **126** | Permission denied | Check file permissions on the startCommand binary. Ensure it is executable (`chmod +x`). |
| **127** | Command not found | Check that startCommand exists and dependencies are installed. Verify the binary/script path is correct. |
| **143** | SIGTERM (graceful shutdown) | Container was stopped by the platform (idle cleanup or redeploy). This is normal -- not an error. |

## Common Runtime Errors

### EADDRINUSE

Port conflict. Ensure `port` in cc-app.json matches what your app actually listens on. Do not hardcode the port -- use `process.env.PORT` (Node.js) or `os.environ['PORT']` (Python).

### MODULE_NOT_FOUND / ModuleNotFoundError

Missing dependency. Ensure `buildCommand` includes `npm install` or `pip install -r requirements.txt`. Check that the module name is spelled correctly in imports.

### connection refused on DATABASE_URL

Postgres is still starting (supervisord mode). Add retry/backoff logic to your database connection. Postgres takes 5-10 seconds to initialize after container start.

```python
# Python retry example
import time, asyncpg

for attempt in range(5):
    try:
        conn = await asyncpg.connect(os.environ["DATABASE_URL"])
        break
    except (ConnectionRefusedError, asyncpg.CannotConnectNowError):
        time.sleep(2)
```

### VITE_APP_BASE_PATH undefined

Frontend build ran before the entrypoint set the env var. Ensure `buildCommand` includes the frontend build step (not just backend deps). The platform injects `VITE_APP_BASE_PATH` before `buildCommand` runs.

### 404 on API calls from frontend

Frontend base path not baked in. Check that `buildCommand` includes `npm run build` so `VITE_APP_BASE_PATH` gets compiled into the bundle. Without this, the frontend makes requests to wrong paths.

### 401 on /internal/credentials

Session header missing. Backend must forward `X-CC-Session-ID` from the incoming request headers when calling the credentials API. See `.claude/rules/platform-auth.md` for examples.
From workspace terminal, prefer `cc-credentials --service authdb --environment stage` to validate session forwarding quickly.

## Debugging Commands

Use these commands to diagnose issues:

```bash
# See what happened during build
cc-logs --type build --lines 200

# See runtime errors after app starts
cc-logs --type runtime --lines 100

# Check exit code, health status, deployment phase
cc-inspect

# List all containers (app + dependencies)
cc-ps
```

## Log Phase Markers

Logs contain phase markers that help identify where failures occurred:

- `===PHASE:building===` -- dependency installation and build step
- `===PHASE:installing===` -- system package installation
- `===PHASE:starting===` -- app startup

Search for the phase marker just before the error to narrow down the failure stage.

## After Fixing

After fixing the issue in your code:
1. Verify the fix addresses the root cause (not just the symptom)
2. Run `cc-deploy rebuild --timeout 300 --format json` yourself
3. Verify proxy path with `cc-curl /health` (or `cc-curl /`)
4. Verify direct container path with `cc-test-app --path /health` (or `cc-test-app`)
5. Monitor logs with `cc-logs --lines 50` to confirm clean startup

Only ask the user for dashboard actions if internal deploy auth is unavailable.
