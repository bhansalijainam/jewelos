# Sprint 1 executed evidence

Validated on 2026-10-09 (America/New_York), in the running pinned Odoo 18.0-20260926 /
PostgreSQL 16.13 environment. Current-instance evidence, not a public deployment guarantee.

## Behavioral tests — actual Odoo runner
Command: `./scripts/test_addons.sh` (or `./scripts/dev.sh test`). Dedicated database:
`jewelos_test_sprint1`, selected tags `/jewelry_inventory,/jewelry_enquiry_crm`.
No tests ran on the client demo database. Runner command exit statuses were preserved.

- RED before implementation: exit 1, `1 failed, 18 error(s) of 16 tests`. Error count
  includes subtests. Intended missing field contract/invalid-field errors established
  that the new behaviors were absent. Checkpoint: c87b9ae.
- First GREEN attempt: 3 errors caused by checking template barcode before Odoo had
  assigned it to the variant. Corrected validation lifecycle without changing core.
- GREEN: exit 0, `0 failed, 0 error(s) of 16 tests`. Checkpoint: 9bdef04.
- Final strengthened suite: exit 0, `0 failed, 0 error(s) of 18 tests`.
  Tests create actual jewelry products for the CRM/stock flow and cover native variant
  creation and rejecting identifier removal. The runner's per-module stats include
  fixture hooks; **18** is the actual test-method count, not 22 from summing hooks.

| Guarantee exercised | Evidence |
|---|---|
| Jewelry fields, template/variant creation and reuse of native fields | test_jewelry.py field/create tests |
| Weights, purity, selling price, missing/duplicate item identifiers | ValidationError tests; duplicate identifier uses native barcode validation |
| Ordinary non-jewelry product unaffected | test_non_jewelry_unaffected |
| Salesperson reads attributes but cannot edit product | native ACL test as a non-admin |
| Multiple enquiry product links, budget, source, preferences, follow-up | test_create_enquiry_multiple_links |
| Assignment and stages; manager reassignment | test_native_assignment_and_stages |
| Own documents and cross-user read/write denial; employee denied | native record-rule/ACL tests |
| Unassigned enquiry shared by native rules | test_unassigned_enquiry_is_native_shared |
| Quote customer/opportunity/assignee/price | native sale_crm action + Form as salesperson |
| Confirm reserves; delivery reduces on-hand; Won | native stock flow, delivered by stock manager |
| Cancellation releases reservation | native cancel test |

## Live demo and browser evidence
- Addons installed into jewelos_demo, fictional fixture seeded then rerun: no duplicate
  original fixtures, no automatic replenishment. Counts verified through authenticated
  RPC: 15 products, 10 customers, 12 enquiries and 3 salespeople (plus manager).
- Random local passwords created with restrictive file permissions. Default admin/admin
  authentication rejected. All 3 salesperson accounts and manager authenticate.
- Browser (Playwright with installed Chromium): salesperson login, Jewelry Inventory
  list, primary 18K diamond ring's Jewelry tab and fictional certificate, CRM enquiry
  with linked images/SKU/metal/purity/price/availability, and native New Quotation form.
- Browser salesperson selected DEMO-J001 and confirmed S00001. Native authenticated
  queries verified its opportunity, assignee and delivery relationship. On Hand was 1
  and Free/Available 0 after confirmation; outgoing delivery WH/OUT/00001 was Assigned.
- Browser manager opened that native Delivery and validated it to Done. Native quotation/
  order PDF endpoint returned a valid `%PDF` file. On-hand dropped to 0.
- Corrected browser helpers repeated the workflow: salesperson created a new enquiry,
  linked two pieces, saved budget/preferences, moved New → Qualified, opened the native
  quotation and confirmed S00002. Manager validated its delivery and PDF in the browser.
  Authenticated RPC verified saved customer budget, both product links and assignee;
  advanced to Quotation and then used native action_set_won (Won / probability 100).
- Explicit native return wizard/transfer restored the fictional ring to On Hand 1 and
  Available 1. The sales orders, deliveries and returns remain auditable rehearsal records.
  Additional fictional browser rehearsal enquiries are retained separately from the
  original 12 fixture enquiries; failed unsaved forms created no sales.
  No custom deduction or direct stock-number reset was used.
- Read-only `./scripts/dev.sh demo-check` verifies the primary ring is available for the
  next client demonstration. Local screenshots/PDF/logs are ignored under .local/.

## Diagnosed setup / verification failures
- Initial test process attempted port 8069 despite --no-http because test mode starts
  an HTTP service; fixed the test runner to port 8070 before establishing RED.
- The default Playwright headless-shell download was absent; used the existing
  /usr/bin/chromium successfully. No browser package/server added to application runtime.
- Initial demo checker queried ir.model.data as a sales manager and was denied;
  metadata checks now use the administrator, while behavior/visibility checks use sales roles.
  No extra manager privileges or application ACL bypass were introduced.
- Browser sale check initially expected Delivery to be visible to a salesperson;
  Odoo's native button is restricted to stock users. Sale was confirmed; corrected
  the assertion and verified the delivery through the manager's browser session.
- Team-specific seed stages duplicated global labels; fixture now reuses native stages.
- Browser enquiry locators initially assumed a plain name input and generic statusbar;
  Odoo CRM uses a textarea and crm_stage widget. Corrected the helper and completed
  browser creation and stage movement. No application code was altered for these checks.

## Not tested / limitations
Coverage was not measured. No concurrency/overselling guarantee, tax/localization,
real pricing policy, messaging, AI, production TLS/hosting, multi-company, serial/variant
flows or automatic follow-up reminders are claimed. CRM full-form creation/linking and movement to Qualified are browser-covered;
manager reassignment is behavioral-test covered. Kanban drag/drop and quick-create
are not browser-tested. No real client has used the demo.

## Final startup and review
Executed the documented final init → up → demo-data → demo-check sequence: exit 0.
Both addons remained installed, fixture counts remained unchanged, the rotated password
was preserved, and the primary ring was available after restart. setup had already been
validated with the same unchanged image pins. Python/XML/JS parsing, shell syntax and
Git whitespace checks passed separately from application tests. Local credentials are
mode 600 under a mode-700 ignored directory; their values are absent from staged source.

GitHub API access is now usable (repository read verified); the original foundation
network failure is historical. No merge or public deployment has been performed.
Cloud install_script/start_skill have been updated and saved for this slice. Review/save
and publication remain user actions; restoration in a fresh cloud task is untested.
