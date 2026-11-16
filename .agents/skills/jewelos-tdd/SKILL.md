---
name: jewelos-tdd
description: Odoo test-driven development with actual RED/GREEN evidence; use after foundation approval for custom addons.
license: MIT
---

# jewelos-tdd

Adapted from ECC skills/tdd-workflow/SKILL.md and skills/python-testing/SKILL.md.
Resolve the runner from this repository: Odoo native tests, not npm or generic pytest.
For each approved task, map acceptance criteria to addon TransactionCase/Form tests;
use HttpCase for UI where useful. Write a behavioral test, run it and confirm it fails
because the behavior is missing, not because dependencies or syntax are broken.
Only then implement the smallest addon change, rerun the same tests, and refactor after GREEN.
Check nonzero selected test counts; record command, failure reason, passing count and skips.
Use isolated test databases and synthetic fixtures; never reset a shared demo database.
Test constraints, access as a non-admin, quotations and stock reservation/delivery.
Record coverage only if actually measured; no 80% claim without an executed coverage run.
Do not test Odoo by duplicating its implementation. No core edits or extra frontend tools.
