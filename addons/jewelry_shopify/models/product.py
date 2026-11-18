from odoo import api, fields, models

SYNC_FIELDS = {
    'name', 'list_price', 'barcode', 'default_code', 'active', 'description_sale', 'image_1920',
    'shopify_published', 'jewelry_category', 'metal_type', 'purity', 'gross_weight',
    'net_metal_weight', 'gemstone_type', 'gemstone_carat', 'certificate_number', 'certificate_authority',
}


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    shopify_published = fields.Boolean('Publish on Shopify', copy=False,
        help='List this piece on the connected Shopify store. Unticking archives it there.')
    shopify_state = fields.Selection([('pending', 'Pending'), ('synced', 'Synced'), ('error', 'Error')],
        compute='_compute_shopify_state', compute_sudo=True, string='Shopify sync')
    shopify_last_error = fields.Text(compute='_compute_shopify_state', compute_sudo=True)

    def _compute_shopify_state(self):
        bindings = self.env['jewelry.shopify.binding'].search(
            [('product_id', 'in', self.product_variant_ids.ids)])
        for template in self:
            binding = bindings.filtered(lambda b: b.product_id.product_tmpl_id == template)[:1]
            template.shopify_state = binding.state
            template.shopify_last_error = binding.last_error

    def write(self, values):
        result = super().write(values)
        if SYNC_FIELDS & values.keys():
            self.env['jewelry.shopify.binding']._mark_products(
                self.with_context(active_test=False).product_variant_ids)
        return result


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def write(self, values):
        result = super().write(values)
        if SYNC_FIELDS & values.keys():
            self.env['jewelry.shopify.binding']._mark_products(self)
        return result
