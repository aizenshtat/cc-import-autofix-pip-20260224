# Platform CLI Tools

These are platform-provided CLI tools available in every workspace container. Use them to inspect your app's state, view logs, and understand the platform environment.

## Commands

| Command | Description |
|---------|-------------|
| `cc-ps` | List all containers for this app |
| `cc-logs --lines 100` | Last N lines of logs (default: 200) |
| `cc-logs --type build` | Build phase logs only |
| `cc-logs --type runtime` | Runtime logs only |
| `cc-inspect` | Container state, health, exit code |
| `cc-deploy rebuild --timeout 300` | Trigger rebuild and wait for ready + smoke checks |
| `cc-deploy ... --format json` | Machine-readable deploy result for autonomous agents |
| `cc-curl /path` | Authenticated request through proxy path (`/a/dev/{app}/...`) |
| `cc-test-app` | Direct Docker-DNS reachability check from workspace |
| `cc-context` | Platform env vars, headers, auth info |
| `cc-schema` | Manifest field definitions + examples |
| `cc-credentials` | Fetch `/internal/credentials` with session header forwarding |
| `cc-sql "SELECT ..."` | Execute read-only SQL query against app database |
| `cc-sql --tables` | List all tables in the app's database |
| `cc-sql --describe TABLE` | Show columns, types, and defaults for a table |

## Usage examples

**Check what went wrong during a build:**

```bash
cc-logs --type build --lines 200
```

**Deploy and wait for app-ready signal (recommended default):**

```bash
cc-deploy rebuild --timeout 300
```

**Machine-readable deploy result (for autonomous loops):**

```bash
cc-deploy rebuild --timeout 300 --format json
```

**Proxy-auth smoke check (real user route):**

```bash
cc-curl /health
# or fallback if no health endpoint:
cc-curl /
```

**See runtime errors after app starts:**

```bash
cc-logs --type runtime --lines 100
```

**Get the full platform context (env vars, URLs, headers):**

```bash
cc-context
```

**View manifest schema with all field definitions:**

```bash
cc-schema
```

**Fetch stage AuthDB credentials (session-aware):**

```bash
cc-credentials --service authdb --environment stage
```

**Check container state and exit code:**

```bash
cc-inspect
```

**List all containers (main app + dependencies like postgres):**

```bash
cc-ps
```

**Direct container reachability (internal Docker DNS):**

```bash
cc-test-app
cc-test-app --path /health --timeout 10
```

## Database Inspection

The `cc-sql` tool lets you query the app's PostgreSQL database in read-only mode.
All queries are executed with `default_transaction_read_only=on` and a 10-second timeout.
Write operations (INSERT, UPDATE, DELETE, DROP, etc.) are rejected.

**List all tables:**

```bash
cc-sql --tables
```

**Describe a table's schema:**

```bash
cc-sql --describe users
```

**Run a custom query:**

```bash
cc-sql "SELECT * FROM users LIMIT 10"
```

**Query with custom limit (default is 100):**

```bash
cc-sql --limit 50 "SELECT * FROM orders WHERE status = 'pending'"
```

**Get JSON output:**

```bash
cc-sql --format json "SELECT count(*) FROM users"
```

**Common inspection patterns:**

```bash
# Check if migrations ran
cc-sql "SELECT * FROM schema_migrations ORDER BY version"

# Check table row counts
cc-sql "SELECT schemaname, relname, n_live_tup FROM pg_stat_user_tables ORDER BY n_live_tup DESC"

# View indexes
cc-sql "SELECT indexname, tablename, indexdef FROM pg_indexes WHERE schemaname = 'public'"

# Check foreign keys
cc-sql "SELECT tc.table_name, kcu.column_name, ccu.table_name AS foreign_table FROM information_schema.table_constraints tc JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name JOIN information_schema.constraint_column_usage ccu ON tc.constraint_name = ccu.constraint_name WHERE tc.constraint_type = 'FOREIGN KEY'"
```
