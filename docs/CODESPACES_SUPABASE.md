# Temporary demo: GitHub Codespaces + Supabase

Status: repository setup prepared; no real Codespace or Supabase project deployed yet.
The configured GitHub integration rejected creation: "you cannot create codespaces with
that repository". Create the Codespace through your own GitHub account. Codespaces usage
is subject to your account's included allowance/billing and organization policies.

## What runs where
- Supabase: a NEW dedicated project's PostgreSQL database, accessed by a restricted role.
- Codespaces: pinned Odoo Community image, our addons and a retained Odoo filestore volume.
- GitHub forwarded port: temporary HTTPS demo URL while that Codespace is running.
- Odoo handles authentication/CRM/stock. Supabase Auth/API keys/Storage do not replace them.

The Data API is not needed. Odoo's files are NOT stored in Supabase Storage automatically.
The named Docker volume survives ordinary container rebuilds/stops, but deleting the
Codespace can delete it. PostgreSQL backups alone are not a complete Odoo backup.
Use one Codespace/filestore per database; do not connect two unrelated filestores to it.

## 1. Create the Supabase project
Create a dedicated fictional-demo project in your own Supabase account. Use the free
plan if suitable; do not upgrade for this demo without checking its limits/costs. Save
the project administrator's database password securely. Do not paste it into chat/Git.
Do not reuse a project containing another application or real customer data.

Disable the project's Data API in its settings. Odoo requires the public schema; its
business tables must not be accessible through Supabase's anon/authenticated API roles.
Our launcher also checks those table privileges before serving the application.

## 2. Provision the Odoo database role
In that project's SQL Editor, create a separate login role. Replace the placeholder in
the editor only, using a different unique password from the project administrator:

```sql
CREATE ROLE jewelos_odoo LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
  NOREPLICATION NOBYPASSRLS PASSWORD 'REPLACE_WITH_A_NEW_UNIQUE_PASSWORD';
```

Run deploy/supabase-bootstrap.sql in the SQL Editor. It grants public-schema creation,
prepares pg_trgm in public and revokes default API-role access to Odoo's new objects.
If pg_trgm already exists outside public, stop and inspect the dedicated project before
relocating it. The launcher refuses an unsuitable schema instead of editing Odoo core.
No CREATE DATABASE privilege is required: Odoo uses this dedicated project's postgres DB.

## 3. Configure GitHub Codespaces secrets
In your GitHub Codespaces settings, create secrets granting access only to this repository:

| Name | Value |
|---|---|
| SUPABASE_DB_HOST | Hostname from Supabase Connect → Session pooler, without URL/user/password/port |
| SUPABASE_DB_USER | jewelos_odoo.PROJECT_REF for the session pooler |
| SUPABASE_DB_PASSWORD | The new jewelos_odoo role password, not an API key |
| SUPABASE_DB_PORT | Optional; 5432 is the default and required here |
| SUPABASE_DB_NAME | Optional; postgres is the default and required here |
| SUPABASE_CA_CERT | Optional PEM certificate from Supabase's database SSL settings if system trust does not validate the endpoint |

Use **session mode on port 5432**, not transaction mode on 6543. Direct connections also
work with user jewelos_odoo if your Codespace can reach the endpoint's IPv6/IPv4 address.
Certificate and hostname verification remain enabled; do not work around a trust failure
with sslmode=disable/require or an insecure flag. Supabase controls its PostgreSQL version;
our isolated compatibility test uses PostgreSQL 16, not a claim about your new project's version.

## 4. Create and start the Codespace
On GitHub open bhansalijainam/jewelos, select branch sprint1/jewelry-demo, then Code →
Codespaces → create a Codespace for that branch. The .devcontainer configuration builds
the pinned Odoo image with addons and asks for at least 2 CPUs / 4 GB RAM.

Startup reads the secrets. If they are missing, it prints their names and starts no Odoo
server; the editor remains usable. Add the secrets and stop/restart the Codespace so its
environment is refreshed. You can then run:

```bash
python3 scripts/codespaces_demo.py start
python3 scripts/codespaces_demo.py status
```

The first successful start checks the empty schema/role/extension, initializes both
addons, seeds fictional data, rotates the initial administrator password, verifies that
API roles cannot access the new tables, then starts Odoo as its unprivileged Linux user.
It validates Odoo 18, default admin rejection, salesperson authentication and a ring/image.
An interrupted first bootstrap can resume with its retained generated credentials.

Subsequent starts preserve existing accounts/data and reuse the filestore. A missing
volume/credentials file or changed database target causes a stop, not an account reset.
Inspect the private /var/lib/odoo/jewelos-runtime/odoo.log locally on a failure; do not
paste unredacted logs or credentials into chat. This launcher is for Codespaces, not the
existing local Docker development environment.

## 5. Open and share the actual link
Use the Codespaces Ports tab, port 8069, and Open in Browser. Use its generated HTTPS URL;
no URL is claimed until it is actually opened and tested. Keep access private initially.
Log in using demo.sales1@example.com and demo.manager@example.com with their unique
passwords from the ignored .local/codespaces_credentials.json inside that Codespace.
Do not use admin/admin. The current Codex machine's local demo credentials are separate.

Run docs/DEMO_RUNBOOK.md through quotation, PDF, confirmation and manager delivery. After
checking HTTPS/authentication/images and the workflow, change port visibility to Public
if permitted by your account/organization and if you want to share it without GitHub login.
The URL is still protected by Odoo login; share account passwords through a secure channel.
Do not forward PostgreSQL or other ports. For a small private review, leaving the port
private is preferable and requires the viewer's authorized GitHub access.

Stopping/idle timeout makes the link unavailable. Browser requests may not count as
Codespaces editor activity. This is temporary demo hosting, not an always-on deployment.
Export/back up the database AND filestore securely before deleting the Codespace. Never
reset demo stock by rerunning the seed; use native cancellation/return as in the runbook.

## Evidence and outstanding steps
Initial source discovery failed because the launcher file did not yet exist; that
was a setup failure, not RED evidence. With its interface present, six tests failed on
unimplemented guards before implementation. The final seven deployment guard tests
executed with Python unittest, including missing credentials,
transaction-port rejection, restricted user, verified TLS configuration and private
credential reuse. These are separate from the historical 18 Odoo behavioral tests.
Real Supabase connection, Codespaces creation, public port visibility, forwarded URL,
remote PDF and remote full-flow validation remain unverified until the account/project
steps above are completed. An isolated local simulation initialized Odoo in a postgres database over verified TLS
using a non-superuser, non-CREATEDB jewelos_odoo role. The actual launcher seeded the
fixture, secured default admin access, authenticated a salesperson and read a ring/image.
Stop/start and container-recreation validation also exercised retained credentials
and the filestore. A negative test granted anon access to a fictional Odoo table;
startup refused to serve it. The grant was revoked and the recreated container passed. This is
not evidence that a real Supabase endpoint or GitHub forwarding works.

Corrected test/setup failures: the temporary PostgreSQL fixture's SQL file initially
lacked read permission; granted it read access and provisioned that isolated instance.
The first launcher shell command put the shell subcommand after server options; fixed
argument order and added a regression test. No Odoo core changes were made. The existing
local demo-data/demo-check also passed after extending the fixture's explicit database
guard; historical application test counts remain separate.

Official references inspected:
- https://supabase.com/docs/guides/database/connecting-to-postgres
- https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace
