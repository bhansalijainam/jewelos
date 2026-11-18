from odoo import api, fields, models


class StockQuant(models.Model):
    _inherit = 'stock.quant'

    # Every on-hand or reservation change goes through these two methods, so free stock
    # on Shopify follows sales, deliveries, receipts, returns and adjustments.
    @api.model
    def _update_available_quantity(self, product_id, location_id, *args, **kwargs):
        result = super()._update_available_quantity(product_id, location_id, *args, **kwargs)
        self.env['jewelry.shopify.binding']._mark_products(product_id)
        return result

    @api.model
    def _update_reserved_quantity(self, product_id, location_id, *args, **kwargs):
        result = super()._update_reserved_quantity(product_id, location_id, *args, **kwargs)
        self.env['jewelry.shopify.binding']._mark_products(product_id)
        return result


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    shopify_fulfillment_state = fields.Selection(
        [('pending', 'Pending'), ('done', 'Sent to Shopify'), ('error', 'Error')],
        string='Shopify fulfilment', copy=False, readonly=True, index=True)

    def _action_done(self):
        result = super()._action_done()
        shopify = self.filtered(lambda p: p.picking_type_code == 'outgoing' and p.state == 'done'
                                and p.sale_id.shopify_order_gid and not p.shopify_fulfillment_state)
        if shopify:
            shopify.sudo().shopify_fulfillment_state = 'pending'
            self.env['jewelry.shopify.store']._trigger_sync()
        return result
