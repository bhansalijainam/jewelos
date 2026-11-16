# ECC integration

Inspected https://github.com/affaan-m/ecc at immutable commit
`ef648e01899ba3e8dc6371642deaaf64b4477775`.
ECC's `.codex/AGENTS.md` documents repository discovery in `.agents/skills/`;
its native plugin exposes all root `skills/`. We vendor only six relevant skills,
without global installation, plugin hooks, MCP dependencies or model/agent configuration.
MIT attribution is retained in `.agents/skills/ECC-LICENSE`.

## Selection and compatibility
| Need | Selected skill | Upstream source | Treatment |
|---|---|---|---|
| Product planning | jewelos-planning | agents/planner.md | Converted agent workflow to native SKILL.md; removed Claude tools/model declarations |
| Python development | python-patterns | skills/python-patterns/SKILL.md | Unmodified |
| Python testing | python-testing | skills/python-testing/SKILL.md | Unmodified; useful for Python helpers, Odoo runner takes precedence for addons |
| TDD | jewelos-tdd | skills/tdd-workflow/SKILL.md; python-testing | Adapted red/green/refactor and evidence; removed Node runner detector and frontend examples |
| Code review | jewelos-review | agents/python-reviewer.md; skills/verification-loop/SKILL.md | Converted to Codex skill; Odoo ACL/stock checks and accurate runner outcomes |
| Documentation | jewelos-docs | skills/living-docs-governance/SKILL.md | Adapted canonical documentation ownership to requested project files |

No Odoo-specific ECC skill was found in the inspected skill catalog. Generic Python
advice does not substitute for Odoo ORM, access-control or test-runner knowledge.
Rejected blueprint (Claude-specific requirements and orchestration), plan-canvas
(extra browser review server), documentation-lookup (mandatory Context7), frontend,
AI, marketing and deployment tooling. No upstream installer was executed.

## Reproduce installation
1. Clone ECC into a temporary location and check out the exact commit above.
2. Copy the two unmodified SKILL.md files from `skills/` into matching directories
   under this repository's `.agents/skills/`.
3. Retain the four reviewed adaptations already committed here; review source diffs
   before any update. They are adaptations, not byte-identical upstream skills.
4. Retain upstream LICENSE as ECC-LICENSE. Track upstream source and original hashes
   in ecc-source.json. Do not overwrite adaptations blindly during an update.
5. Run `python3 scripts/verify_skills.py` and `python3 scripts/verify_skills.py --native`.
6. Start a fresh Codex session in this repository; invoke `$jewelos-planning`,
   `$python-patterns`, `$jewelos-tdd`, `$python-testing`, `$jewelos-review`, or `$jewelos-docs`.

`--native` calls Codex app-server's local skills/list API without a model request or
agent execution. A writable Codex runtime state directory is required. File validation
alone verifies layout/integrity; it is not a substitute for native discovery.
Native discovery was executed with Codex 0.159.0-alpha.3: all six were enabled at repo
scope and errors was empty. The sandboxed first attempt failed on read-only runtime
state; rerunning with authorized runtime access succeeded. See VALIDATION.md.
