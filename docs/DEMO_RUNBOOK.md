# JewelOS client demo runbook

Use fictional data only. This is a local demo, not a customer-facing deployment.
The presenter must obtain the unique local accounts securely from the engineer;
there is no shared/default demo password. Do not email or paste passwords into feedback.

## Before the client arrives
Ask the engineer to start the prepared environment and run `scripts/check_demo.py`.
It checks the primary sample ring has On Hand 1 and Available 1. Reserve 10–15 minutes.
Keep one browser session for `demo.sales1@example.com` and a separate private session
for `demo.manager@example.com`. The manager handles inventory and assignments.
If the primary ring was already sold, use the native return procedure below first.

## 1. Show jewelry inventory
1. Log in as Fictional Demo Sales 1 using the supplied unique password.
2. Choose Jewelry Inventory in the app switcher.
3. Find `DEMO-J001`, Fictional 18K Diamond Ring 01. The list shows its image,
   SKU, metal, purity, selling price, On Hand and Available / Unreserved quantity.
4. Open the ring and choose the Jewelry tab. Show category, 18K gold, gross weight
   5.2 g, net metal weight 4.8 g, diamond weight 0.5 ct, and fictional certificate.
   Item Identifier is the native Barcode field, `DEMO-ITEM-0001`; SKU is `DEMO-J001`.
5. Explain the thumbnail is a schematic illustration, not a photo of a real item.
   On Hand is physical stock; Available excludes reserved stock.

## 2. Receive and assign an enquiry
1. In the manager session, open CRM → Jewelry Enquiries → New.
2. Clear the My Pipeline / assigned-to-me filter to review all assigned enquiries as manager.
   If the small quick-create card appears, choose Edit to open the full opportunity form.
3. Enter a clearly fictional title (e.g. Fictional Client Rehearsal — Ring), and select
   Fictional Demo Customer 01. On Extra Information select Fictional Jewelry Demo Team; on the main form set
   Salesperson Fictional Demo Sales 1. Choose New as the stage.
4. On Jewelry Enquiry, choose Fictional Walk-in as Enquiry Source; enter budget ₹60,000,
   a next follow-up date, and fictional style/occasion preferences.
5. Under Interested Jewelry, Add a line, select both `DEMO-J001` and `DEMO-J002`.
   Their image, SKU, metal, purity, price, On Hand and unreserved availability appear.
6. Save using the cloud/checkmark save control. Sales 1 can open the assigned enquiry;
   Sales 2 cannot access it. Native unassigned enquiries are shared among salespeople.

## 3. Work the pipeline
1. In the salesperson session, open CRM → Jewelry Enquiries and refresh if needed.
2. Open the newly assigned enquiry, discuss preferences, and move New → Qualified
   using the stage bar (or drag its card on the pipeline).
3. The pipeline uses native Odoo stages: New, Qualified, Quotation, Won. Follow-up
   Date is a visible date field; automatic reminders are not implemented. Use native
   Activities manually if you want to schedule a call.

## 4. Create the quotation
1. Click New Quotation on the opportunity. The customer and opportunity are linked
   automatically, and the assigned salesperson is retained.
2. Click Add a product and select `DEMO-J001`. Interested products are alternatives;
   they are not automatically all added to the quotation.
3. Keep quantity 1. Verify selling price ₹45,000 and the Fictional Demo INR price list.
   Synthetic quotes have no taxes; this is not a real pricing/tax policy.
4. Click outside the product row and save. Use Print → Quotation / Order (or the native
   Preview) to show the native quotation. Do not Send by Email; no email integration is configured.
5. Go back to the opportunity and move it to Quotation, then reopen its quotation.

## 5. Confirm the sale and observe reservation
1. Confirm the quotation. Odoo creates a sales order and a Delivery smart button.
2. Open Jewelry Inventory in a separate tab and refresh the ring.
   On Hand remains 1; Available / Unreserved falls to 0. Explain it is reserved, not
   yet handed over. Native Odoo can confirm another order without stock; this demo
   does not enforce exclusive-piece or concurrent-sale prevention.

## 6. Validate handover and observe the stock movement
1. In the manager session, open Sales → the new sales order → Delivery.
2. Confirm the outgoing delivery shows the correct customer and ring, quantity 1.
3. Verify the quantity actually handed over is 1; select Picked if needed. Click Validate.
   Only validate after describing the physical handover; do not represent reservation
   as delivery. If a backorder dialog appears, stop and inspect the quantity before proceeding.
4. Refresh Jewelry Inventory: On Hand 0 and Available 0. This is the native stock movement;
   JewelOS has no separate inventory deduction field or custom stock engine.
5. Return to CRM and click Won for the opportunity. Marking Won is a native, explicit step.

## 7. Sell at the counter (Point of Sale)
1. As an administrator or POS manager, open Point of Sale → **Fictional Showroom** → Open Register.
2. Each tile shows the piece's purity and net weight (for example "18K · 4.800 g").
3. Search or scan the tag (`DEMO-ITEM-0001` style identifier) and add the piece.
4. Before selling, check the piece is not reserved for an enquiry: in this release the
   counter does not stop a reserved piece being sold (open decision on hold rules).
5. Pay in cash. The piece leaves free stock at once and, with Shopify connected, is
   marked to drop to 0 online.
6. End of day: close the register with the cash count; Point of Sale → Reporting →
   **Daily sales** shows today's totals by salesperson and category.
Selling a fictional piece here reduces demo stock; reset it with a native return as below.

## 8. Take in a repair
1. As a salesperson, open **Sales → Repairs** → New.
2. Choose the fictional customer, describe the problem, add intake photos, weight in
   (to 0.001 g), the estimate and the promised date (Scheduled Date), and the karigar.
3. **Print ticket** for the customer. **Send to karigar** moves it to *At karigar*.
4. When it comes back, enter the weight out and click **Back from karigar**. Any weight
   change beyond the tolerance (Settings → Inventory → Repair weight tolerance; 0 means
   any change) needs a manager's note before it can be accepted.
5. A manager with invoicing rights clicks **Create invoice**; then **Deliver** hands it
   back. Delivering without an invoice needs a manager's approval.
The demo seed includes one received and one at-karigar fictional repair.

## Reset after rehearsal (manager only)
Keep the sales order and delivery as evidence. For the fictional ring that was delivered,
open that completed Delivery, click Return, keep the returned ring quantity at 1 and create
its return transfer. Validate that incoming return. Refresh inventory and verify On Hand 1
and Available 1. This records a real native return rather than overwriting stock numbers.
Cancel a still-reserved, undelivered rehearsal order instead of using a return.
Re-running the fixture does not replenish sold pieces or duplicate its original enquiries.
Do not delete database volumes or adjust all stock to reset a demo.

## Finish
Ask questions in CLIENT_DEMO_FEEDBACK.md, record failures without disguising them, and
separate client requests from commitments. Pricing/discounts, permissions, individual-piece
tracking, follow-up automation and overselling controls are Sprint 2 decisions, not promises.
