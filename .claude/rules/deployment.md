# App Deployment & URL Structure

## App URL Structure

Apps are served at `https://{CC_DOMAIN}/a/{APP_NAME}/` (subpath). The proxy strips `/a/{APP_NAME}/` before forwarding, so the container sees requests at `/`.

Run `cc-context` to see the exact URL for your app.

## Frontend build tool configuration

**CRITICAL:** Build tools MUST use relative asset paths:
- **Vite:** `base: './'` in `vite.config.ts`
- **Create React App:** `"homepage": "."` in `package.json`
- **Webpack:** `output.publicPath: './'`

## Client-side routing

Client-side routers MUST set basename using the platform-injected `VITE_APP_BASE_PATH`:

- **React Router v6:** `<BrowserRouter basename={import.meta.env.VITE_APP_BASE_PATH || '/'}>`
- **Vue Router:** `createRouter({ history: createWebHistory(import.meta.env.VITE_APP_BASE_PATH || '/') })`

## API calls from frontend

The platform injects `VITE_APP_BASE_PATH` at build time:
- Dev: `/a/dev/my-app`
- Production: `/a/my-app`
- Branch: `/a/branch/feat-x/my-app`

Use it for ALL API URLs:

```javascript
const basePath = import.meta.env.VITE_APP_BASE_PATH || '';
const api = axios.create({ baseURL: `${basePath}/api` });
// or: fetch(`${basePath}/api/endpoint`)
```

Do NOT use relative URLs like `./api` (they break under subpath routing).

## Error diagnosis

For deployment errors, run `cc-logs --lines 100` to see what happened.
Check `.claude/rules/troubleshooting.md` for the full error catalog with exit codes and runtime errors.

Log phase markers help identify where failures occurred:
- `===PHASE:building===`
- `===PHASE:installing===`
- `===PHASE:starting===`

## Autonomous deploy loop

After applying a fix, run deploy and verification yourself:

```bash
cc-deploy rebuild --timeout 300 --format json
cc-curl /health || cc-curl /
cc-test-app --path /health --timeout 10 || cc-test-app
```

Only ask the user for dashboard actions if internal deploy auth is unavailable.
