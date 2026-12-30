# Odoo 18 Community features mapped to the JewelOS vision

Source: module manifests inside the pinned image
`odoo:18.0@sha256:60eb1b50…` (server 18.0-20260926), read on 2026-11-16.
That gives **682 installable modules**, of which **35 are applications**.

REA (https://github.com/morluto/rea, checked at `fbea9e87`) was reviewed for this task.
Its own skill says: *"Skip REA for ordinary source-repository architecture analysis."*
The complete Community source is available locally, so the inventory below comes from that
source and not from reverse engineering. Odoo Enterprise code and odoo.com are proprietary;
we do not analyze or copy them (REA's DISCLAIMER and the Odoo Enterprise license).

A module being present means the feature exists in Community. It does not mean it is
installed, configured or tested in JewelOS. Status per row: **In use**, **Available**
(native and not yet installed), or **Gap** (needs a JewelOS addon).

## Feature map
| JewelOS area | Native Community modules | Status | JewelOS work |
|---|---|---|---|
| Jewelry catalog | `product`, `product_images`, `product_margin` | In use (`product`) | `jewelry_inventory` adds metal, purity, weights, gemstone, certificate |
| Stock and warehouses | `stock`, `stock_account`, `stock_landed_costs`, `stock_picking_batch`, `stock_dropshipping` | In use (`stock`) | Lots/serials per piece is a Phase 5 decision |
| Tag/barcode scanning | `barcodes`, `barcodes_gs1_nomenclature` | Available | The full Barcode app is Enterprise. Use the POS/stock scan fields |
| Enquiries and CRM | `crm`, `sale_crm`, `website_crm`, `crm_sms` | In use | `jewelry_enquiry_crm` |
| Quotes and sales | `sale_management`, `sale_stock`, `sale_margin`, `sale_loyalty`, `sale_pdf_quote_builder` | In use | — |
| **Shopify** | none (no Shopify, Amazon, eBay or WooCommerce connector in Community) | **Gap** | **`jewelry_shopify`** (Phase 1) |
| Gold-rate pricing | pricelists in `product`, `account_tax_python` | Gap | Phase 4: metal-rate × net weight + making charge + stone + GST |
| GST and Indian e-invoicing | `l10n_in`, `l10n_in_edi`, `l10n_in_edi_ewaybill`, `l10n_in_sale`, `l10n_in_purchase`, `l10n_in_pos`, `l10n_in_gstin_status` | Available | Phase 2 (POS/sales GST); e-invoice in Phase 6 |
| Invoicing and payments | `account`, `account_payment`, `payment_razorpay`, `payment_stripe`, `payment_paypal` | Available | Accounting reports are Enterprise; invoicing is Community |
| Purchasing from vendors | `purchase`, `purchase_stock`, `purchase_requisition`, `purchase_mrp` | Available | Phase 5 |
| Karigar job work (outsourced) | `mrp_subcontracting`, `mrp_subcontracting_purchase`, `mrp_subcontracting_dropshipping` | Available | Phase 5: gold issued and received by weight, wastage % |
| In-house workshop | `mrp`, `mrp_account`, `mrp_landed_costs`, `mrp_repair` | Available | Phase 5: casting/setting/polishing as work centers |
| Repairs and resizing | `repair`, `purchase_repair` | Available | Phase 2: repairs intake (`jewelry_repair`) |
| Odoo web shop | `website`, `website_sale`, `website_sale_stock`, `website_sale_wishlist`, `website_sale_comparison`, `website_sale_loyalty` | Available | Phase 6 (comparison suits metal/purity attributes) |
| B2B dealer portal | `portal`, `website_sale` with pricelists per customer, `account_payment` | Available | Phase 3: dealer pricelists, login-only catalog |
| Customer portal | `portal` (orders, invoices), `portal_rating` | Available | Phase 6 |
| Showroom POS | `point_of_sale`, `pos_sale`, `pos_loyalty`, `pos_discount`, `pos_hr`, `pos_razorpay`, `pos_paytm`, `pos_pine_labs`, `l10n_in_pos` | Available | Phase 2 (counter billing); old-gold exchange is a Gap, Phase 6 |
| Customer messaging | `mail`, `sms`, `mass_mailing`, `im_livechat` | Available | WhatsApp is Enterprise. Deferred |

## What this changes in the plan
- Phase 1 (Shopify) stays custom: Community has no marketplace connector.
- Most supply-chain, portal and POS needs exist natively. JewelOS addons should extend them
  (gold weight, wastage, gold rate, old-gold exchange) and not rebuild them.
- Indian payment terminals (Razorpay, Paytm, Pine Labs) and GST e-invoicing/e-way bill are
  in Community, which suits an India-based client.
- Enterprise-only features (Barcode app, accounting reports, WhatsApp, Studio) are not
  assumed. If the client needs them, that is a licensing decision for the client.
