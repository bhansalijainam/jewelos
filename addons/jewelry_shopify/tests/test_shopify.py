"""Shopify sync behaviour with a fake adapter: no network, no real store."""
import base64
import hashlib
import hmac
import json
import secrets

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import HttpCase, TransactionCase, tagged
from odoo.tests.common import new_test_user

SECRET = 'test-only-webhook-secret'


class FakeAdapter:
    """Records calls; stands in for services/shopify_adapter.ShopifyAdapter."""

    def __init__(self):
        self.upserts, self.inventory, self.statuses, self.fulfilments = [], [], [], []
        self.orders = []
        self.fail = None
        self.counter = 0

    def upsert_product(self, payload, refs):
        if self.fail:
            raise RuntimeError(self.fail)
        self.upserts.append(payload)
        self.counter += 1
        return refs.get('product_gid') and refs or {
            'product_gid': f'gid://shopify/Product/{self.counter}',
            'variant_gid': f'gid://shopify/ProductVariant/{self.counter}',
            'inventory_item_gid': f'gid://shopify/InventoryItem/{self.counter}'}

    def set_inventory(self, inventory_item_gid, location_gid, quantity):
        self.inventory.append((inventory_item_gid, location_gid, quantity))

    def set_status(self, product_gid, status):
        self.statuses.append((product_gid, status))

    def fetch_orders(self, updated_since):
        return list(self.orders)

    def create_fulfillment(self, order_gid):
        self.fulfilments.append(order_gid)


class ShopifyCase(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = new_test_user(cls.env, login='jewelos_shopify_manager',
            password=secrets.token_urlsafe(24),
            groups='sales_team.group_sale_manager,stock.group_stock_manager')
        cls.sales = new_test_user(cls.env, login='jewelos_shopify_sales',
            password=secrets.token_urlsafe(24), groups='sales_team.group_sale_salesman')
        cls.store = cls.env['jewelry.shopify.store'].create({
            'name': 'Fictional dev store', 'shop_domain': 'jewelos-fictional.myshopify.com',
            'access_token': 'test-only-token', 'api_secret': SECRET,
            'location_gid': 'gid://shopify/Location/1', 'responsible_id': cls.manager.id})
        cls.warehouse = cls.env['stock.warehouse'].search(
            [('company_id', '=', cls.env.company.id)], limit=1)
        cls.ring = cls.env['product.product'].create({
            'name': 'Fictional Shopify Ring', 'type': 'consu', 'is_storable': True,
            'list_price': 45000, 'default_code': 'SHOP-R001', 'barcode': 'SHOP-ITEM-0001',
            'jewelry_category': 'ring', 'metal_type': 'gold', 'purity': '18k',
            'gross_weight': 5.2, 'net_metal_weight': 4.8, 'gemstone_type': 'diamond',
            'gemstone_carat': 0.5, 'certificate_number': 'FICTIONAL-CERT-T1',
            'certificate_authority': 'Fictional Lab'})
        cls.env['stock.quant'].with_context(inventory_mode=True).create({
            'product_id': cls.ring.id, 'location_id': cls.warehouse.lot_stock_id.id,
            'inventory_quantity': 1}).action_apply_inventory()

    def setUp(self):
        super().setUp()
        self.fake = FakeAdapter()
        self.patch(type(self.env['jewelry.shopify.store']), '_get_adapter', lambda store: self.fake)

    def publish(self, product=None):
        product = product or self.ring
        product.product_tmpl_id.shopify_published = True
        return self.env['jewelry.shopify.binding'].search([('product_id', '=', product.id)])

    def order(self, **changes):
        data = {'gid': 'gid://shopify/Order/9001', 'name': '#1001',
                'email': 'fictional.online@example.com', 'customer_name': 'Fictional Online Buyer',
                'cancelled': False, 'currency': 'INR',
                'lines': [{'variant_gid': 'gid://shopify/ProductVariant/1', 'sku': 'SHOP-R001',
                           'title': 'Fictional Shopify Ring', 'quantity': 1, 'price': 45000.0}]}
        data.update(changes)
        return data


@tagged('post_install', '-at_install')
class TestShopifyListing(ShopifyCase):
    def test_publish_creates_pending_binding_and_payload(self):
        binding = self.publish()
        self.assertEqual(binding.state, 'pending')
        payload = binding._shopify_payload()
        self.assertEqual(payload['handle'], 'jewelos-shop-item-0001')
        self.assertEqual(payload['status'], 'ACTIVE')
        self.assertEqual((payload['sku'], payload['barcode'], payload['price']),
                         ('SHOP-R001', 'SHOP-ITEM-0001', '45000.00'))
        self.assertEqual(payload['quantity'], 1)
        self.assertIn('18K', payload['tags'])
        metafields = {m['key']: m['value'] for m in payload['metafields']}
        self.assertEqual(metafields['purity'], '18K')
        self.assertEqual(metafields['gross_weight_g'], '5.200')
        self.assertEqual(metafields['certificate_number'], 'FICTIONAL-CERT-T1')

    def test_push_stores_refs_and_skips_unchanged(self):
        binding = self.publish()
        self.store._push_pending_bindings()
        self.assertEqual(binding.state, 'synced')
        self.assertEqual(binding.variant_gid, 'gid://shopify/ProductVariant/1')
        self.assertEqual(self.fake.inventory[-1], ('gid://shopify/InventoryItem/1', 'gid://shopify/Location/1', 1))
        binding.state = 'pending'
        self.store._push_pending_bindings()
        self.assertEqual(len(self.fake.upserts), 1, 'unchanged payload must not be pushed again')

    def test_reservation_pushes_free_quantity_zero(self):
        binding = self.publish()
        self.store._push_pending_bindings()
        order = self.env['sale.order'].create({'partner_id': self.manager.partner_id.id,
            'order_line': [(0, 0, {'product_id': self.ring.id, 'product_uom_qty': 1})]})
        order.action_confirm()
        self.assertEqual(binding.state, 'pending', 'reservation must mark the listing for re-sync')
        self.store._push_pending_bindings()
        self.assertEqual(self.fake.inventory[-1][2], 0)

    def test_unpublish_archives_on_shopify(self):
        binding = self.publish()
        self.store._push_pending_bindings()
        self.ring.product_tmpl_id.shopify_published = False
        self.store._push_pending_bindings()
        self.assertEqual(self.fake.statuses[-1], ('gid://shopify/Product/1', 'ARCHIVED'))
        self.assertEqual(binding.state, 'synced')

    def test_push_error_is_recorded_and_retried(self):
        binding = self.publish()
        self.fake.fail = 'Simulated Shopify outage'
        self.store._push_pending_bindings()
        self.assertEqual(binding.state, 'error')
        self.assertIn('Simulated Shopify outage', binding.last_error)
        self.assertNotIn('test-only-token', binding.last_error)
        self.fake.fail = None
        self.store._push_pending_bindings()
        self.assertEqual(binding.state, 'synced')

    def test_unconfigured_store_makes_no_calls(self):
        self.publish()
        self.store.access_token = False
        self.env['jewelry.shopify.store']._cron_sync()
        self.assertFalse(self.fake.upserts)

    def test_shop_domain_validated(self):
        with self.assertRaises(ValidationError):
            self.store.shop_domain = 'https://evil.example.com'


@tagged('post_install', '-at_install')
class TestShopifyOrders(ShopifyCase):
    def setUp(self):
        super().setUp()
        self.publish()
        self.store._push_pending_bindings()

    def test_import_confirms_and_reserves_once(self):
        order = self.store._shopify_import_order(self.order())
        self.assertEqual(order.state, 'sale')
        self.assertEqual(order.client_order_ref, '#1001')
        self.assertEqual(order.partner_id.email, 'fictional.online@example.com')
        self.assertEqual(order.order_line.product_id, self.ring)
        self.assertEqual(order.picking_ids.state, 'assigned')
        self.assertEqual(self.ring.free_qty, 0)
        again = self.store._shopify_import_order(self.order())
        self.assertEqual(again, order)
        self.assertEqual(self.env['sale.order'].search_count(
            [('shopify_order_gid', '=', 'gid://shopify/Order/9001')]), 1)

    def test_unknown_item_flagged_not_dropped(self):
        order = self.store._shopify_import_order(self.order(lines=[{
            'variant_gid': 'gid://shopify/ProductVariant/999', 'sku': 'NOPE',
            'title': 'Mystery piece', 'quantity': 1, 'price': 1000.0}]))
        self.assertTrue(order.shopify_needs_attention)
        self.assertIn('Mystery piece', order.order_line.filtered('display_type').name)
        self.assertTrue(order.activity_ids.filtered(lambda a: a.user_id == self.manager))

    def test_stock_conflict_flagged(self):
        showroom = self.env['sale.order'].create({'partner_id': self.manager.partner_id.id,
            'order_line': [(0, 0, {'product_id': self.ring.id, 'product_uom_qty': 1})]})
        showroom.action_confirm()
        order = self.store._shopify_import_order(self.order())
        self.assertTrue(order.shopify_needs_attention)
        self.assertNotEqual(order.picking_ids.state, 'assigned')

    def test_cancelled_order_cancels_odoo_order(self):
        order = self.store._shopify_import_order(self.order())
        self.store._shopify_import_order(self.order(cancelled=True))
        self.assertEqual(order.state, 'cancel')
        self.assertEqual(self.ring.free_qty, 1)

    def test_delivery_queues_and_pushes_fulfilment(self):
        order = self.store._shopify_import_order(self.order())
        picking = order.picking_ids
        picking.move_ids.quantity = 1
        picking.button_validate()
        self.assertEqual(picking.shopify_fulfillment_state, 'pending')
        self.store._push_pending_fulfillments()
        self.assertEqual(self.fake.fulfilments, ['gid://shopify/Order/9001'])
        self.assertEqual(picking.shopify_fulfillment_state, 'done')

    def test_poll_imports_orders(self):
        self.fake.orders = [self.order()]
        self.env['jewelry.shopify.store']._cron_sync()
        self.assertEqual(self.env['sale.order'].search_count(
            [('shopify_order_gid', '=', 'gid://shopify/Order/9001')]), 1)


@tagged('post_install', '-at_install')
class TestShopifyAccess(ShopifyCase):
    def test_salesperson_cannot_read_store_or_token(self):
        with self.assertRaises(AccessError):
            self.store.with_user(self.sales).read(['access_token'])
        with self.assertRaises(AccessError):
            self.store.with_user(self.sales).write({'shop_domain': 'x.myshopify.com'})

    def test_salesperson_can_confirm_and_trigger_sync(self):
        binding = self.publish()
        self.store._push_pending_bindings()
        order = self.env['sale.order'].with_user(self.sales).create({
            'partner_id': self.sales.partner_id.id,
            'order_line': [(0, 0, {'product_id': self.ring.id, 'product_uom_qty': 1})]})
        order.action_confirm()
        self.assertEqual(binding.state, 'pending')


@tagged('post_install', '-at_install')
class TestShopifyWebhook(HttpCase):
    def setUp(self):
        super().setUp()
        self.store = self.env['jewelry.shopify.store'].create({
            'name': 'Fictional webhook store', 'shop_domain': 'jewelos-hook.myshopify.com',
            'access_token': 'test-only-token', 'api_secret': SECRET})
        self.calls = []
        self.patch(type(self.env['jewelry.shopify.store']), '_shopify_import_order',
                   lambda store, data: self.calls.append(data))

    def post(self, body, signature=None, topic='orders/create'):
        digest = base64.b64encode(hmac.new(SECRET.encode(), body, hashlib.sha256).digest()).decode()
        return self.url_open('/jewelos/shopify/webhook', data=body, headers={
            'Content-Type': 'application/json', 'X-Shopify-Topic': topic,
            'X-Shopify-Shop-Domain': 'jewelos-hook.myshopify.com',
            'X-Shopify-Hmac-Sha256': signature if signature is not None else digest})

    def payload(self):
        return json.dumps({'admin_graphql_api_id': 'gid://shopify/Order/77', 'name': '#1077',
            'email': 'fictional.hook@example.com', 'cancelled_at': None,
            'customer': {'first_name': 'Fictional', 'last_name': 'Hook'}, 'currency': 'INR',
            'line_items': [{'variant_id': 5, 'sku': 'SHOP-R001', 'title': 'Ring',
                            'quantity': 1, 'price': '45000.00'}]}).encode()

    def test_valid_signature_imports_normalized_order(self):
        response = self.post(self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.calls[0]['gid'], 'gid://shopify/Order/77')
        self.assertEqual(self.calls[0]['lines'][0]['variant_gid'], 'gid://shopify/ProductVariant/5')

    def test_tampered_body_rejected(self):
        body = self.payload()
        digest = base64.b64encode(hmac.new(SECRET.encode(), body, hashlib.sha256).digest()).decode()
        response = self.post(body.replace(b'45000', b'1'), signature=digest)
        self.assertEqual(response.status_code, 401)
        self.assertFalse(self.calls)

    def test_missing_signature_rejected(self):
        response = self.post(self.payload(), signature='')
        self.assertEqual(response.status_code, 401)
        self.assertFalse(self.calls)
