# JewelOS demo foundation on Odoo Community

JewelOS needs a repeatable Odoo demo environment and an agreed scope before application
implementation. This foundation prepares Odoo Community 18 with PostgreSQL 16.13,
installs native CRM/Sales/Inventory, and documents the enquiry-to-quotation-to-delivery
journey. Custom addons remain an empty extension boundary pending foundation review.

## Included
- All six requested project documents and AGENTS.md review gate.
- Six narrowly selected ECC/Codex skills, pinned source provenance and MIT attribution.
- Digest-pinned Compose services, persistent volumes, ignored local credentials,
  loopback-only HTTP and initialization/startup/authenticated smoke helpers.
- Eight small implementation tasks with dependencies and observable acceptance criteria.

## Validation
See [VALIDATION.md](VALIDATION.md) for executed commands, outcomes and corrected failures.
Application acceptance tests, jewelry logic, seed fixtures and customer demo rehearsal
are not implemented or claimed as passing.

## Review decisions
Confirm unique SKU per piece, fixed price, native CRM opportunities for enquiries,
Odoo 18/PostgreSQL 16, and native reservation followed by explicit delivery validation.
Review this foundation before authorizing implementation. No Odoo core changes.
