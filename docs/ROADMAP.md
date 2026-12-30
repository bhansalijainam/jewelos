# JewelOS feature roadmap

For the jewellery company that owns and runs JewelOS: a house that designs in its own
workshop, outsources hand-finishing to karigars, and sells in a showroom, on Shopify and to
dealers. Written 2026-12-30 from the owner's choices:
- a full roadmap overview;
- **fixed tag prices** at the counter, with gold-rate pricing in a later phase;
- **repairs intake** required in the first showroom release.

Phase order and status are kept in [PRD.md](PRD.md), and the small build tasks in
[TASKS.md](TASKS.md). Every native module named here exists in the pinned Odoo 18
Community image ([ODOO_FEATURE_MAP.md](ODOO_FEATURE_MAP.md)). Nothing below Phase 1 is
built yet.

Each feature lists:
- **For staff:** what it does for the team.
- **Built on:** the native Odoo Community modules it uses.
- **Custom:** the JewelOS code it needs.
- **Done when:** how it is accepted.
- **Needs:** what it depends on.

## Already built
- **Jewellery inventory:** metal, purity, gross and net weight, gemstone and carat,
  certificate, SKU and tag ID, with on-hand and available stock.
- **Customer enquiries:** budget, source, follow-up date, preferences and shortlisted
  pieces; a stage pipeline; own-documents access for salespeople.
- **Quotation → reservation → handover:** confirming reserves the piece, and validating the
  delivery reduces stock. Returns and cancellations use the native flows.
- **Shopify (Odoo side), Phase 1:** publish pieces, push free stock, import orders, signed
  webhook, fulfilment, storefront setup and a theme section. The Shopify calls are
  unverified until a development store exists.
- **Launch:** website live at https://jewelos-website.vercel.app; one-click Render
  Blueprint for the app; go-live checks.

## Phase 2: Showroom counter and GST (next)
**Goal:** bill every counter sale with a GST invoice from the same stock Shopify sees, and
take repairs in properly.

**Counter billing**
- **For staff:** scan the piece's tag, see its photo and specs, and sell at the tag price.
  The piece disappears from Shopify stock immediately.
- **Built on:** `point_of_sale`, `pos_sale`, and the existing item-identifier barcode.
- **Custom:** jewellery details on the POS product card (metal, purity, weight).
- **Done when:** a scanned piece sells at its tag price, its free stock goes to 0, and the
  Shopify sync marks it for a push.
- **Needs:** pieces tagged with barcodes, which they already are.

**GST invoices**
- **For staff:** every sale prints a GST invoice with CGST and SGST, or IGST for
  out-of-state buyers, showing the HSN code and the customer's GSTIN when given.
- **Built on:** `l10n_in`, `l10n_in_pos`, `l10n_in_sale`, `account`.
- **Custom:** jewellery HSN and tax defaults per category. Imported Shopify orders also get
  the right tax, which replaces today's "taxes cleared" stopgap.
- **Done when:** the invoice totals and tax split are correct for an in-state and an
  out-of-state test sale, and a Shopify order imports with tax.
- **Needs:** the client's GST registration details (state, GSTIN) and their tax rates
  confirmed by their accountant.

**Payments**
- **For staff:** cash, UPI and card, including split payments.
- **Built on:** `point_of_sale` payment methods, plus one of `pos_razorpay`, `pos_paytm`
  or `pos_pine_labs`.
- **Custom:** none; configuration only.
- **Done when:** a split cash and card sale closes with the session totals matching.
- **Needs:** the client's terminal provider.

**Manager-approved discounts**
- **For staff:** a salesperson can't discount beyond a set limit without the manager's PIN.
- **Built on:** `pos_discount`, `pos_hr`.
- **Custom:** the limit per role.
- **Done when:** a discount over the limit is blocked without the PIN and allowed with it.
- **Needs:** the agreed discount limits.

**Repairs intake** (must-have)
- **For staff:** take a customer's piece in with a job ticket that records:
  - weight in, photos and the stated problem;
  - the estimate and the promised date.
  The job then moves through *Received → At karigar → Ready → Delivered*. Weight out is
  recorded on return, and the repair is invoiced from the ticket (owner's choice,
  2026-12-30). Delivery needs the invoice or a manager's approval.
- **Built on:** `repair`, `point_of_sale`.
- **Custom:** a `jewelry_repair` addon for the weight in/out, the karigar assignment, the
  printed ticket and a weight-difference warning. The tolerance is a setting; until the
  owner decides it, any difference needs a manager note.
- **Done when:**
  - a repair taken in, sent out, returned and delivered keeps an audit trail;
  - weight out differing from weight in raises a warning;
  - the bill carries GST.
- **Needs:** GST invoices.

**End of day**
- **For staff:** close the till with a cash count, and see a daily sales report by
  salesperson and by category.
- **Built on:** POS session close and native reporting.
- **Custom:** a saved report view.
- **Done when:** session close totals match the sales and payments of the day.
- **Needs:** counter billing.

## Phase 3: Dealer portal (B2B)
- **Dealer logins:**
  - *For dealers:* a login-only catalogue with dealer prices and live availability.
  - *Built on:* `portal`, `website_sale`, pricelists.
  - *Done when:* a dealer sees dealer prices and a retail visitor sees none.
- **Bulk ordering and quotes:**
  - *For dealers:* order many pieces in one go, or ask for a quote.
  - *Built on:* `website_sale`, `sale_management`.
  - *Done when:* a dealer order lands as a sales order that reserves its stock.
- **Invoices and payments online:**
  - *For dealers:* order history, invoice download and pay-by-link.
  - *Built on:* `portal`, `account_payment`, `payment_razorpay`.
  - *Done when:* a dealer pays an invoice online and it shows as paid.
- **Credit limits:**
  - *For staff:* a dealer over their limit, or with overdue invoices, can't place new
    orders.
  - *Custom:* a small check on order confirmation.
  - *Done when:* an order over the limit is blocked, with a clear message.
- **Needs:** Phase 2 GST, so dealer invoices are tax-correct.

## Phase 4: Gold-rate pricing
- **Daily rate table:**
  - *For staff:* a manager enters today's gold and silver rates once a day.
  - *Custom:* a `jewelry_metal_rate` model with history.
  - *Done when:* the rate change is recorded with its time and who made it.
- **Computed price:**
  - *For staff:* price = net weight × rate × purity factor, plus a making charge (per gram
    or %), plus stone value, plus GST.
  - *Built on:* pricelists and products.
  - *Done when:* the computed price matches the client's worked examples to the rupee.
- **Fixed or computed per piece:**
  - *For staff:* each piece keeps a fixed tag price or follows the rate. POS, quotes, the
    web shop and Shopify all use the same price.
  - *Done when:* a rate change reprices computed pieces everywhere and leaves fixed pieces
    alone, and Shopify updates through the existing sync.
- **Needs:** Phase 2 GST; the client's pricing examples.

## Phase 5: Supply chain and manufacturing
- **Purchasing:**
  - *For staff:* buy finished pieces and stones from suppliers, receive them, and bill them.
  - *Built on:* `purchase`, `purchase_stock`, `l10n_in_purchase`.
  - *Done when:* a receipt adds a tagged piece to stock.
- **Karigar job work:**
  - *For staff:* issue gold by weight to a karigar and receive the finished piece, with
    wastage % and labour charge, and see a running metal balance per karigar.
  - *Built on:* `mrp_subcontracting`, `mrp_subcontracting_purchase`.
  - *Custom:* weight and wastage tracking and a karigar balance report.
  - *Done when:* issued weight = returned weight + wastage + balance, for every karigar.
- **In-house workshop:**
  - *For staff:* bills of materials per design, and work centres for casting, setting and
    polishing.
  - *Built on:* `mrp`, `mrp_account`.
  - *Done when:* a manufacturing order consumes metal and stones and produces a tagged piece.
- **Piece-level tracking (open decision):** serial or lot per piece, if the client wants it
  (`stock` lots and serials).
- **Needs:** client decisions on tracking; Phase 4 if piece cost is to follow the gold rate.

## Phase 6: Customer and compliance
- **Old-gold exchange:** weigh, test purity, value at today's rate, and deduct from the
  bill. *Custom* POS flow; *Needs:* Phase 4.
- **HUID hallmark:** the 6-digit BIS HUID on each piece, printed on the invoice.
  *Custom:* a field, validation and the invoice line.
- **Advances and layaway:** a deposit holds a piece until the balance is paid. *Built on:*
  POS and sales down payments.
- **Loyalty and gift cards:** *Built on:* `pos_loyalty`, `sale_loyalty`.
- **Customer portal:** customers see their orders, repairs and invoices. *Built on:*
  `portal`.
- **Odoo web shop:** an alternative or extra channel to Shopify. *Built on:*
  `website_sale`, `website_sale_stock`, `website_sale_comparison`.
- **GST e-invoice and e-way bill:** when turnover requires them. *Built on:*
  `l10n_in_edi`, `l10n_in_edi_ewaybill`.

## Cross-cutting
- **One-of-a-kind reservation guard:** stops a showroom sale and an online sale clashing on
  the same piece. This is the P0 decision in TASKS.md; build it once the client chooses the
  hold rules.
- **Roles per showroom:** salesperson, manager, workshop and accounts, tested as each role.
- **Production readiness:**
  - backups, monitoring, real logins and data handling;
  - needs a separate go-ahead, because AGENTS.md authorizes the fictional demo only.

## Open client decisions
| Decision | Needed for |
|---|---|
| GST registration state, GSTIN, rates confirmed by the accountant | Phase 2 GST |
| Card/UPI terminal provider (Razorpay, Paytm, Pine Labs) | Phase 2 payments |
| Discount limits per role | Phase 2 discounts |
| Repair workflow: who assigns karigars, warning tolerance on weight | Phase 2 repairs |
| Hold rules for one-of-a-kind pieces | Reservation guard |
| SKU or serial/lot per piece | Phase 5 |
| Pricing worked examples (making charge, stone value) | Phase 4 |
