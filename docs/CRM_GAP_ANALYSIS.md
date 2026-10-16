# JewelOS versus native Odoo CRM

Inspected 2026-10-16 against the repository and the running pinned Odoo 18 Community
source. This is source/configuration assessment, not a new application test run.
REA_ASSESSMENT.md remains applicable: use the available Odoo source/native modules;
REA is optional research tooling and has not been installed or executed.

## What the existing demo already exercises
Inventory-linked opportunities, multiple interested pieces with images/availability,
customer budget/preferences, source, salesperson assignment and own-document permissions,
New/Qualified/Quotation/Won stages, native quotation links and sales/stock handover.
Historical executed evidence: SPRINT1_VALIDATION.md. No new test-pass claims here.

## Native capabilities versus actual gaps
| Capability | Current evidence / status | Smallest useful next step |
|---|---|---|
| Calls, meetings, to-do activities and overdue follow-ups | CRM inherits mail.activity.mixin; Activities UI already native. Our next_followup_date is only a custom date and does not create/update an activity | Connect that date to one native follow-up activity, with assignee/deadline/completion rules and duplicate prevention |
| Notes and interaction history | Native mail.thread/chatter is present; internal notes usable. External customer communication is not configured | Use native notes now; configure email only after choosing a real mailbox and testing routing |
| Priority and tags | Native priority/tag_ids fields and CRM views present; no jewelry-specific tag vocabulary seeded | Configure a few fictional tags (e.g. Bridal, Repeat Visit) and demonstrate native filtering |
| Lost opportunities / reasons | Native lost_reason_id and Lost action present; current demo concentrates on Won | Configure agreed fictional lost reasons and rehearse a lost opportunity and reporting |
| Expected revenue, probability, closing date | Native fields present. The fictional demo does not establish forecast quality or a forecasting process | Define expected revenue versus customer budget, set a few closing dates, and validate native pipeline reports |
| Activity/pipeline reporting | Native crm_activity_report and opportunity graph/pivot views present; not part of the validated demo | Demonstrate salesperson workload, overdue activities, pipeline by stage and won/lost views with meaningful fixtures |
| Incoming lead intake and lead conversion | Native CRM supports leads/mail gateway, but our flow creates opportunities directly | Keep manual enquiry intake for the demo; validate a chosen inbox/form channel and lead conversion only if needed |
| Assignment | Native user/team assignment works and is tested; automatic routing/escalation is not configured or tested | Confirm own/team/all visibility and routing rules with the client before adding automation |
| Product-to-quotation handoff | Native quote action preserves customer/opportunity/assignee; final product is selected manually | Optional small addon action for explicitly selected candidates; never automatically quote every alternative |
| Reservation / double-sale policy | Native stock reservation works; another stockless order can still confirm | Decide hold duration/exclusivity, then add transaction/concurrency tests and a narrow guard if required |
| Jewelry pricing breakdown | Demo uses a fixed price and fictional tax-free products; no live metal/making-charge valuation | Obtain client pricing examples and reuse native pricelists, taxes and quote lines before custom calculations |

Source presence does not establish configuration, service connectivity or an exercised
user journey. The Odoo marketing website includes products outside this deployment;
we do not claim all advertised features are Community features or installed here.

## Recommended next demo increment
1. Native follow-up activities tied to the existing date and assigned salesperson.
   Acceptance: creating/rescheduling/reassigning creates exactly one intended activity;
   completion/cancellation has a documented rule; other users' access remains enforced.
2. Native priority/tags and lost reasons, with fictional examples and a short walkthrough.
3. Native reporting demo with verified filters and useful sample revenue/closing dates.

Do not add another CRM, separate dashboard frontend, speculative AI, WhatsApp integration
or a general scheduler. Mail, automated routing, pricing and reservation policies need
specific configuration/client decisions. Public hosting remains a separate unresolved
prerequisite in DEMO_DEPLOYMENT.md; REA does not provide deployment.
