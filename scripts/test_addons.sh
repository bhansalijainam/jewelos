#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# Isolated test DB; never install tests into the client rehearsal database.
database=jewelos_test_sprint1
docker compose exec -T odoo /entrypoint.sh odoo \
  -d "$database" --init jewelry_inventory,jewelry_enquiry_crm \
  --update jewelry_inventory,jewelry_enquiry_crm \
  --test-enable --test-tags /jewelry_inventory,/jewelry_enquiry_crm \
  --http-port=8070 --stop-after-init --without-demo=all --no-http --max-cron-threads=0
