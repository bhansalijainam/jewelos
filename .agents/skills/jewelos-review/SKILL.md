---
name: jewelos-review
description: Review JewelOS Python/Odoo and foundation diffs for correctness, security and demo scope.
license: MIT
---

# jewelos-review

Adapted from ECC agents/python-reviewer.md and skills/verification-loop/SKILL.md.
Inspect the full change, including staged/untracked files, then review affected code and docs.
Prioritize security (ACLs, record rules, sudo, SQL/command injection and secrets), correctness
(ORM lifecycle, constraints, cancellation, stock availability and concurrency), then maintainability.
Respect Odoo idioms over generic typing/dataclass recommendations. Check view inheritance,
module dependencies, native quotation links and tests run as ordinary salespeople.
For foundation changes parse Compose, validate pins and local exposure, initialize native apps,
check authenticated smoke and persistence. Do not invent commands or test results.
Report severity, file/line, concrete failing scenario and remedy. Separate blockers, suggestions
and unverified behavior. Confirm no application implementation before foundation approval.
