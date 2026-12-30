#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
case "${1:-}" in
  setup)
    if [[ ! -f .env ]]; then
      umask 077
      python3 - <<'PY'
from pathlib import Path
import secrets
# Preserve existing config; no credential is printed.
with Path('.env').open('x') as f:
    f.write('POSTGRES_PASSWORD=' + secrets.token_urlsafe(32) + '\n')
PY
    fi
    docker compose config --quiet
    docker compose pull
    ;;
  init)
    docker compose up -d --wait db
    docker compose stop odoo
    docker compose run --rm --no-deps odoo odoo \
      -d jewelos_demo --init crm,sale_management,sale_crm,sale_stock,stock,jewelry_inventory,jewelry_enquiry_crm,jewelry_shopify,jewelry_pos,jewelry_repair \
      --without-demo=all --stop-after-init --no-http
    ;;
  up) docker compose up -d --wait --wait-timeout 300 ;;
  smoke)
    smoke_env=()
    [[ -z "${ODOO_SMOKE_LOGIN:-}" ]] || smoke_env+=(-e ODOO_SMOKE_LOGIN)
    [[ -z "${ODOO_SMOKE_PASSWORD:-}" ]] || smoke_env+=(-e ODOO_SMOKE_PASSWORD)
    docker compose exec -T "${smoke_env[@]}" odoo python3 - < scripts/smoke.py
    ;;
  demo-data) python3 scripts/seed_demo.py ;;
  demo-check) python3 scripts/check_demo.py ;;
  test) ./scripts/test_addons.sh ;;
  logs) docker compose logs --tail=100 "${2:-odoo}" ;;
  down) docker compose down ;;
  *) echo 'Usage: scripts/dev.sh {setup|init|up|smoke|demo-data|demo-check|test|logs [service]|down}' >&2; exit 2 ;;
esac
