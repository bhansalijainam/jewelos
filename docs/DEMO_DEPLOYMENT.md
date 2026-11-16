# Shareable demo deployment

Update, 2026-11-16: a one-click Render Blueprint and generic hosted launcher are ready and
verified in a Render-like simulation; see [RENDER_DEPLOY.md](RENDER_DEPLOY.md). It is the
recommended path for an always-on client link. The account owner must run the deploy.

Status, 2026-10-16: demo verified locally; no external host or public URL provisioned.
The user selected Codespaces + Supabase for the temporary demo. See
[CODESPACES_SUPABASE.md](CODESPACES_SUPABASE.md) for setup, verified scope and account blockers.
The user authorized deployment for looking at the fictional demo, not a production rollout.
A hosting target/account and HTTPS address are still required. The current cloud runtime
has no outbound deployment identity, deployment secret or inbound URL capability configured.
Publishing the development environment does not publish a customer-facing website.

## Prepared artifacts
- deploy/Dockerfile packages the existing addons and config into the pinned Odoo image.
- .dockerignore allows only addons, config and the Dockerfile into the build context;
  .env, local passwords, attachments, database files and Git history are excluded.
- deploy/compose.yaml runs the packaged image and pinned PostgreSQL with persistent
  database/filestore volumes. It has no development bind mounts or exposed database port.
- Odoo binds to the host's loopback port 18069, ready for a trusted HTTPS reverse proxy.
  Proxy mode is enabled only in the deployment Compose command. Do not expose this
  plain HTTP origin directly or trust arbitrary client-supplied forwarded headers.

Build from the repository root:

```bash
docker build -f deploy/Dockerfile -t jewelos-demo:sprint1 .
docker compose --env-file .local/hosted.env -f deploy/compose.yaml config --quiet
```

The ignored .local/hosted.env must contain a unique POSTGRES_PASSWORD, supplied securely
on the actual target. Do not reuse development credentials or put values in chat/Git.
The image is local only until pushed to the selected host's registry or built there.

## Complete once the hosting target is supplied
1. Select a Docker-capable host with persistent storage and sufficient RAM (4 GB is a
   practical starting point for this small demo). Reuse an existing account; do not
   create paid resources or guess a deployment account.
2. Transfer/build the reviewed image there and configure the database password securely.
   Start PostgreSQL, then initialize the two custom addons before enabling public ingress:

   ```bash
   docker compose --env-file .local/hosted.env -f deploy/compose.yaml up -d --wait db
   docker compose --env-file .local/hosted.env -f deploy/compose.yaml run --rm --no-deps odoo \
     odoo -d jewelos_demo --init jewelry_inventory,jewelry_enquiry_crm \
     --without-demo=all --stop-after-init --no-http
   docker compose --env-file .local/hosted.env -f deploy/compose.yaml up -d --wait
   ```

3. Bootstrap fictional fixtures and unique user passwords using the existing ORM fixture
   in scripts/demo_seed.py, through an Odoo shell on that target. Its current host launcher
   scripts/seed_demo.py is wired to the local development Compose project/port and must
   be adapted to the chosen target; do not run it blindly and accidentally seed the local
   environment instead. Retain credentials securely on the target and reject admin/admin
   before enabling public access. No shared/default presenter password.
4. Configure the host's managed HTTPS ingress (or existing reverse proxy) for the domain
   or provider hostname. Route to the private Odoo origin, sanitize forwarded headers,
   and keep PostgreSQL and the database manager unavailable to the public.
5. Set native web.base.url to the final HTTPS address and web.base.url.freeze=True.
   Set report.url to the target's internal Odoo origin so PDF rendering can reach it.
6. Verify from outside the host: certificate verification, login page, salesperson and
   manager authentication, no default admin authentication, addons/fixture counts,
   product images, enquiry links, native quotation/PDF, and reservation/delivery flow.
   Exercise a rehearsal and native return; do not overwrite stock to reset.
7. Record the verified external HTTPS URL and share the limited demo accounts through a
   secure channel. Preserve DB and filestore together for rollback/backups. Stop public
   access when the demo is no longer needed.

## What has and has not been verified
On 2026-10-16 the existing development demo-check passed again: native app version,
unique demo accounts, default admin rejection, both custom addons, 15/10/12/3 fixture
counts and available sample ring. The previously executed 18 application tests remain
historical evidence; no application behavior changed in this deployment preparation.

The first image build failed because Buildx could not write its client state in the
sandbox. Retried with authorized access to Docker's state directory. The image built successfully as jewelos-demo:sprint1, local image digest
sha256:7cf7db193293bb26333eb50147dcd7560e4e36e90e452b1a6c1c7b5f86019049.
A temporary container using that packaged image passed login HTML, Odoo 18 RPC,
rotated administrator/salesperson authentication, default-admin rejection, both addons,
and ring metadata/image reads against the existing demo DB and filestore. This is a
packaging test, not a fresh database migration or hosted deployment. The first probe
had a Python syntax typo; the corrected probe passed. The temporary container was
removed, preserving both volumes and the original demo. Deployment Compose parsing
and Git whitespace checks passed. No external TLS, DNS, registry push,
remote database initialization, public URL or fresh hosted deployment is claimed.

REA was assessed separately in REA_ASSESSMENT.md. It adds no hosting capability and
has not been installed into the application or agent configuration.
