# JewelOS — first customer demo slice

**Launch:** marketing site in `website/` (Vercel) and go-live steps in
[LAUNCH_CHECKLIST.md](docs/LAUNCH_CHECKLIST.md) with `scripts/launch_check.py`.

**Hosted client demo:** one-click Render Blueprint (`render.yaml`) — see
[RENDER_DEPLOY.md](docs/RENDER_DEPLOY.md). Fictional data only; generated per-account passwords.

Odoo Community 18 native UI for jewelry inventory, customer enquiries, CRM and sales.
Custom addons: `jewelry_inventory` and `jewelry_enquiry_crm`. No core changes, separate
frontend, AI inference or real customer data. Current-instance tests and rehearsal are
reported in [Sprint 1 validation](docs/SPRINT1_VALIDATION.md).

## Exact startup (engineer)
Requires Docker Engine, Compose v2, host Python 3, about 4 GB RAM / 5 GB disk.
Odoo and PostgreSQL are pinned by digest in compose.yaml. From the checkout:

```bash
cd /workspace/jewelos
./scripts/dev.sh setup
./scripts/dev.sh init
./scripts/dev.sh up
./scripts/dev.sh demo-data
./scripts/dev.sh demo-check
```

`init` installs native apps and both addons. On addon changes, explicitly update them
before restarting: `docker compose run --rm --no-deps odoo odoo -d jewelos_demo
--update jewelry_inventory,jewelry_enquiry_crm --stop-after-init --without-demo=all
--no-http` while the web service is stopped. Do not drop demo data to upgrade addons.

`setup` creates an ignored random PostgreSQL password only if .env is absent. `demo-data`
is opt-in: creates fictional fixtures and unique random account passwords in ignored
`.local/demo_credentials.json` (mode 600, directory 700). It rotates admin/admin only
if that initial credential still authenticates. Existing accounts/passwords are preserved.
If credentials were changed outside the helper, update the ignored local file securely;
do not reset user passwords by rerunning the seed. Never commit or paste credentials.

Open the local Odoo UI on port 8069. Presenter accounts: `demo.sales1@example.com`
and `demo.manager@example.com`; obtain their unique passwords locally. This remains
loopback-only development/demo, with no SMTP or public customer deployment. A public
rollout requires a separate reviewed hosting, TLS, credentials and data-handling design.

## Checks and lifecycle

```bash
./scripts/dev.sh test        # Isolated jewelos_test_sprint1 DB; actual Odoo addon tests
./scripts/dev.sh demo-check  # Auth, fixture counts, addons and sample ring availability
./scripts/dev.sh logs
./scripts/dev.sh down        # Retains database and filestore volumes
```

After seeding, use demo-check rather than the initial smoke's default admin password.
The foundation `smoke` command also accepts securely exported ODOO_SMOKE_LOGIN/PASSWORD.
Database password changes in .env do not rotate an existing PostgreSQL volume.
Live services need restarting in new cloud tasks; fresh-task restoration is unverified.

Optional browser validation needs existing Node/Playwright and Chromium, not application
infrastructure: `node scripts/browser_demo_check.cjs` checks read/display and opens an
unsaved quotation. With `--create-enquiry --sale`, it creates fictional rehearsal records
and confirms a sale; `node scripts/browser_delivery_check.cjs` validates the identified
handover and quotation PDF. Then `python3 scripts/return_rehearsal.py` performs a guarded
native return and `./scripts/dev.sh demo-check` verifies the primary ring is available.
Do not run sale/delivery/return helpers against customer or production data.

See [demo runbook](docs/DEMO_RUNBOOK.md), [client questions](docs/CLIENT_DEMO_FEEDBACK.md),
[PRD](docs/PRD.md), [architecture](docs/ARCHITECTURE.md), [backlog](docs/TASKS.md) and
[ECC integration](docs/ECC_INTEGRATION.md). Foundation evidence remains in VALIDATION.md.

Shareable-demo deployment preparation and current hosting prerequisites are in
[DEMO_DEPLOYMENT.md](docs/DEMO_DEPLOYMENT.md).
[REA assessment](docs/REA_ASSESSMENT.md) explains why REA is optional research tooling,
with no feature/runtime integration for this demo.

For the selected temporary hosting path, use
[Codespaces + Supabase](docs/CODESPACES_SUPABASE.md). The .devcontainer configuration
starts Odoo only when the required secure database settings are present.
