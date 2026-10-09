# JewelOS engineering instructions

## Review gate
This is the foundation phase. Do not implement custom application models, views,
business logic, or demo seed data until the user explicitly approves the foundation.
Foundation review does not authorize merging or production deployment.

## Scope and constraints
- Build on Odoo Community 18 native web UI, CRM, Sales, and Inventory.
- Never modify Odoo core. Put all custom code in `addons/`.
- No separate frontend, speculative AI features, real customer data, or extra services.
- Use Odoo ORM and native access controls; avoid raw SQL and broad `sudo()`.
- Use synthetic contacts with reserved example.com addresses.
- Preserve pinned container digests. Never commit `.env`, credentials, database dumps,
  or filestore contents. The environment is for local development/demo only.
- Use the existing checkout; cloud tasks are isolated already. Do not create a worktree
  unless the user requests one.

## Canonical context
Read `docs/PRD.md`, `docs/ARCHITECTURE.md`, and the active task in `docs/TASKS.md`.
`docs/DEMO_PLAN.md` owns the rehearsal; `docs/CLIENT_FEEDBACK.md` owns feedback.
`docs/VALIDATION.md` records executed checks and blockers.

## Skills
Codex discovers repository skills at `.agents/skills/*/SKILL.md` on a new session.
Use `$jewelos-planning`, `$python-patterns`, `$jewelos-tdd`, `$python-testing`,
`$jewelos-review`, and `$jewelos-docs` when relevant. See `docs/ECC_INTEGRATION.md`.
Odoo conventions override generic pytest/framework examples: use Odoo
`TransactionCase`, `Form`, and `HttpCase` with Odoo's own test runner for addons.
Do not install upstream ECC wholesale or enable hooks, MCP servers, or extra agents.

## Development and evidence
Use `scripts/dev.sh setup`, `scripts/dev.sh init`, `scripts/dev.sh up`, and
`scripts/dev.sh smoke`; see README for credentials and lifecycle.
After approval, implement one backlog item per small PR, with RED/GREEN evidence
for business behavior. Test ACLs as non-admin users. Record actual test counts,
skips, failures and commands; a zero-test run is not a pass.
Inspect diffs before commits; update affected docs. Never claim a test ran when it did not.
