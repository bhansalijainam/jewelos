# Launch checklist (fictional demo)

Two things go live:
- the **website** (`website/`, static, on Vercel);
- the **JewelOS app** (Odoo, on Render via `render.yaml`).

This is a demo launch with fictional data. It is not a production rollout with real customers
(see AGENTS.md). Run `scripts/launch_check.py` against each live URL and paste its output
under Evidence.

## 1. Website on Vercel
- [ ] **Book a demo address:** replace `CONTACT_EMAIL` in `website/index.html` with the
      public address that should receive demo requests. The launch check fails until this
      is done.
- [ ] Deploy `website/` as a static site (no build step). `vercel.json` adds:
  - security headers: CSP, HSTS, nosniff, Referrer-Policy and Permissions-Policy;
  - a week of image caching.
- [ ] Optional: add a custom domain in Vercel → Domains. Vercel provisions HTTPS.
- [ ] `python3 scripts/launch_check.py site https://<site>` prints **READY**.
- [ ] Look at it on a phone. Check that the "Book a demo" button opens a new email.

## 2. App on Render
- [ ] Render → New → Blueprint → `bhansalijainam/jewelos`, branch `main`. Review the
      paid plans before you apply them.
- [ ] Leave the `SHOPIFY_*` variables empty until the Shopify dev store exists
      (SHOPIFY_STORE_SETUP.md).
- [ ] First deploy log shows these lines in order:
  - "empty database: installing";
  - "demo accounts secured";
  - "starting Odoo at https://…".
- [ ] Run this; it should print **READY**:
      `LAUNCH_CHECK_LOGIN=demo.sales1@example.com LAUNCH_CHECK_PASSWORD=… python3 scripts/launch_check.py app https://<app>`
      Put the password in the environment from Render's Environment tab; never in chat
      or Git.
- [ ] Walk through DEMO_RUNBOOK.md once on the live URL: enquiry → quotation → PDF →
      confirm → delivery → return.

## 3. Security and access
- [ ] Each demo account has its own Render-generated password, and `admin/admin` is
      rejected (checked by the script).
- [ ] The database manager and database listing are disabled (checked).
- [ ] Share logins one person at a time over a private channel. To rotate a password,
      change the Render variable and redeploy.
- [ ] Only fictional data. No real customer names, phone numbers or emails in the demo.
- [ ] Turn on Render's notifications for deploy failures. The health check is
      `/web/health` (in `render.yaml`).

## 4. Backups and rollback
- [ ] Check what backups your Render Postgres plan includes, and take a manual backup
      before the demo. Images live in the database, so the database backup is enough.
- [ ] Rollback: Render → the service → Deploys → redeploy the previous one. Website: Vercel →
      Deployments → promote the previous one.

## 5. After the demo
- [ ] Record feedback in CLIENT_DEMO_FEEDBACK.md.
- [ ] Suspend or delete the Render service and database if they are not needed, to stop charges.

## Evidence
2026-11-22, local runs of `scripts/launch_check.py`:
- **App** on the local dev stack (`--allow-http`): 8 passed, HTTPS skipped as local,
  **READY**. That covers health, login page, database manager disabled, database list
  hidden, Odoo 18, admin/admin rejected, salesperson login, and 15 pieces visible.
- **Website** on a plain local static server: **NOT READY**, as expected. The security
  headers only come from Vercel, and the contact address is still the placeholder. All
  assets loaded.
- **Website in a browser** at 1440 px light and dark, and 390 px phone: no horizontal
  overflow, all images loaded after scrolling, no page errors.

Website live (2026-12-30): **https://jewelos-website.vercel.app**. This is Vercel project
`jewelos-website`, deployed from `main` at `344d576` as a production deploy. Vercel's GitHub
app is now connected, so each merge to `main` redeploys the site.
- `launch_check.py site`: HTTPS, home page, security headers and assets pass (7 of 8).
  **NOT READY** only because the demo contact address is still `CONTACT_EMAIL`.
- Chromium at 1440 px and 390 px: 0 px horizontal overflow, 0 broken images, display font
  loaded, and 0 console, CSP or page errors.

App on Render: not deployed yet.
