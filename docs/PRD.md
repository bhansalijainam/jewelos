# JewelOS product requirements

## Vision (set by the user 2026-11-16)
An operating system for a jewelry company that both manufactures in-house and outsources to
karigars: supply chain, inventory, Shopify, an Odoo web shop, a B2B dealer portal and a
customer portal, on Odoo 18 Community. Feature availability: ODOO_FEATURE_MAP.md.

| Phase | Scope | Status |
|---|---|---|
| 1 | Shopify: sync (publish, free stock, orders, fulfilment) and storefront (spec page, collections, pages, menu, images) | Built offline; live store pending |
| 2 | Showroom counter + GST: tag-scan billing at fixed tag price, GST invoices, UPI/card, manager-approved discounts, repairs intake, end of day | Next (repairs required, 2026-12-30) |
| 3 | B2B dealer portal: dealer login, pricelists, bulk orders, invoices and payments, credit limits | Planned |
| 4 | Gold-rate pricing: daily rate × net weight × purity + making charge + stones + GST | Planned |
| 5 | Supply chain: purchasing, karigar job work by weight/wastage, in-house workshop | Planned |
| 6 | Customer & compliance: old-gold exchange, HUID, advances, loyalty, customer portal, Odoo web shop, e-invoice | Later |

Feature detail, acceptance and open client decisions per phase: [ROADMAP.md](ROADMAP.md).

Native Community modules behind each phase: ODOO_FEATURE_MAP.md.

Phase 1 acceptance: a published jewelry piece appears on Shopify with images, specs and
price; its Shopify stock equals Odoo free quantity; a Shopify order becomes a confirmed
Odoo sale order exactly once; validating the Odoo delivery fulfils the Shopify order;
unknown items or stock conflicts are flagged, never dropped. Details: SHOPIFY.md.

# Sprint 1: first customer-demo slice

Status: implemented; executed evidence and limits in SPRINT1_VALIDATION.md. The user
explicitly authorized the slice on 2026-10-09. This is not a full-product or production milestone.

## Demo objective
A salesperson logs in, views an 18K diamond ring and jewelry metadata/availability,
creates an enquiry with candidate pieces, receives an assignment, moves it through
CRM, creates a native quotation and confirms it. Native delivery validation then updates stock.

| ID | Required behavior | Acceptance |
|---|---|---|
| R1 | Jewelry inventory | Native Jewelry Inventory list/form; category, metal, purity, gross/net grams, gemstone type/carats, fictional certificate, unique native barcode ID, SKU, price/image and native stock |
| R2 | Product-linked enquiry | Opportunity links several product.product candidates; image/SKU/metal/purity/price/availability displayed; source, budget, follow-up date and requirements recorded |
| R3 | Native pipeline | New → Qualified → Quotation → Won using crm.stage, no parallel pipeline engine |
| R4 | Assignment | Native salesperson user_id; own-document users and manager behavior validated |
| R5 | Native quotation | New Quotation preserves customer/opportunity/assignee; final product selected manually; native printable quotation/order |
| R6 | Native sale/inventory | Confirmation reserves; handover validation decreases on-hand; native cancellation/return available for rehearsal reset |

Scope clarification: R6 no longer requires a custom double-sale/concurrent-order guard.
Native Odoo allows stockless/backordered confirmation; demonstrate warnings/availability
honestly. Availability is informational, not an exclusive reservation guarantee.

## Data / assumptions
One company/warehouse, INR fixed prices, no taxes on synthetic products, one item per
stock-managed product (no variants/serials demo). Native barcode is the item identifier;
no duplicate SKU/price/image/vendor/quantity fields. Metal/purity combinations are gold
18K/22K/24K, silver 925, platinum 950. Gross weight positive; net between zero/gross;
carats/budget/price nonnegative. Certificates optional. No metal-rate valuation engine.

Opt-in fictional fixture: 15 pieces across rings/necklaces/bracelets/earrings, 10 customers,
12 enquiries and 3 salespeople plus manager. No real contact information; reserved example.com
addresses and schematic illustrations. Presenter passwords are unique, locally generated.

## Non-goals and completion
AI, messaging, separate frontend, payments, real tax/accounting localization, production
hosting, variants/serial workflow, live metal rates, concurrency guard and automated reminders.
Sprint 1 requires executed behavioral tests and primary workflow rehearsal, not just module
installation. Use DEMO_RUNBOOK.md and CLIENT_DEMO_FEEDBACK.md; see current evidence and gaps
in SPRINT1_VALIDATION.md. No real client feedback or public deployment readiness is implied.
