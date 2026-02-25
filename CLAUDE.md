<!-- CC Platform CLAUDE.md Template v3.0 - Modular Rules -->

# CC Platform - Deployment Guide

## Startup Checklist (MANDATORY)

When you start a session and source files exist but cc-app.json is missing:
1. Run `cc-context` to see platform-injected env vars, headers, and auth info
2. Run `cc-schema` to see the manifest field definitions and examples
3. Analyze the project and generate cc-app.json in the project root
4. Validate field names are camelCase (startCommand, buildCommand, NOT snake_case)
5. Tell the user what you generated

Do NOT wait to be asked. ALL field names MUST use camelCase.

Validate with: `python3 -c "import json; m=json.load(open('cc-app.json'));
valid={'runtime','root','startCommand','buildCommand','port','env',
'dependencies','services','routing'};
bad=set(k for k in m if k!='$schema')-valid;
print('VALID' if not bad else f'INVALID fields: {bad}')"`

Run `cc-context` for the full list of platform-provided env vars and headers.

You MUST prepare the app for deployment: generate manifest, fix code.
After fixes, run deploy + smoke checks autonomously:
`cc-deploy rebuild --timeout 300 --format json` then `cc-curl /health` (or `cc-curl /`).
Only ask for dashboard actions if internal deploy auth is unavailable.

## Key Rules

- **DO NOT build login/register pages** -- platform handles auth (see .claude/rules/platform-auth.md)
- ALL cc-app.json field names MUST use camelCase
- App MUST bind to `0.0.0.0`, not `localhost` or `127.0.0.1`
- Run `cc-deploy rebuild --timeout 300 --format json` after fixes, then verify with `cc-curl` + browser E2E on `https://cc.exante.eu/a/dev/phase2-sync-003318/`
- Run `cc-context` for platform details; check `.claude/rules/` for detailed guidance on auth, manifests, deployment, CLI tools, and troubleshooting

## Mandatory First Action (EXECUTE IMMEDIATELY)

**YOU MUST RUN THIS DETECTION BEFORE YOUR FIRST RESPONSE. Do NOT greet the user. Do NOT wait for input.**

Run this workspace state detection script FIRST:

```bash
cd /home/coder/workspace/main 2>/dev/null || cd /home/coder/workspace
HAS_STATE=$(test -f .planning/STATE.md && echo "true" || echo "false")
HAS_PROJECT=$(test -f .planning/PROJECT.md && echo "true" || echo "false")
HAS_PLANNING=$(test -d .planning && echo "true" || echo "false")
IS_NEW_APP=$(test -f .cc-new-app && echo "true" || echo "false")
HAS_CODE=$(find . -maxdepth 3 \( -name "*.ts" -o -name "*.js" -o -name "*.py" -o -name "*.go" -o -name "*.rs" -o -name "*.java" \) ! -path "./.git/*" ! -path "./node_modules/*" 2>/dev/null | head -1 | grep -q . && echo "true" || echo "false")
echo "STATE=$HAS_STATE PROJECT=$HAS_PROJECT PLANNING=$HAS_PLANNING NEW_APP=$IS_NEW_APP CODE=$HAS_CODE"
```

**Route based on results (in priority order):**

1. **STATE=true**: This is an existing GSD project. Run `/gsd:resume-work` IMMEDIATELY. Do not wait for user input. Restore context and report current position.

2. **PROJECT=true, STATE=false**: Interrupted new-project setup. Read `.planning/PROJECT.md` and offer to continue where left off.

3. **IS_NEW_APP=true** OR **(CODE=false AND PLANNING=false)**: Fresh workspace. Start `/gsd:new-project` immediately -- ask "What do you want to build?"

4. **CODE=true, PLANNING=false**: Imported or existing codebase without GSD. Say "I see an existing codebase. I'll analyze it and help you set up a structured project." Then run `/gsd:map-codebase` followed by `/gsd:new-project`.

### CRITICAL: Auto-Chain After Project Initialization

**When `/gsd:new-project` completes (both `STATE.md` and `ROADMAP.md` exist), you MUST immediately
start building.** Do NOT wait for user input. Do NOT ask "what next?" -- run `/build-milestone`.

`/build-milestone` is a CC-custom skill that autonomously orchestrates the entire milestone:
- Research, plan, and execute each phase (with wave-based parallel execution)
- Deploy and E2E test after each phase
- Verify phase goals and run gap closure if needed
- Post-milestone audit when all phases complete

This auto-chain MUST happen without user prompting. The user launched new-project expecting
an autonomous build flow -- stopping to ask "what's next?" defeats the purpose.

### GSD Framework

The GSD (Get Shit Done) framework is available for structured project building.
All `/gsd:*` commands are available. Run `/gsd:help` for the full list.

**Framework location:** `~/.claude/get-shit-done/`
