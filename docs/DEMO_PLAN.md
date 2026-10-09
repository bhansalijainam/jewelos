# Demo plan

Status: planned; custom application is not implemented. Target duration: 8–10 minutes.

## Rehearsal prerequisites
Foundation approved; tasks D1–D8 completed; start with setup/init/up/smoke in README.
Use synthetic data only. Seed via a reviewed opt-in fixture after implementation, not
upstream demo data. Create manager and two salespeople with native access groups;
change initial admin password. Disable outgoing mail and external integrations.

## Proposed synthetic dataset
| SKU | Item | Metal / purity | Gross / net grams | Gemstone | Price INR | On-hand |
|---|---|---|---|---|---|---|
| DEMO-R001 | Demo gold ring | Gold / 18K | 5.2 / 4.8 | Synthetic diamond description | 45000 | 1 |
| DEMO-N001 | Demo necklace | Gold / 22K | 12 / 12 | None | 100000 | 1 |
| DEMO-S001 | Demo pendant | Silver / 925 | 8 / 7.5 | Synthetic blue stone | 3500 | 1 |

Customers: Demo Customer One (`customer.one@example.com`) and Demo Customer Two.
Assignees: Demo Sales One and Demo Sales Two. No copied names, telephone numbers or records.

## Walkthrough and observable proof
1. Manager opens ring: show jewelry attributes, fixed price and quantity 1 (R1).
2. Create Customer One enquiry about ring and necklace; navigate product links (R2).
3. Assign Sales One and move New → Qualified (R3/R4).
4. Log in as Sales One; create native quotation from opportunity, choose ring, quantity 1;
   inspect customer, price and printable quotation (R5).
5. Move opportunity to Quotation; confirm sales order. Show delivery and reserved stock;
   on-hand remains 1 until handover (R6).
6. Validate delivery. Show on-hand 0 and unavailable ring; mark opportunity Won.
7. Attempt another ring sale and show the reviewed unavailable-piece behavior.
8. Capture feedback; explain AI is future scope, and this demo proves operational workflow.

## Exit and reset
Record R1–R6 pass/fail, database/image versions and observed limitations. Do not call the
demo ready if any acceptance step fails. Rehearse on a disposable Compose project/database;
never delete shared volumes to reset. Recreate only explicitly identified disposable
rehearsal data after preserving any feedback. Re-run fixture once clean seed support exists.
Fallback: disclose a failed step and show the captured test evidence; do not fake success.
