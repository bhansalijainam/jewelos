from odoo import api, models

JEWELRY_POS_FIELDS = ['jewelry_category', 'metal_type', 'purity', 'net_metal_weight']


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model
    def _load_pos_data_fields(self, config_id):
        # Jewellery details shown on the counter tile (see static/src/product_card.xml).
        return super()._load_pos_data_fields(config_id) + JEWELRY_POS_FIELDS
