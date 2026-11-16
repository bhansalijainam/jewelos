import math

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    jewelry_category = fields.Selection([
        ('ring', 'Ring'), ('necklace', 'Necklace'),
        ('bracelet', 'Bracelet'), ('earrings', 'Earrings'),
    ], string='Jewelry Category', index=True)
    metal_type = fields.Selection([
        ('gold', 'Gold'), ('silver', 'Silver'), ('platinum', 'Platinum'),
    ], index=True)
    purity = fields.Selection([
        ('18k', '18K'), ('22k', '22K'), ('24k', '24K'),
        ('925', '925 Silver'), ('950', '950 Platinum'),
    ], index=True)
    gross_weight = fields.Float('Gross Weight (g)', digits=(12, 3))
    net_metal_weight = fields.Float('Net Metal Weight (g)', digits=(12, 3))
    gemstone_type = fields.Selection([
        ('none', 'None'), ('diamond', 'Diamond'), ('ruby', 'Ruby'),
        ('emerald', 'Emerald'), ('sapphire', 'Sapphire'), ('pearl', 'Pearl'),
        ('other', 'Other'),
    ], default='none')
    gemstone_carat = fields.Float('Gemstone Weight (ct)', digits=(12, 3))
    certificate_number = fields.Char(index=True)
    certificate_authority = fields.Char()

    @api.constrains('jewelry_category', 'metal_type', 'purity', 'gross_weight',
                    'net_metal_weight', 'gemstone_carat', 'barcode', 'list_price')
    def _check_jewelry_details(self):
        purities = {'gold': {'18k', '22k', '24k'}, 'silver': {'925'}, 'platinum': {'950'}}
        for product in self.filtered('jewelry_category'):
            if product.purity not in purities.get(product.metal_type, set()):
                raise ValidationError(_('Choose a purity appropriate to the metal.'))
            weights = (product.gross_weight, product.net_metal_weight, product.gemstone_carat)
            if (not all(math.isfinite(value) for value in weights)
                    or product.gross_weight <= 0
                    or not 0 <= product.net_metal_weight <= product.gross_weight
                    or product.gemstone_carat < 0):
                raise ValidationError(_('Gross weight must be positive; net metal weight must be between zero and gross weight; gemstone carats cannot be negative.'))
            if not math.isfinite(product.list_price) or product.list_price < 0:
                raise ValidationError(_('Jewelry selling price cannot be negative.'))

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        # Native template creation sets barcode on the variant after constraints.
        # Delegated product.product creation validates once its own create completes.
        if self.env.context.get('create_product_product', True):
            products.product_variant_ids._check_jewelry_identifier()
        return products

    def write(self, values):
        result = super().write(values)
        if {'barcode', 'jewelry_category'} & values.keys():
            self.product_variant_ids._check_jewelry_identifier()
        return result


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def _check_jewelry_identifier(self):
        if any(product.jewelry_category and not product.barcode for product in self):
            raise ValidationError(_('Jewelry requires a unique Item Identifier (Barcode).'))

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        # Template-generated variants receive their barcode just after creation.
        for product, values in zip(products, vals_list):
            if not values.get('product_tmpl_id'):
                product._check_jewelry_identifier()
        return products

    def write(self, values):
        result = super().write(values)
        if {'barcode', 'product_tmpl_id'} & values.keys():
            self._check_jewelry_identifier()
        return result
