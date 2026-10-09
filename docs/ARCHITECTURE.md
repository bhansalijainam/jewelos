# Architecture

Status: proposed application architecture; container foundation is implemented.

```mermaid
flowchart LR
  U[Salesperson / manager] --> O[Odoo Community 18 native UI]
  O --> C[CRM + sale_crm]
  O --> S[Sales + sale_stock]
  O --> I[Inventory]
  C --> J[Custom addons under addons/]
  S --> J
  I --> J
  O --> P[(PostgreSQL 16)]
  O --> F[Odoo filestore volume]
```

## Boundaries and reuse
A single Odoo process and PostgreSQL service. Odoo official image includes its Python
runtime and dependencies; no host Python installation or separate frontend build is needed.
Digest pins make the selected image artifacts immutable; updates require reviewed pin changes
and a fresh initialization/smoke run. Standard modules: `crm`, `sale_management`,
`sale_crm`, `sale_stock`, `stock`. Their source stays untouched.

| Planned addon | Dependencies | Responsibility |
|---|---|---|
| jewelos_inventory | product, stock, sale_stock | Extend product.template jewelry fields and native views; piece availability checks |
| jewelos_crm | crm, sale_crm, jewelos_inventory | Extend crm.lead with candidate product links and enquiry views |

Product.template owns jewelry attributes; product.product identifies the saleable stock
item. Use no variants initially. CRM enquiries are opportunities (`crm.lead`) rather than
a parallel CRM model. Customers are `res.partner`; assignees are native `res.users`.
Quotation/order is `sale.order`, linked through native `opportunity_id`; lines reference
`product.product`. Stock moves and quants own inventory. Price is `list_price`, copied
by native pricing to order lines; discounts/taxes retain standard Odoo behavior.

## Inventory decision
Keep Odoo's standard distinction: confirmation reserves stock and affects forecast;
on-hand falls at delivery validation. Never decrement a product quantity directly on
sale confirmation or automatically mark a shipment delivered. The demo explicitly shows
both actions. Unique-piece overselling validation must cover repeated confirmation,
unavailable stock, simultaneous orders, and cancellation releasing reservations.
A Python constraint alone is not a proven concurrent-sale safeguard.

## Security and operations
Use native CRM/Sales/Inventory groups and record rules. Test salesperson access without
administrator privileges, including another salesperson's records. Avoid sudo to bypass
ACLs. Config has one demo database, disabled database listing and dbfilter, loopback HTTP,
no exposed database, no SMTP or third-party secrets. PostgreSQL credentials live in
ignored `.env`; web login must be changed before demo sharing. Production TLS, backups,
identity policy, and real customer data handling require a separate deployment design.

Named database and filestore volumes survive container restarts. Initialization is a
one-shot Odoo command; the web process is started separately and must restart in new cloud
tasks. Custom code is mounted read-only into `/mnt/extra-addons`.

## Validation strategy
Foundation: Compose parse, database initialization, authenticated Odoo RPC module check,
login HTML, restart persistence. After review: Odoo TransactionCase/Form tests for fields,
links, constraints, assignment, quotations and stock flow; HttpCase or manual UI rehearsal
for the customer journey. Tests live in addon tests/ and run against an isolated test DB.
Use Odoo test tags selecting custom addons and verify nonzero test counts. Do not install
pytest into Odoo merely to follow generic ECC examples.

References: https://www.odoo.com/documentation/18.0/developer/reference/backend/testing.html
and https://github.com/odoo/docker/tree/master/18.0 .
