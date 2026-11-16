# Foundation validation

Executed during foundation setup on 2026-10-08 (America/New_York).
Current machine validation only; publication and restoration in a fresh cloud task
have not been verified. No custom application tests exist or were claimed as passing.

| Check actually executed | Outcome |
|---|---|
| Git read of JewelOS origin | Access works; originally empty with no main branch |
| ECC clone and commit inspection | Source pinned to ef648e01899ba3e8dc6371642deaaf64b4477775 |
| python3 scripts/verify_skills.py | PASS: 6 skill files/frontmatter, original hashes, license |
| python3 scripts/verify_skills.py --native | PASS: Codex skills/list returned all 6 enabled repo skills, no discovery errors |
| bash -n scripts/dev.sh | PASS |
| python3 -m py_compile scripts/smoke.py scripts/verify_skills.py | PASS (syntax only) |
| docker compose config --quiet | PASS; no credentials printed |
| scripts/dev.sh setup, then repeat setup | PASS: image download and repeat setup; existing .env retained |
| scripts/dev.sh init with final script | PASS: native apps installed; repeat initialization exited 0 |
| scripts/dev.sh up | PASS: PostgreSQL and Odoo healthy |
| scripts/dev.sh smoke | PASS: login HTML, authenticated RPC, 5 modules installed, company query |
| scripts/dev.sh down → up → smoke | PASS: retained DB/filestore volumes; authentication and installed modules survive restart |
| ODOO_SMOKE_LOGIN=jewelos_nonexistent_user scripts/dev.sh smoke | Expected failure, exit 1; nonexistent login rejected |
| PostgreSQL SHOW server_version | 16.13 (Debian 16.13-1.pgdg12+1) |
| Odoo RPC version | 18.0-20260926 |

## Corrected setup failures
- Initial Codex discovery could not write its runtime state under the sandbox.
  Authorized access to the Codex runtime allowed the native API check to succeed.
- The first committed discovery-helper attempt closed stdin too early; corrected
  initialization/request sequencing and reran the final helper successfully.
- First Odoo init failed because the mounted config was mode 600. Changed non-secret
  config to 644 and mount directories to 755; successful native module load followed.
- One in-flight init wrapper returned exit 2 because its script was edited while Bash
  was executing it. Froze the final script, checked syntax, and reran init: exit 0.
  Earlier successful module-load logs alone were not treated as a successful wrapper run.

## External delivery blocker
Git push of the empty main base succeeded. GitHub API requests fail at the proxy CONNECT
stage with HTTP 403 Forbidden for api.github.com. Git push access does not establish API
access; no extra token was requested. PR creation requires this destination to be allowed
and usable API authentication. The network draft adds api.github.com while preserving
package-manager presets. This is saved configuration, not proof of runtime propagation.
Foundation branch `foundation/jewelos-demo` was pushed successfully. The actual
`gh pr create --draft --base main --head foundation/jewelos-demo --body-file
docs/FOUNDATION_PR.md` attempt failed: POST https://api.github.com/graphql: Forbidden.
No pull request was created. See FOUNDATION_PR.md for the prepared PR description.

## Saved cloud draft
install_script: setup and init from /workspace/jewelos.
start_skill: existing-checkout guidance, Docker prerequisites, setup/init/up/smoke,
credential handling, retained volumes and foundation review gate.
Custom allowlist addition: api.github.com. User must review/save changes in environment
settings and publish the environment. No new-task restoration claim has been made.

## Unrun or deliberately pending
Jewelry attributes, enquiry links, addon behavioral/ACL tests, concurrent-sale protection,
quotation rendering rehearsal and customer demo acceptance are NOT IMPLEMENTED/UNRUN.
Coverage was not measured. Static checks and foundation smoke are not application tests.
Initial local Odoo admin login must be changed before sharing a demo. No real customer data,
AI service, separate frontend or Odoo core changes were introduced.
