# JewelOS demo backlog

The user's 2026-10-09 vertical-slice instruction authorized implementation after foundation.
Addon names and demo dataset supersede the original D1–D8 foundation plan.

| Sprint 1 task | State | Verification |
|---|---|---|
| Inspect Odoo models, native views and ACLs; record assumptions | Done | SPRINT1_ASSUMPTIONS.md |
| jewelry_inventory metadata/constraints/native views | Done | Jewelry field/create/validation/ACL tests; browser inventory and Jewelry tab |
| jewelry_enquiry_crm linked candidates/budget/follow-up/preferences | Done | Enquiry multi-product/assignment/access tests; browser CRM display |
| Native quotation, reservation, delivery and cancellation | Done | Odoo Form workflow as salesperson/manager; native browser sale/delivery and PDF |
| Fictional opt-in 15/10/12/3 dataset and unique credentials | Done | Seed/rerun and authenticated fixture/account checks |
| Non-engineer demo runbook and client questions | Done | DEMO_RUNBOOK.md; CLIENT_DEMO_FEEDBACK.md |
| Hosted demo: Render Blueprint, DB-stored attachments, pipeline-spread fixture, Photo column label | Done (simulated) | RENDER_DEPLOY.md; owner's Render deploy pending |

The reviewable implementation and exact test outcomes are in SPRINT1_VALIDATION.md.
No full product implementation, AI or Odoo core modifications. No merge/deployment authorized.

See [CRM_GAP_ANALYSIS.md](CRM_GAP_ANALYSIS.md) for native CRM capabilities already
available versus missing configuration/integration. Prioritize native follow-up
activities, useful tags/lost reasons and reporting before expanding infrastructure.

## Phase 1: Shopify sync (docs/SHOPIFY.md)
| Task | State | Verification |
|---|---|---|
| jewelry_shopify Odoo side: store, listings, free-stock triggers, order import, webhook HMAC, fulfilment queue, cron | Done | 18 Odoo tests RED→GREEN; Render-like upgrade simulation |
| Launcher/Render Shopify env vars | Done | 4 unit tests; simulation created store from env |
| Verify adapter GraphQL against a dev store; fix field names | Blocked: needs dev store + token | SHOPIFY.md "Verify the adapter" |
| Image upload (staged uploads), sent only when the image changes | Done (adapter unverified) | Odoo test: upload once, skip on price change, resend on new image |
| Storefront setup: metafield definitions, 8 collections, 5 fictional pages, main menu; idempotent with per-item errors | Done (adapter unverified) | 8 Odoo tests; SHOPIFY_STORE_SETUP.md |
| Bulk Publish/Unpublish on Shopify actions | Done | Odoo test as stock manager |
| Theme "Jewelry details" section/snippet (shopify/theme) | Done | Theme Check 0 offenses; LiquidJS render |
| Create dev store and app (owner) | Waiting on owner | SHOPIFY_STORE_SETUP.md steps 1-2 |
| Live publish / order / fulfil / cancel test; Render webhook delivery | To do | SHOPIFY.md live checks |

## Phase 2: Showroom counter + GST (next; detail in ROADMAP.md)
One small PR each, test-first. Blocked items wait on the client decisions listed in ROADMAP.md.
| Task | State | Verification |
|---|---|---|
| Install and configure POS for jewellery: tag-scan sale at fixed price, free stock → 0, Shopify binding marked; tiles show purity and net weight | Done (`jewelry_pos`) | 4 Odoo tests (1 RED → GREEN; 3 already held on existing code); browser: 15/15 tiles show the line, 0 errors |
| GST setup: l10n_in, HSN/tax defaults per category, invoice GSTIN | Blocked: client GST details | Tests: in-state CGST/SGST and out-of-state IGST totals |
| Shopify import applies GST instead of clearing taxes | Blocked: GST setup | Updated import test |
| Payment methods (cash, UPI, card terminal) | Blocked: terminal provider | Split-payment session close test |
| Manager-approved discount limit | Blocked: discount limits | Over-limit blocked without PIN, allowed with it |
| jewelry_repair: ticket (problem, photos, weight in, estimate, promised date), karigar, statuses Received → At karigar → Ready → Delivered, weight check (tolerance setting, default any difference; manager note to accept), invoice from the repair, delivery needs invoice or manager override, printed ticket, Sales → Repairs menu for counter staff | Done (`jewelry_repair`) | 9 Odoo tests as salesperson/manager (RED 6 errors: no repair access for counter staff; then menu and End Repair bypass each RED → GREEN); browser: list, status bar, buttons, ticket PDF |
| End-of-day report by salesperson and category | Done (`jewelry_pos`, Point of Sale → Reporting → Daily sales) | 2 Odoo tests (RED: action/menu missing → GREEN): totals equal the session's paid orders; menu for POS managers only; browser loads with Today filter |

## Recommended Sprint 2, after client feedback
| Priority | Small task | Independently testable outcome |
|---|---|---|
| P0 | Decide individual-piece reservation/overselling policy | Written client decision; reproduce two competing native orders before choosing a guarded design |
| P0 | Implement approved reservation guard | Transaction/concurrency and cancellation tests; no custom stock deduction |
| P1 | Validate jewelry pricing, discounts and tax requirements | Client examples mapped to native pricelist/tax rules; approved fixed-price/tax fixtures |
| P1 | Follow-up activities/reminders if requested | Native activity deadline visible and completion tracked; no separate scheduler |
| P1 | Refine permissions/team sharing based on client roles | Non-admin own/team/all read/write tests, no broad sudo |
| P2 | Decide SKU vs serial/size/variant tracking | Concrete client inventory examples and native Odoo fit; no speculative model expansion |

Production hosting/TLS/backups/identity/data handling are a separate reviewed workstream.
AI and messaging remain deferred until operational value and requirements are established.
