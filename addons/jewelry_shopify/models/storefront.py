from odoo import api, fields, models
from odoo.tools import file_open

# Every metafield the listing payload sends (ShopifyBinding._shopify_payload) is defined here
# so Shopify shows it on the storefront and Search & Discovery can filter on it.
METAFIELDS = [
    ('category', 'Jewelry category', 'single_line_text_field', True),
    ('metal', 'Metal', 'single_line_text_field', True),
    ('purity', 'Purity', 'single_line_text_field', True),
    ('gross_weight_g', 'Gross weight (g)', 'number_decimal', False),
    ('net_metal_weight_g', 'Net metal weight (g)', 'number_decimal', False),
    ('gemstone', 'Gemstone', 'single_line_text_field', True),
    ('gemstone_weight_ct', 'Gemstone weight (ct)', 'number_decimal', False),
    ('certificate_number', 'Certificate number', 'single_line_text_field', False),
    ('certificate_authority', 'Certificate authority', 'single_line_text_field', False),
]

# Smart collections fill themselves from the product type and tags the payload sends.
COLLECTIONS = [
    ('rings', 'Rings', 'TYPE', ['Ring']),
    ('necklaces', 'Necklaces', 'TYPE', ['Necklace']),
    ('bracelets', 'Bracelets', 'TYPE', ['Bracelet']),
    ('earrings', 'Earrings', 'TYPE', ['Earrings']),
    ('gold-18k', '18K Gold', 'TAG', ['18K']),
    ('gold-22k', '22K Gold', 'TAG', ['22K']),
    ('diamond', 'Diamond', 'TAG', ['Diamond']),
    ('coloured-gemstones', 'Coloured Gemstones', 'TAG', ['Ruby', 'Emerald', 'Sapphire']),
]

PAGES = [
    ('about', 'About us'),
    ('shipping', 'Shipping'),
    ('returns', 'Returns and exchange'),
    ('certification', 'Certification and hallmark'),
    ('contact', 'Contact'),
]


class ShopifyStorefront(models.AbstractModel):
    _name = 'jewelry.shopify.storefront'
    _description = 'Shopify storefront definitions'

    @api.model
    def _definitions(self):
        pages = []
        for handle, title in PAGES:
            with file_open(f'jewelry_shopify/data/storefront/{handle}.html') as page:
                pages.append({'handle': handle, 'title': title, 'body_html': page.read()})
        collections = [{
            'handle': handle, 'title': title,
            # Several values mean "any of these" (a disjunctive rule set).
            'disjunctive': len(values) > 1,
            'rules': [{'column': column, 'relation': 'EQUALS', 'condition': value} for value in values],
        } for handle, title, column, values in COLLECTIONS]
        return {
            'metafields': [{'namespace': 'jewelry', 'key': key, 'name': name, 'type': kind,
                            'filterable': filterable, 'owner_type': 'PRODUCT'}
                           for key, name, kind, filterable in METAFIELDS],
            'collections': collections,
            'pages': pages,
            'menu': {'handle': 'main-menu', 'title': 'Main menu', 'items':
                     [{'title': c['title'], 'kind': 'collection', 'handle': c['handle']} for c in collections]
                     + [{'title': title, 'kind': 'page', 'handle': handle} for handle, title in PAGES]},
        }


class ShopifySetupItem(models.Model):
    _name = 'jewelry.shopify.setup.item'
    _description = 'Shopify storefront setup item'
    _order = 'id'

    store_id = fields.Many2one('jewelry.shopify.store', required=True, ondelete='cascade', index=True)
    kind = fields.Selection([('metafield', 'Metafield definition'), ('collection', 'Collection'),
                             ('page', 'Page'), ('menu', 'Menu')], required=True)
    handle = fields.Char(required=True)
    state = fields.Selection([('done', 'Done'), ('error', 'Error')], required=True)
    shopify_gid = fields.Char(readonly=True)
    last_error = fields.Text(readonly=True)

    _sql_constraints = [('store_kind_handle_unique', 'unique(store_id, kind, handle)',
                         'Each storefront item is set up once per store.')]
