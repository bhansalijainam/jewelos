# Sprint 1 assumptions and inspection

The user's 2026-10-09 vertical-slice request authorizes implementation beyond the
foundation gate. Scope is the requested two addons, not the full product.

- Use addon names `jewelry_inventory` and `jewelry_enquiry_crm` from the new request.
- Odoo running image reports 18.0-20260926; PostgreSQL is 16.13. Preserve image pins.
- One company, warehouse, INR fixed tax-exclusive demo prices, no outgoing mail.
- One stock-managed product variant per physical piece, quantity 1. Native barcode
  is the unique item identifier and native internal reference is the SKU. No duplicate
  price/cost/image/vendor/quantity/assignee models or fields.
- Jewelry attributes belong to product.template, inherited by product.product through
  native delegation. Odoo 18 uses `type=consu` (Goods) with `is_storable=True` for tracking.
- Candidate products use Many2many product.product on crm.lead. Native source_id handles
  enquiry source; native user_id handles assignment; native stage_id handles pipeline.
- sale_crm action_new_quotation provides customer, opportunity, team and salesperson
  defaults. The user selects the final product on the native quotation; candidate
  products are alternatives, so they must not all be added automatically.
- Confirmation reserves stock through sale_stock; explicit delivery validation reduces
  on-hand quantity. No custom deduction, automatic delivery, or sale-order override.
- Native Odoo can confirm orders without available stock/backorder; preventing double
  sales/concurrent overselling is deferred, not claimed in this slice. This supersedes
  the foundation's stronger R6 guard expectation; show free stock and warnings honestly.
- Native own-documents CRM/Sales users can access own and unassigned records, not another
  assignee's records. Managers can assign all. Salespeople have native stock access (including picking/move rights supplied by
  sale_stock), but cannot edit quants or product attributes; a stock manager validates handover. No new ACLs or sudo bypass in application logic.
- Demo data is opt-in and synthetic (15 products, 10 customers, 12 enquiries, 3 salespeople).
  Local random passwords are generated into an ignored file, never fixtures or Git.
  Do not configure a public deployment; local loopback demo must still use unique passwords.

Inspected image source: product/models/product_template.py, stock/models/product.py,
crm/models/crm_lead.py, sale_crm/models/crm_lead.py, sale/models/sale_order.py,
sale_stock/models/sale_order.py, product ACLs, CRM record rules, sales team groups and
native product/CRM XML views. Odoo core remains unchanged.

Validation: isolated Odoo test DB, actual RED/GREEN, then live demo authentication,
UI where available, and salesperson quotation → confirmation → stock-manager delivery.
