# JewelOS

Odoo Community foundation for a jewelry inventory and sales demo. Custom application
implementation is pending foundation review; jewelry-specific features are not built yet.

## Quick start
Requires Docker Engine and Compose v2, approximately 4 GB RAM and 5 GB free disk.
Images are pinned by digest in `compose.yaml`: Odoo 18.0 and PostgreSQL 16.13.

```bash
./scripts/dev.sh setup
# Edit ignored .env: choose POSTGRES_PASSWORD before first database start.
./scripts/dev.sh init
./scripts/dev.sh up
./scripts/dev.sh smoke
```

Open the Odoo UI locally on port 8069. Initial Odoo login is `admin` / `admin`;
change it immediately through Preferences before sharing a demo.
After changing it, export `ODOO_SMOKE_LOGIN` and `ODOO_SMOKE_PASSWORD` securely
in your shell before running smoke; the script passes their names, never prints values. This is a disposable,
loopback-only development environment, not a public deployment. No outgoing mail is configured.
`init` installs native CRM, Sales, and Inventory with upstream demo records disabled.
It is safe to rerun and stops the web service while updating the database.

```bash
./scripts/dev.sh logs
./scripts/dev.sh down  # Keeps database and filestore volumes.
```

PostgreSQL has no host port. Named volumes retain data; do not remove them casually.
Changing the database password in `.env` does not rotate an already-initialized volume.
Use a fresh Compose project or explicitly rotate PostgreSQL credentials for that case.
Use `docker compose -p jewelos-rehearsal ...` with the same env file for a separate rehearsal;
do not run both web services on port 8069 at once.

Custom addons belong in `addons/`; no addon is implemented in this PR.
See [PRD](docs/PRD.md), [architecture](docs/ARCHITECTURE.md),
[demo plan](docs/DEMO_PLAN.md), [backlog](docs/TASKS.md),
[ECC installation](docs/ECC_INTEGRATION.md), and [validation](docs/VALIDATION.md).
