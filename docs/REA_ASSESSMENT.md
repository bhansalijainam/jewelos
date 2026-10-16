# REA fit for JewelOS

Inspected 2026-10-16: https://github.com/morluto/rea at
`4838f444939677107902549c59b73439e14d3ae9` (package.json version 6.5.0).
Sources: upstream README, docs/installation.md, docs/browser-observation.md, package.json
and LICENSE. Source inspection only; REA was not installed or executed.

REA means Reverse Engineer Anything. It provides a CLI/MCP and investigation workflows
for native binaries, JavaScript/Electron, websites and other artifacts. Website tooling
can observe DOM/accessibility/scripts/network metadata through a dedicated Chrome CDP
session. Codex setup is supported. It is not an ERP, Odoo module collection, website
builder or automatic feature import tool. Its browser evidence does not recover a
website's private backend or establish feature parity.

## Recommendation
Keep it outside JewelOS's runtime and current deployment. Odoo Community source and
native module behavior are already available; our Python/ORM extensions and existing
browser tests are a simpler route to useful jewelry workflows. REA's native decompiler
and device tooling add no value to this demo. No installer, global MCP config, provider
engine or upstream skill was added.

REA could be evaluated later as optional development tooling for one specific browser
interaction where source inspection and existing Playwright evidence are insufficient.
Use a dedicated browser profile and bounded feature question, record findings and unknowns,
then independently implement and test the chosen behavior in an Odoo addon.
Its code is MIT; bundled third-party tools retain their own terms. The upstream CLI
requires Node ^22.19, ^24.11 or >=26; a compatible browser is needed for web observation.

## Odoo-inspired feature choices
| Client value | Direct Odoo route | Recommendation |
|---|---|---|
| Follow-up reminders | Native CRM Activities and scheduling | First candidate after looking at the demo |
| Jewelry price breakdown / discounts | Native price lists, quotation lines and approved custom fields | Confirm metal/making-charge/tax examples with client first |
| Piece reservations | Native stock reservations plus an agreed jewelry-specific policy | Prioritize policy and concurrency tests before promising exclusivity |
| Better product presentation | Native product images, filters and views | Improve within the Odoo UI based on feedback |
| Dashboard / extra apps | Check Community availability and native reporting | Choose one concrete need; Odoo website also advertises apps outside our current scope |

No claim that Odoo's public marketing site describes features installed in our demo.
No website clone, separate frontend, Enterprise-code import or speculative AI work is
part of this assessment. Deploy the existing vertical slice first, then choose a small
feature from actual demo feedback.
