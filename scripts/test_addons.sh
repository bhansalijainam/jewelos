#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# Isolated test DB; never install tests into the client rehearsal database.
# HTTP stays on (container-internal port 8070) so HttpCase webhook tests run.
database=jewelos_test_sprint1
addons=jewelry_inventory,jewelry_enquiry_crm,jewelry_shopify,jewelry_pos,jewelry_repair
docker compose exec -T odoo /entrypoint.sh odoo \
  -d "$database" --init "$addons" --update "$addons" \
  --test-enable --test-tags /jewelry_inventory,/jewelry_enquiry_crm,/jewelry_shopify,/jewelry_pos,/jewelry_repair \
  --db-filter="^${database}\$" --http-port=8070 --stop-after-init --without-demo=all --max-cron-threads=0
