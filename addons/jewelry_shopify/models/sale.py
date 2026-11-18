from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    shopify_order_gid = fields.Char('Shopify order ID', copy=False, readonly=True, index=True)
    shopify_store_id = fields.Many2one('jewelry.shopify.store', copy=False, readonly=True)
    shopify_needs_attention = fields.Boolean(copy=False,
        help='Set when an imported Shopify order had unknown items or could not reserve stock.')

    _sql_constraints = [('shopify_order_unique', 'unique(shopify_order_gid)',
                         'This Shopify order has already been imported.')]
