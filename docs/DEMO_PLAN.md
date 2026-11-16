# Demo plan

Sprint 1 implements the inventory → enquiry → CRM → quotation → sale → delivery slice.
Use [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md) for the non-engineer walkthrough and native reset.
Use [SPRINT1_VALIDATION.md](SPRINT1_VALIDATION.md) for actual executed evidence and gaps.

Dataset: 15 illustrated fictional jewelry products (rings, necklaces, bracelets, earrings),
10 fictional customers, 12 linked enquiries, 3 own-document salespeople and 1 manager.
18K/22K gold examples include diamonds, plain pieces, ruby, emerald and sapphire. The primary
ring is DEMO-J001, ₹45,000, initial On Hand 1. No real photos, contacts or customer data.

Confirm reservation (on-hand unchanged) separately from explicit delivery validation
(on-hand decreases). Do not demonstrate or promise double-sale prevention; stockless
confirmation/backordering is native Odoo behavior and deferred policy.

Client readiness requires: addons installed, fictional fixture seeded, unique credentials,
primary ring available, demonstrated role access, full behavioral workflow tests and live
rehearsal evidence. No public deployment readiness is claimed.
