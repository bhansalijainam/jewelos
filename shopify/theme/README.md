# JewelOS jewelry theme pieces

Drop-in files for any Online Store 2.0 Shopify theme (for example Dawn). They show the
`jewelry.*` metafields JewelOS publishes from Odoo as a "Piece details" table on product pages.
These are original JewelOS files; they don't replace or copy a theme.

| File | Purpose |
|---|---|
| `snippets/jewelry-specs.liquid` | The spec table. Renders nothing for non-jewelry products |
| `sections/jewelry-specs.liquid` | "Jewelry details" section for product templates (heading, show certificate) |
| `assets/jewelry-specs.css` | Styles; uses the theme's text colour where available |

## Install (theme editor, no code tools needed)
1. Shopify admin → Online Store → Themes → your theme → **⋯ → Edit code**.
2. For each file above, open the matching folder, choose **Add a new snippet / section / asset**
   with the same name, and paste the contents.
3. Back in **Customize**, open a product page, choose **Add section → Jewelry details**, and
   drag it under the product information. Save.

Run "Set up storefront" in Odoo first, so the metafield definitions exist. Without them the
table still works, but the fields are not storefront-visible.

## Checks run (2026-11-18)
- Shopify Theme Check (`@shopify/theme-check-node` 4.0.2) on a scratch theme skeleton with
  these files: 0 offenses. A planted unknown filter was reported, so the check is real.
- Rendered with LiquidJS 10.30.1 (strict filters) for a diamond ring, a plain ring with the
  certificate hidden, and a non-jewelry product (empty output); screenshot reviewed.
- Not yet checked on a real Shopify store.
