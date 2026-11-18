"""Storefront setup, product images and bulk publish, against a fake adapter."""
import base64
import io

from PIL import Image

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .test_shopify import FakeAdapter, ShopifyCase


class StorefrontFake(FakeAdapter):
    def __init__(self):
        super().__init__()
        self.created = []           # (kind, handle)
        self.menu_links = None
        self.fail_handles = set()

    def _ensure(self, kind, handle):
        if handle in self.fail_handles:
            raise RuntimeError(f'Simulated failure for {handle}')
        self.created.append((kind, handle))
        return f'gid://shopify/{kind}/{handle}'

    def ensure_metafield_definition(self, definition):
        return self._ensure('MetafieldDefinition', definition['key'])

    def ensure_collection(self, collection):
        return self._ensure('Collection', collection['handle'])

    def ensure_page(self, page):
        assert page['body_html'], 'page body must be sent'
        return self._ensure('Page', page['handle'])

    def ensure_menu(self, menu, links):
        self.menu_links = links
        return self._ensure('Menu', menu['handle'])


def png(color):
    buffer = io.BytesIO()
    Image.new('RGB', (8, 8), color).save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue())


@tagged('post_install', '-at_install')
class TestShopifyStorefront(ShopifyCase):
    def setUp(self):
        super().setUp()
        self.fake = StorefrontFake()
        self.storefront = self.env['jewelry.shopify.storefront']

    def test_setup_creates_everything_once(self):
        self.store._shopify_setup_storefront()
        kinds = [kind for kind, _handle in self.fake.created]
        definitions = self.storefront._definitions()
        self.assertEqual(kinds.count('MetafieldDefinition'), len(definitions['metafields']))
        self.assertEqual(kinds.count('Collection'), len(definitions['collections']))
        self.assertEqual(kinds.count('Page'), len(definitions['pages']))
        self.assertEqual(kinds.count('Menu'), 1)
        self.assertTrue(all(i.state == 'done' for i in self.store.setup_item_ids))
        calls = len(self.fake.created)
        self.store._shopify_setup_storefront()
        self.assertEqual(len(self.fake.created), calls, 're-running setup must not recreate anything')

    def test_one_failure_does_not_stop_the_rest_and_is_retried(self):
        self.fake.fail_handles = {'rings'}
        self.store._shopify_setup_storefront()
        failed = self.store.setup_item_ids.filtered(lambda i: i.state == 'error')
        self.assertEqual(failed.mapped('handle'), ['rings'])
        self.assertIn('Simulated failure', failed.last_error)
        self.assertIn(('Collection', 'necklaces'), self.fake.created)
        self.fake.fail_handles = set()
        self.fake.created = []
        self.store._shopify_setup_storefront()
        self.assertIn(('Collection', 'rings'), self.fake.created)
        self.assertNotIn(('Collection', 'necklaces'), self.fake.created)

    def test_menu_receives_created_ids(self):
        self.store._shopify_setup_storefront()
        self.assertEqual(self.fake.menu_links[('collection', 'rings')], 'gid://shopify/Collection/rings')
        self.assertEqual(self.fake.menu_links[('page', 'shipping')], 'gid://shopify/Page/shipping')

    def test_pages_are_fictional_and_complete(self):
        for page in self.storefront._definitions()['pages']:
            self.assertIn('fictional', page['body_html'].lower(), page['handle'])
            self.assertNotIn('@', page['body_html'].replace('@example.com', ''), page['handle'])

    def test_definitions_cover_every_published_metafield(self):
        binding = self.publish()
        keys = {m['key'] for m in binding._shopify_payload()['metafields']}
        defined = {d['key'] for d in self.storefront._definitions()['metafields']}
        self.assertLessEqual(keys, defined)

    def test_images_sent_once_until_changed(self):
        self.ring.product_tmpl_id.image_1920 = png('gold')
        binding = self.publish()
        images = binding._shopify_payload()['images']
        self.assertEqual(len(images), 1)
        self.assertEqual(images[0]['mime_type'], 'image/png')
        self.assertEqual(len(images[0]['sha256']), 64)
        self.store._push_pending_bindings()
        self.assertEqual(len(self.fake.upserts[-1]['images']), 1)
        self.ring.product_tmpl_id.list_price = 46000
        self.store._push_pending_bindings()
        self.assertIsNone(self.fake.upserts[-1]['images'], 'unchanged image must not be uploaded again')
        self.ring.product_tmpl_id.image_1920 = png('silver')
        self.store._push_pending_bindings()
        self.assertEqual(len(self.fake.upserts[-1]['images']), 1)

    def test_bulk_publish_offered_where_jewelry_is_listed(self):
        # The Jewelry Inventory list shows variants; the action must be bound to that model
        # or it never appears in its Actions menu (found in the demo, missed by a direct call).
        listed_model = self.env.ref('jewelry_inventory.action_jewelry_inventory').res_model
        for xmlid in ('action_publish_on_shopify', 'action_unpublish_from_shopify'):
            action = self.env.ref(f'jewelry_shopify.{xmlid}')
            self.assertEqual(action.binding_model_id.model, listed_model, xmlid)

    def test_bulk_publish_only_jewelry(self):
        plain = self.env['product.product'].create({'name': 'Fictional gift box', 'type': 'consu'})
        products = self.ring | plain
        action = self.env.ref('jewelry_shopify.action_publish_on_shopify')
        action.with_user(self.manager).with_context(
            active_model='product.product', active_ids=products.ids).run()
        self.assertTrue(self.ring.product_tmpl_id.shopify_published)
        self.assertFalse(plain.product_tmpl_id.shopify_published)
        self.assertTrue(self.env['jewelry.shopify.binding'].search([('product_id', '=', self.ring.id)]))

    def test_salesperson_cannot_run_setup(self):
        with self.assertRaises(AccessError):
            self.store.with_user(self.sales).action_setup_storefront()
