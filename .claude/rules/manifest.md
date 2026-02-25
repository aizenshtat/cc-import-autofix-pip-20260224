# cc-app.json Manifest & Dependencies

## cc-app.json Manifest

Place `cc-app.json` in the project root. All fields are optional (empty `{}` is valid).
Run `cc-schema` for full field definitions and examples.

### Fields

- `runtime` (string) -- `node`, `python`, `static`, `docker`, or `auto`
- `root` (string) -- Root directory relative to project root (default: `./`)
- `startCommand` (string) -- Custom start command (overrides auto-detection)
- `buildCommand` (string) -- Build command to run before starting
- `port` (integer 1-65535) -- Port the app listens on (default: 3000)
- `env` (object) -- Environment variables passed to the app
- `dependencies` (object) -- Managed deps: `{"postgres": true, "redis": true, "mongodb": true}`
- `services` (object) -- Service definitions for multi-service apps
- `routing` (object) -- URL path routing for multi-service apps

Run `cc-schema` for the schema URL and full field validation rules.

**Example (Node.js):**

```json
{
  "runtime": "node",
  "startCommand": "npm start",
  "port": 3000
}
```

**Example (Full-stack Python + React + PostgreSQL):**

```json
{
  "runtime": "python",
  "buildCommand": "cd frontend && npm install && npm run build && cd ../backend && pip install -r requirements.txt && alembic upgrade head",
  "startCommand": "cd backend && uvicorn app.main:app --host 0.0.0.0 --port 3000",
  "port": 3000,
  "dependencies": {"postgres": true}
}
```

### Critical guidance for full-stack apps (frontend + backend)

- `buildCommand` MUST include the frontend build step (`npm install && npm run build`)
- The platform injects `VITE_APP_BASE_PATH` before `buildCommand` runs -- so it gets baked into the Vite bundle
- Backend should serve frontend's built files (e.g., FastAPI `StaticFiles` mounting `frontend/dist`)
- Vite MUST include `base: './'` in `vite.config.ts`
- Backend reads user identity from `X-User-Email` header -- no auth code needed
- `DATABASE_URL` is platform-injected -- do NOT set it in `env`
- If you skip the frontend build in `buildCommand`, the frontend won't have `VITE_APP_BASE_PATH` baked in, and all API calls will break

## Dependencies

Enable in manifest: `"dependencies": {"postgres": true}`

- **PostgreSQL:** localhost:5432, user=postgres, password=postgres, db=app_db
  - Platform-injected `DATABASE_URL` format: `postgresql://postgres:postgres@127.0.0.1:5432/app_db?sslmode=disable`
  - **For asyncpg/SQLAlchemy async:** You MUST transform the URL at startup:
    ```python
    raw_url = os.environ.get("DATABASE_URL", "postgresql://localhost:5432/app_db")
    DATABASE_URL = raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    DATABASE_URL = DATABASE_URL.replace("sslmode=disable", "ssl=disable")
    ```
  - Do NOT hardcode `DATABASE_URL` in env -- the platform injects it automatically
  - Do NOT set a default with `postgresql+asyncpg://` -- the env var will override it with `postgresql://`
- **Redis:** localhost:6379, no password
- **MongoDB:** localhost:27017, no auth

### Database schema setup

The database starts EMPTY -- your app MUST create its own schema:
- Python: `alembic upgrade head`, or `CREATE TABLE IF NOT EXISTS` at startup
- Node: `npx prisma migrate deploy`, or `knex migrate:latest`
- Embed migration in startCommand: `"alembic upgrade head && uvicorn app.main:app ..."`
- Alternatively, embed in buildCommand (postgres is available during build phase)
- Use `DATABASE_URL` from env -- do NOT hardcode connection strings

### Common pitfalls

- **DATABASE_URL format mismatch:** The platform injects `postgresql://...` but SQLAlchemy async needs `postgresql+asyncpg://...`. You MUST transform it (see above). asyncpg also uses `ssl=disable` not `sslmode=disable`.
- **asyncpg multi-statement SQL:** asyncpg cannot execute multiple SQL statements in one call. Split your init SQL:
  ```python
  # BAD: will crash with "cannot insert multiple commands into a prepared statement"
  await conn.execute(text("CREATE TABLE ...; CREATE INDEX ...;"))

  # GOOD: execute each statement separately
  for stmt in ["CREATE TABLE ...", "CREATE INDEX ..."]:
      await conn.execute(text(stmt))
  ```
- **ORM async engines:** Use async variants (`create_async_engine`, not `create_engine` for SQLAlchemy async)
- **Database at startup:** Add retry/wait logic -- DB may still be initializing on first boot
- **Container port binding:** App MUST bind to `0.0.0.0`, not `localhost` or `127.0.0.1`
- **Frontend asset paths:** `base: './'` in vite.config, use `VITE_APP_BASE_PATH` env var for API calls
- **bcrypt compatibility:** `passlib[bcrypt]` + `bcrypt>=4.1` crashes. Fix: add `bcrypt<4.1` to requirements.txt
