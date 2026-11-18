# Shopify store setup runbook

For the person creating the store; no coding needed. It takes about 30 minutes.
Everything in the demo store is **fictional**: products, prices, certificates, policies and
contact details. Engineering background is in [SHOPIFY.md](SHOPIFY.md).

## What you'll end up with
- All jewelry pieces from Odoo on Shopify, with photos, price and live stock (1 or 0).
- A "Piece details" table on each product page: metal, purity, weights, gemstone, certificate.
- Collections: Rings, Necklaces, Bracelets, Earrings, 18K Gold, 22K Gold, Diamond,
  Coloured Gemstones. A main menu linking them, plus About, Shipping, Returns and exchange,
  Certification and hallmark, and Contact pages.
- Filters by metal, purity, gemstone and category, using Shopify's Search & Discovery app.
- Shopify orders appear in Odoo as confirmed sales orders. Validating the delivery in Odoo
  marks them fulfilled on Shopify.

## Step 1: Create the development store (you)
1. Sign up for a free **Shopify Partner** account at shopify.com/partners.
2. In the Partner dashboard: **Stores → Add store → Development store**, for testing and
   building. Note its domain, like `jewelos-demo.myshopify.com`.
3. Create an app for this store with Admin API access. Use the current Shopify flow; app
   creation moves between the store admin and the Partner/Dev Dashboard, so follow Shopify's
   prompts. Grant:
   - products: read and write; inventory: read and write; locations: read;
   - orders: read; fulfillments (merchant-managed): read and write;
   - online store pages / navigation / content: read and write, for pages and the menu.
4. Install the app on the store and copy the **Admin API access token** and the
   **API secret key**. Keep them private: not in chat, email or Git.

## Step 2: Connect Odoo
On Render: service → Environment → set `SHOPIFY_SHOP` (the domain),
`SHOPIFY_ACCESS_TOKEN` and `SHOPIFY_API_SECRET`, then redeploy. Or in Odoo as an
administrator: **Sales → Configuration → Shopify → New**, and fill in the same three values.

**Before going further, ask engineering to run "Verify the adapter" in SHOPIFY.md.**
The Shopify calls have not yet been checked against a real store.

Then, on the store record in Odoo:
1. **Test connection.** It should show the store name and fill in the location.
2. **Set up storefront.** It creates the metafield definitions, collections, pages and main
   menu. The *Storefront setup* tab lists each item as Done or Error. Running it again retries
   only the errors.

## Step 3: Publish the catalog
Odoo → **Jewelry Inventory** → select pieces → **Actions → Publish on Shopify**. Each piece's
Shopify tab moves from *Pending* to *Synced* within a few minutes. Stock pushed is the
**free** quantity, so a piece reserved in the showroom shows 0 online.

## Step 4: Theme and filters (Shopify admin)
1. Add the "Jewelry details" section using the [theme README](../shopify/theme/README.md).
2. Install Shopify's free **Search & Discovery** app. Add filters for the product
   metafields Metal, Purity, Gemstone and Jewelry category, plus Price and Availability.
3. Online Store → Navigation: make sure the theme header uses **Main menu**.
4. Settings → Policies: Shopify keeps refund/shipping policies here. Copy the fictional text
   from the Shipping and Returns pages, or link to those pages.

## Step 5: Test order (connect-day checklist)
1. Settings → Payments: enable the test gateway (**Bogus Gateway** on development stores).
2. Buy one ring on the storefront.
3. In Odoo, check each of these:
   - [ ] a sales order "Shopify #100x" exists, confirmed;
   - [ ] the ring shows Available 0;
   - [ ] the Shopify stock for that ring is 0.
4. Odoo: validate the delivery. Check that the Shopify order shows **Fulfilled** within a few
   minutes.
5. Cancel a second test order in Shopify. Check that the Odoo order is cancelled and the
   piece is back to 1.
6. Edit a piece's price in Odoo. Check that Shopify shows the new price; the image is not
   re-uploaded.
7. Write the results in SHOPIFY.md under Evidence.

## If something goes wrong
- A piece stuck on **Error**: its Shopify tab shows the reason. Fix it and save the product
  to retry.
- An order marked **Needs attention**: open its to-do. It names the unknown item or the
  missing stock.
- Webhooks are optional. Odoo also checks Shopify for new orders every 5 minutes.
