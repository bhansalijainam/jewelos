# JewelOS demo PRD

Status: proposed; foundation review required before implementation.

## Objective and users
Demonstrate a salesperson taking an enquiry about a jewelry piece through an assigned
CRM opportunity, quotation, confirmed order, and stock delivery. A manager maintains
inventory and supervises the pipeline. Use one company, warehouse and currency.
Assumption for rehearsal: INR, fixed tax-exclusive prices and no taxes on synthetic
quotes. Currency and pricing policy require client confirmation before real rollout.

## Acceptance criteria
| ID | Requirement | Observable acceptance |
|---|---|---|
| R1 | Jewelry inventory | Native product form lists unique SKU, metal, purity, gross/net metal weight in grams, gemstone description and selling price; fields searchable/filterable where useful |
| R2 | Enquiries linked to inventory | CRM opportunity shows synthetic customer, enquiry notes and one or more candidate products; links open the product records |
| R3 | Sales pipeline | Opportunity progresses New → Qualified → Quotation → Won; lost reason remains available |
| R4 | Salesperson assignment | Manager assigns a salesperson; that user can manage the assigned opportunity and quotation under native CRM/Sales rules |
| R5 | Quotations | Quote is linked to customer and opportunity, contains chosen product, quantity and fixed price; native printable quotation is usable |
| R6 | Inventory after sales | Confirmation reserves available stock; validating delivery reduces on-hand quantity; no second sale of an unavailable unique piece is silently permitted |

## Data rules
One physical piece is one stock-managed product/SKU, initial quantity 1. No variants or
serial tracking in this first demo. Metals: gold, silver, platinum; purity is a documented
selection appropriate to the metal (e.g. gold 18K/22K). Gross weight > 0,
0 ≤ net metal weight ≤ gross weight, price ≥ 0. Gemstone description is optional,
and no gem valuation or live metal-rate calculation is included.
Native product quantity is authoritative; never maintain a second quantity field.
Availability must be rechecked on order confirmation; concurrency risk is covered
by an explicit backlog test and decision before claiming double-sale prevention.

## Non-goals
AI inference, WhatsApp/email integrations, payments, invoicing/accounting localization,
barcode hardware, ecommerce, separate frontend, multi-company, returns UI, and production
hosting. Returns/cancellation affect stock semantics and remain explicit follow-ups.

## Demo completion gate
All R1–R6 demonstrated with synthetic data; addon behavioral/ACL tests executed;
repeatable rehearsal from a clean demo database; known limitations disclosed.
Foundation startup alone does not meet this gate. Feedback is captured in CLIENT_FEEDBACK.md.
