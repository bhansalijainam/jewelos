# Shopify sync (`jewelry_shopify`, Phase 1)

Status, 2026-11-18: the Odoo side is built and tested with a fake Shopify. The calls to the
real Shopify API are **written but not verified**. The build environment could not reach
shopify.dev, and no Shopify store exists yet. Do not connect a live store until
"Verify the adapter" below has been done.

## What it does
| Flow | Behaviour |
|---|---|
| Publish | Tick **Publish on Shopify** on a jewelry product (Shopify tab). The piece is listed with title, specs, tags, `jewelry.*` metafields, SKU, barcode and price |
| Stock | Shopify always shows Odoo's **free stock** (on hand minus reserved). A piece reserved or sold in the showroom drops to 0 online. Every stock change triggers a push |
| Unpublish/archive | The Shopify listing is set to archived, never deleted |
| Orders | A Shopify order becomes one confirmed Odoo sales order (customer matched by email). Confirming it reserves the piece natively. Importing the same order twice gives one Odoo order |
| Problems | Unknown items or a piece with no free stock are still imported. The order gets *Needs attention* and a to-do for the store's responsible user. Nothing is dropped silently |
| Cancel | A Shopify cancellation cancels the Odoo order and frees the piece |
| Fulfilment | Validating the Odoo delivery marks it for Shopify fulfilment, sent by the next sync |

One cron job ("JewelOS: Shopify sync", every 5 minutes) does the pushing, fulfilment and
order polling. Product, stock and delivery changes trigger it immediately. Webhooks at
`/jewelos/shopify/webhook` give instant order import on a public HTTPS host. Polling covers
missed webhooks, and is the only order path for local development.

Limitation: two buyers can still sell the same one-off piece within the few seconds before the
push. Shopify's `DENY` policy blocks a second *online* sale. A showroom/online clash is
flagged on the imported order, not prevented (see the reservation policy in TASKS.md).

Shopify prices are imported as paid, with taxes cleared on those lines. GST handling
arrives with Phase 2 pricing.

## Security
- Access token and webhook secret are fields only Settings administrators can read
  (`base.group_system`). Salespeople cannot open the store record (tested).
- Webhooks are rejected with 401 unless `X-Shopify-Hmac-Sha256` matches an HMAC-SHA256 of
  the raw body using the store's secret. Nothing is parsed before that check (tested).
- Sync errors are stored on the listing without credentials.
- `sudo()` is used only for integration bookkeeping: binding state, the webhook store lookup
  and order import after signature verification.

## Set up a development store (account owner)
1. Create a free Shopify Partner account and a **development store**.
2. Create an app for that store with Admin API access. Scopes: products and inventory
   (write), locations (read), orders (read), fulfilments (write). Use the names Shopify's
   app setup currently shows. Note the **Admin API access token** and the app's **API secret**.
3. Odoo → Sales → Configuration → Shopify → New: enter the domain
   (`your-store.myshopify.com`), token and secret. Then click **Test connection**, which fills
   the location.
   - On Render, set `SHOPIFY_SHOP`, `SHOPIFY_ACCESS_TOKEN`, `SHOPIFY_API_SECRET` and optional
     `SHOPIFY_LOCATION_ID` in the service's Environment and redeploy.
   - The launcher creates or updates the store from them. It needs all three or none.
4. In Shopify, add order webhooks (`orders/create`, `orders/updated`, `orders/cancelled`) to
   `https://<your Odoo host>/jewelos/shopify/webhook`.
5. Never paste the token or secret into chat, Git or tickets.

## Verify the adapter (required before live use)
All Shopify field names live in `addons/jewelry_shopify/services/shopify_adapter.py`.
It is marked UNVERIFIED and pins API version `2026-01` by default. With the dev store
connected:
1. Introspect the schema, or check in Shopify's GraphiQL app, for each document:
   - `productSet` (`ProductSetInput`, `ProductVariantSetInput`, `inventoryItem.sku`);
   - `inventorySetQuantities` (whether `ignoreCompareQuantity` or a compare/idempotency
     field is required);
   - `productUpdate`, `orders` query fields, and `fulfillmentOrders` / `fulfillmentCreate`.
2. Fix names in that one file. The rest of the addon uses plain dicts and needs no change.
3. Run the live checks below and record the results here.

Also check `stagedUploadsCreate`, `metafieldDefinitionCreate` (the `access`/`capabilities`
fields), `collectionByHandle`/`collectionCreate` (`ruleSet`), `pages`/`pageCreate`, and
`menus`/`menuCreate`/`menuUpdate`. These were added for the storefront (2026-11-18).
Store creation and setup for non-engineers: [SHOPIFY_STORE_SETUP.md](SHOPIFY_STORE_SETUP.md).

## Evidence
- `scripts/dev.sh test`:
  - RED: 15 failed and 1 error of the 18 new tests against a fields-only skeleton.
  - GREEN: **36 tests, 0 failed, 0 errors** (18 existing + 18 Shopify).
  - Covered: payload/metafields, the hash skip, free stock 0 after reservation (also as a
    salesperson), unpublish → archive, error recorded without the token and retried, the
    unconfigured store making no calls, domain validation, idempotent import, the
    unknown-item flag and activity, the stock-conflict flag, cancel freeing stock,
    fulfilment queue → push, the poll import, salesperson access denied, and the webhook
    HMAC (valid / tampered / missing).
- The test script now scopes HTTP to the test database (`--db-filter`). Before that, HttpCase
  requests reached the demo database and returned 404.
- `python3 -m unittest tests.test_hosted_entrypoint tests.test_codespaces_config`: 21 passed
  (4 new Shopify launcher tests went RED, then GREEN).
- Render-like simulation:
  - First boot ran on the previous image; the redeploy used the new image with Shopify env
    vars.
  - The addon was installed on the existing database, the store was created from the env,
    the token was stored, and 15 products were intact.
  - The salesperson was denied store access, and an unsigned webhook got 401.
  - In the browser, ticking Publish showed "Pending" with 0 page errors. No Shopify call was
    made because the location ID was unset.
- Local demo database: addon installed; `demo-check` passed.

- Storefront step (2026-11-18): 8 new Odoo tests went RED (5 failed, 2 errors against a
  skeleton; the page test passed trivially there with no pages), then **44/44 GREEN**.
  They cover:
  - setup creates every item once and a re-run makes no calls;
  - one failing collection doesn't stop the rest and is retried alone;
  - the menu gets the created IDs; pages are fictional; definitions cover every payload
    metafield;
  - an image is uploaded once, skipped on a price change and re-sent when it changes;
  - bulk publish affects jewelry only; a salesperson cannot run setup.
- Theme: Theme Check 0 offenses (a planted error was detected); LiquidJS render reviewed.
- Demo walkthrough (2026-11-18) found that Publish/Unpublish were missing from the Jewelry
  Inventory Actions menu. That list shows product variants, but the actions were bound to
  templates, and the test had called the action directly. A regression test checking the
  binding model went RED, then the actions were rebound to variants: **45/45 GREEN**.
  The browser now shows both actions.

Not verified: any call to a real Shopify store, the GraphQL field names, webhook delivery
from Shopify, or fulfilment on Shopify.
