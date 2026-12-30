# Hosted demo on Render (one-click Blueprint)

Status, 2026-11-16: blueprint and launcher prepared and verified in a local Render-like
simulation (below). No Render account, service or public URL has been created by the
engineering session; the account owner completes the steps here. Fictional data only.

## What gets created
`render.yaml` defines:
- **jewelos-demo** web service built from `deploy/Dockerfile` (pinned Odoo 18 image plus
  our two addons). Its default command, `deploy/hosted_entrypoint.py`, initializes an empty
  database once, seeds the fictional 15/10/12/3 fixture, updates the addons on every later
  deploy, then serves Odoo on Render's `$PORT` in proxy mode behind Render's HTTPS.
- **jewelos-db** managed PostgreSQL 16 (non-superuser owner role `jewelos_odoo`).
- Six generated secrets: `ODOO_ADMIN_PASSWORD`, `ODOO_MASTER_PASSWORD`,
  `DEMO_MANAGER_PASSWORD`, `DEMO_SALES1_PASSWORD`…`DEMO_SALES3_PASSWORD`.

Product images and other attachments are stored in PostgreSQL (`ir_attachment.location=db`),
so no persistent disk is needed and redeploys keep images. The database manager and
database listing are disabled. Default `admin/admin` never works on the hosted instance.

## Steps (account owner, ~10 minutes)
1. Sign in at render.com and connect GitHub with access to `bhansalijainam/jewelos`.
2. New → **Blueprint** → choose this repository and the branch containing `render.yaml`
   → Apply. Review the plans first: the web service uses **Standard** (2 GB RAM) because
   Odoo is routinely OOM-killed on 512 MB plans; the database uses `basic-256mb`.
   These are paid resources; check current Render pricing and delete them after the demo.
3. Wait for the first deploy. The log shows, in order:
   `[jewelos] empty database: installing…`, `[jewelos] demo accounts secured`,
   `[jewelos] starting Odoo at https://<service>.onrender.com`. First boot takes ~2–4 minutes.
4. Open the service URL. Log in as `demo.sales1@example.com` and `demo.manager@example.com`
   using the values under service → Environment. Share passwords through a secure channel.
5. Run the client walkthrough in [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md).

Optional Shopify connection: set `SHOPIFY_SHOP`, `SHOPIFY_ACCESS_TOKEN`, `SHOPIFY_API_SECRET`
(and `SHOPIFY_LOCATION_ID`) in Environment; see [SHOPIFY.md](SHOPIFY.md).

Fictional demo data, including the "Fictional Showroom" POS and the two demo repairs, is seeded
on the **first boot only**. Redeploying onto an existing database installs new apps (for
example `jewelry_pos` and `jewelry_repair`) but does not add that demo data. Create a POS
configuration in Point of Sale → Configuration if needed.

To rotate a password, edit its env var and redeploy: the launcher re-applies all five on
each boot. To use a custom domain, add it in Render and set `PUBLIC_URL=https://…`.
To stop sharing, suspend the web service; delete both resources when finished.

## Other Docker hosts (Railway, Fly.io, a VM)
The same image works anywhere with `DATABASE_URL` (non-superuser owner of a dedicated
database), the five demo password variables, optional `ODOO_MASTER_PASSWORD`, `PORT`,
`PUBLIC_URL` (https) and `DB_SSLMODE` (`prefer` default; `require`/`verify-*` for external
endpoints; `disable` is refused). Terminate HTTPS at the platform; never expose plain HTTP.

## Verification executed 2026-11-16 (Render-like local simulation)
- `python3 -m unittest tests.test_hosted_entrypoint tests.test_codespaces_config`:
  RED first (10 errors, launcher module absent — a missing-module RED, noted honestly),
  then 17 passed, 0 failed.
- Fresh PostgreSQL 16 database owned by a NOSUPERUSER/NOCREATEDB role; image run with
  generated secrets, `PORT=10000`, `RENDER_EXTERNAL_URL` and no Odoo volume:
  first boot healthy (`/web/health`); Odoo 18.0-20260926; `admin/admin` rejected; all five
  accounts authenticate; fixture 15 products / 10 customers / 12 enquiries; ring image
  present; `ir_attachment.location=db` with 0 filestore-backed attachments;
  `web.base.url` frozen to the HTTPS URL; database manager disabled and `db.list` denied.
- Redeploy in a brand-new container with a rotated `DEMO_SALES1_PASSWORD`: addon update
  path ran, the rotated password authenticated, images and fixture survived.
- Playwright (salesperson): login, inventory list, Jewelry tab, pipeline, enquiry with
  linked pieces and an unsaved quotation rendered with 0 page errors.
- Development stack: `scripts/dev.sh test` 18 tests, 0 failed, 0 errors after the
  view-label change; `demo-check` passed.

Not verified: an actual Render account deploy, Render's TLS/hostname, real Render memory
behavior, or a remote quotation PDF/delivery flow. Record those when the owner deploys.
