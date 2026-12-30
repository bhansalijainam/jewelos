# Architecture

Implemented: two addons on pinned Odoo Community 18 + PostgreSQL 16.13, using the native
web client, ORM, CRM/Sales rules and stock engine. No extra application services.

```mermaid
flowchart LR
  U[Salesperson / manager] --> O[Odoo 18 native UI]
  O --> I[Jewelry Inventory: product.template / product.product]
  O --> C[Jewelry Enquiries: crm.lead]
  C --> S[Native sale_crm quotation / sale.order]
  S --> K[Native sale_stock reservation / stock.picking delivery]
  O --> P[(PostgreSQL 16)]
  O --> F[Filestore volume]
```

| Addon | Dependencies | Implemented responsibility |
|---|---|---|
| jewelry_inventory | stock, sale_stock | Jewelry attributes and constraints on product.template; native item identifier validation; product views and filtered inventory action |
| jewelry_enquiry_crm | jewelry_inventory, sale_crm, sale_management | Budget, follow-up date, preferences, candidate product links and native CRM form/action |
| jewelry_shopify | jewelry_inventory, sale_stock | Shopify store/listing models; free-stock push on quant changes; idempotent order import; HMAC webhook; fulfilment queue; one cron. All Shopify wire format isolated in services/shopify_adapter.py (unverified). See SHOPIFY.md |
| jewelry_pos | jewelry_inventory, jewelry_shopify, point_of_sale | Counter billing at the tag price; loads category/metal/purity/net weight into POS and shows "18K · 4.800 g" on tiles. Stock updates in real time (Odoo default), so a counter sale reaches Shopify via the existing quant hooks |
| jewelry_repair | repair, jewelry_inventory, sale_management, account | Repair tickets on native repair.order for a customer's own piece (no product, so no stock moves): weight in/out, karigar, jewellery status, tolerance check with manager note, invoice via native quotation → order → posted invoice, delivery guard, printed ticket, Sales → Repairs menu for counter staff. Native End Repair is blocked while at the karigar |

Native fields own product name, SKU/default_code, item identifier/barcode, price/cost,
image, vendors, quantity and stock availability. Metadata lives on product.template and
is available on variants by native delegation. No variant workflow is added; one piece
per stock-managed product, with one variant, is the demo assumption.
Odoo 18 goods are `type=consu` with `is_storable=True`, not the older `type=product`.

CRM owns customer (res.partner), assignment (user_id), source (source_id/utm.source),
stages (stage_id) and quotation link. Budget uses native company_currency. Candidate
products are many-to-many product.product alternatives, not automatic order lines.
The native New Quotation action preserves partner/opportunity/assignee defaults; the
salesperson chooses the final product on sale.order.line. Demo INR pricelist is configured
on fictional customers; taxes disabled only on fictional demo products.

The jewelry page and inventory list show image, SKU, metal/purity, price, native on-hand
and free/unreserved quantity. Weight constraints apply only to jewelry-classified products.
Barcode required validation runs after Odoo's template/variant creation lifecycle; native
barcode uniqueness is reused. No custom quantity or sale confirmation override exists.

## Security / stock semantics
No new ACL tables or broad sudo in application code. Own-documents CRM/Sales users see
own and unassigned opportunities/orders; another salesperson cannot read/write assigned
records. Sales users can read product details and quants, not maintain product attributes
or directly change quants. sale_stock grants native picking/move permissions; its Delivery
smart button is shown to stock users. The manager handles the handover in the runbook.

Confirmation reserves available stock; delivery validation reduces on-hand. Odoo can
confirm stockless/backordered orders. Exclusive-piece overselling and concurrency control
are explicitly deferred, replacing the original foundation's stronger guard expectation.
Returns and cancellation use native operations for rehearsal/reset, not new product scope.

## Runtime / data
Loopback port 8069, no PostgreSQL host port, read-only addon/config mounts, persistent DB
and filestore volumes, no SMTP. Native fixtures are disabled; demo_seed.py is opt-in and
uses stable external IDs, native inventory adjustments and randomly generated local
credentials. Rerunning it does not restock sold pieces. Client deployment is not configured.

See SPRINT1_ASSUMPTIONS.md for inspection/decisions, SPRINT1_VALIDATION.md for actual
behavioral and browser evidence, and README.md for startup/testing commands.
Official reference: https://www.odoo.com/documentation/18.0/developer/reference/backend/testing.html
