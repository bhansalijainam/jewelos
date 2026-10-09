# Engineering backlog

Foundation review is the blocking gate. All D-items below are NOT STARTED.
No custom application code is included in the foundation PR.

## Shortest end-to-end path
| ID | Priority / size | Depends on | Deliverable and paths | Independently testable acceptance |
|---|---|---|---|---|
| F0 | P0 / current PR | None | Docs, skills, compose, scripts | Follow README on clean volumes; smoke reports all native modules installed; foundation reviewed |
| D1 | P0 / small | F0 approval | addons/jewelos_inventory manifest, models/product_template.py, tests/test_product.py | Addon installs; ORM creates metal/purity/weights/gemstone fields; invalid weights, purity and price rejected; RED/GREEN recorded |
| D2 | P0 / small | D1 | jewelos_inventory/views/product_views.xml | Native product form/list displays attributes; filter/search usable; Form or view-validation test and manual screen check |
| D3 | P0 / small | D1 | addons/jewelos_crm models/crm_lead.py, views/crm_lead_views.xml, tests/test_enquiry.py | Opportunity links multiple candidate products and customer; links persist; native assignee works; no parallel CRM |
| D4 | P0 / small | D3 | jewelos_crm tests/test_access.py; minimal security only if required | Manager assigns; own-document salesperson reads/edits intended records; unauthorized user denied; cross-user behavior documented |
| D5 | P0 / small | D3,D4 | jewelos_crm tests/test_quotation.py; minimal native view integration | Native quote from opportunity links customer, salesperson and selected product; price/quantity and printable quote verified |
| D6 | P0 / medium | D1,D5 | jewelos_inventory tests/test_sale_stock.py; narrow inherited sale.order guard if needed | Confirm reserves 1; delivery reduces on-hand 1→0; repeat confirm doesn't double-move; unavailable piece rejected; simultaneous competing confirmations tested; cancellation releases reservation |
| D7 | P0 / small | D2–D6 | opt-in synthetic fixture, documented reset; pipeline configuration | Clean DB seeds stock-managed goods (is_storable), 3 SKUs, 2 customers, 2 salespeople, stages and opening stock; second seed doesn't duplicate; no real data or upstream demo records |
| D8 | P0 / small | D7 | end-to-end addon test and DEMO_PLAN evidence | Salesperson journey R1–R6 passes; quotation rendering and login/ACL/UI rehearsal recorded; repeatable clean rehearsal |

Run each item's selected Odoo tests on an isolated database, never on the rehearsal
DB: `odoo -d jewelos_test --init <addon> --test-enable --test-tags /<addon>
--stop-after-init --without-demo=all --http-port=8070` inside the configured Odoo image
with Compose database credentials. Flesh out a repeatable test script in D1. Check runner
summary for nonzero selected tests and failure counts, not just exit status.

## Decisions before implementation
F0 review: accept Odoo 18 + PostgreSQL 16, unique SKU per piece, fixed pricing,
CRM opportunity as enquiry, and reservation followed by explicit delivery.
D6 must settle availability locking using measured Odoo behavior; do not assert a naive
check prevents concurrent sales. Keep PRs small; D6 may split stock-flow tests and guarding.

## Deferred
AI, customer messaging, live metal rates, payment/invoicing, barcode/serial workflows,
returns UX, multi-company and production hosting. Reprioritize only with client feedback.

Definition of done: relevant RED/GREEN evidence, no core changes, native permissions
validated, docs updated, known failures disclosed, and review completed before merge.
