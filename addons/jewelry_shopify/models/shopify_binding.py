import base64
import hashlib
import json
import mimetypes
import re

from odoo import api, fields, models
from odoo.tools.mimetypes import guess_mimetype

JEWELRY_FIELDS = ('jewelry_category', 'metal_type', 'purity', 'gemstone_type')


class ShopifyBinding(models.Model):
    _name = 'jewelry.shopify.binding'
    _description = 'Shopify product binding'
    _rec_name = 'product_id'

    store_id = fields.Many2one('jewelry.shopify.store', required=True, ondelete='cascade', index=True)
    product_id = fields.Many2one('product.product', required=True, ondelete='cascade', index=True)
    state = fields.Selection([('pending', 'Pending'), ('synced', 'Synced'), ('error', 'Error')],
                             default='pending', required=True, index=True)
    product_gid = fields.Char(readonly=True)
    variant_gid = fields.Char(readonly=True, index=True)
    inventory_item_gid = fields.Char(readonly=True)
    last_payload_hash = fields.Char(readonly=True)
    last_image_hash = fields.Char(readonly=True)
    last_sync = fields.Datetime(readonly=True)
    last_error = fields.Text(readonly=True)

    _sql_constraints = [('store_product_unique', 'unique(store_id, product_id)',
                         'A product can be bound to a Shopify store only once.')]

    @staticmethod
    def _label(record, field):
        return dict(record._fields[field]._description_selection(record.env)).get(record[field], '')

    def _shopify_payload(self):
        self.ensure_one()
        product = self.product_id.with_company(self.store_id.company_id)
        template = product.product_tmpl_id
        published = template.shopify_published and product.active and template.active
        labels = {f: self._label(template, f) for f in JEWELRY_FIELDS}
        identifier = product.barcode or product.default_code or str(product.id)
        specs = [(label, value) for label, value in (
            ('Category', labels['jewelry_category']), ('Metal', labels['metal_type']),
            ('Purity', labels['purity']), ('Gross weight', f'{template.gross_weight:.3f} g'),
            ('Net metal weight', f'{template.net_metal_weight:.3f} g'),
            ('Gemstone', labels['gemstone_type'] if template.gemstone_type != 'none' else ''),
            ('Gemstone weight', f'{template.gemstone_carat:.3f} ct' if template.gemstone_carat else ''),
            ('Certificate', ' · '.join(filter(None, [template.certificate_number, template.certificate_authority])))
        ) if value]
        description = ''.join(f'<li><strong>{label}:</strong> {value}</li>' for label, value in specs)
        metafields = [{'namespace': 'jewelry', 'key': key, 'type': kind, 'value': value} for key, kind, value in (
            ('category', 'single_line_text_field', labels['jewelry_category']),
            ('metal', 'single_line_text_field', labels['metal_type']),
            ('purity', 'single_line_text_field', labels['purity']),
            ('gross_weight_g', 'number_decimal', f'{template.gross_weight:.3f}'),
            ('net_metal_weight_g', 'number_decimal', f'{template.net_metal_weight:.3f}'),
            ('gemstone', 'single_line_text_field', labels['gemstone_type']),
            ('gemstone_weight_ct', 'number_decimal', f'{template.gemstone_carat:.3f}'),
            ('certificate_number', 'single_line_text_field', template.certificate_number or ''),
            ('certificate_authority', 'single_line_text_field', template.certificate_authority or ''),
        ) if value]
        handle = 'jewelos-' + re.sub(r'[^a-z0-9]+', '-', identifier.lower()).strip('-')
        sources = [template.image_1920] + ([image.image_1920 for image in template.product_template_image_ids]
                                           if 'product_template_image_ids' in template._fields else [])
        images = []
        for index, data in enumerate(filter(None, sources), 1):
            raw = base64.b64decode(data)
            mime = guess_mimetype(raw)
            images.append({'filename': f'{handle}-{index}{mimetypes.guess_extension(mime) or ""}', 'mime_type': mime,
                           'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw),
                           'data': data.decode() if isinstance(data, bytes) else data,
                           'alt': product.name})
        return {
            'images': images,
            'handle': 'jewelos-' + re.sub(r'[^a-z0-9]+', '-', identifier.lower()).strip('-'),
            'title': product.name,
            'description_html': (f'<p>{template.description_sale}</p>' if template.description_sale else '')
                                + (f'<ul>{description}</ul>' if description else ''),
            'vendor': self.store_id.company_id.name,
            'product_type': labels['jewelry_category'] or 'Jewelry',
            'tags': sorted({v for v in labels.values() if v and v != 'None'}),
            'status': 'ACTIVE' if published else 'ARCHIVED',
            'metafields': metafields,
            'sku': product.default_code or '', 'barcode': product.barcode or '',
            'price': f'{template.list_price:.2f}',
            # Free (unreserved) stock: a piece reserved in the showroom is not sellable online.
            'quantity': max(int(product.free_qty), 0) if published else 0,
        }

    def _shopify_push(self, adapter):
        """Push one binding; failures are stored (without secrets) and retried later."""
        self.ensure_one()
        try:
            payload = self._shopify_payload()
            image_digest = hashlib.sha256(''.join(i['sha256'] for i in payload['images']).encode()).hexdigest()
            # Hash image checksums, not image bytes; send images only when they changed.
            digest = hashlib.sha256(json.dumps(dict(payload, images=image_digest), sort_keys=True).encode()).hexdigest()
            if image_digest == self.last_image_hash:
                payload = dict(payload, images=None)
            if digest == self.last_payload_hash and self.state != 'error':
                self.write({'state': 'synced'})
                return
            if payload['status'] == 'ARCHIVED':
                if self.product_gid:
                    adapter.set_status(self.product_gid, 'ARCHIVED')
            else:
                refs = adapter.upsert_product(payload, {
                    'product_gid': self.product_gid, 'variant_gid': self.variant_gid,
                    'inventory_item_gid': self.inventory_item_gid})
                self.write(refs)
                adapter.set_inventory(refs['inventory_item_gid'], self.store_id.location_gid, payload['quantity'])
            self.write({'state': 'synced', 'last_payload_hash': digest, 'last_image_hash': image_digest,
                        'last_sync': fields.Datetime.now(), 'last_error': False})
        except Exception as error:  # noqa: BLE001 - recorded on the binding for the operator
            self.write({'state': 'error', 'last_error': str(error)[:1000]})

    @api.model
    def _mark_products(self, products):
        """Queue a sync for products that are, or were, published to the default store."""
        products = products.filtered(lambda p: p.type == 'consu')
        if not products:
            return
        store = self.env['jewelry.shopify.store']._default_store()
        if not store:
            return
        Binding = self.sudo()
        bindings = Binding.search([('store_id', '=', store.id), ('product_id', 'in', products.ids)])
        bound = bindings.product_id
        new = products.sudo().filtered(lambda p: p not in bound and p.product_tmpl_id.shopify_published)
        if new:
            Binding.create([{'store_id': store.id, 'product_id': p.id} for p in new])
        to_mark = bindings.filtered(lambda b: b.state != 'pending')
        if to_mark:
            to_mark.write({'state': 'pending'})
        if new or to_mark:
            self.env['jewelry.shopify.store']._trigger_sync()
