"""Counter billing: a piece sold at the POS leaves free stock and Shopify at once."""
import secrets

from odoo.addons.point_of_sale.tests.common import TestPoSCommon
from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import new_test_user


@tagged('post_install', '-at_install')
class TestJewelryCounter(TestPoSCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ring = cls.create_product('Fictional Counter Ring', cls.categ_basic, 45000)
        # One write on the template: delegated variant writes go field by field and would
        # trip the metal/purity constraint midway.
        cls.ring.barcode = 'COUNTER-ITEM-0001'
        cls.ring.product_tmpl_id.write({'jewelry_category': 'ring', 'metal_type': 'gold', 'purity': '18k',
                                        'gross_weight': 5.2, 'net_metal_weight': 4.8,
                                        'default_code': 'COUNTER-R001'})
        cls.box = cls.create_product('Fictional Gift Box', cls.categ_basic, 500)
        cls.adjust_inventory([cls.ring], [1])
        cls.store = cls.env['jewelry.shopify.store'].create({
            'name': 'Fictional counter store', 'shop_domain': 'jewelos-counter.myshopify.com',
            'access_token': 'test-only-token', 'location_gid': 'gid://shopify/Location/1'})
        cls.ring.product_tmpl_id.shopify_published = True
        cls.binding = cls.env['jewelry.shopify.binding'].search([('product_id', '=', cls.ring.id)])
        cls.cashier = new_test_user(cls.env, login='jewelos_counter_cashier',
            password=secrets.token_urlsafe(24), groups='base.group_user,point_of_sale.group_pos_user',
            company_id=cls.env.company.id)

    def setUp(self):
        super().setUp()
        self.config = self.basic_config
        self.open_new_session()

    def test_counter_sale_frees_stock_and_queues_shopify(self):
        self.binding.state = 'synced'
        self.assertEqual(self.ring.free_qty, 1)
        order = self.create_ui_order_data([(self.ring, 1)])
        self.env['pos.order'].with_user(self.cashier).sync_from_ui([order])
        self.assertEqual(self.ring.free_qty, 0, 'a counter sale must take the piece out of free stock at once')
        self.assertEqual(self.binding.state, 'pending', 'Shopify must be told the piece is gone')

    def test_tag_scan_finds_exactly_the_piece(self):
        found = self.env['product.product'].search([('barcode', '=', 'COUNTER-ITEM-0001')])
        self.assertEqual(found, self.ring)
        self.assertIn('barcode', self.env['product.product']._load_pos_data_fields(self.config.id))

    def test_pos_loads_jewellery_details(self):
        fields = self.env['product.product']._load_pos_data_fields(self.config.id)
        for name in ('jewelry_category', 'metal_type', 'purity', 'net_metal_weight'):
            self.assertIn(name, fields)
        ring, box = (self.ring | self.box).read(['metal_type', 'purity', 'net_metal_weight'])
        self.assertEqual((ring['purity'], ring['net_metal_weight']), ('18k', 4.8))
        self.assertEqual((box['purity'], box['net_metal_weight']), (False, 0.0))

    def test_cashier_sells_but_cannot_edit_pieces(self):
        order = self.create_ui_order_data([(self.ring, 1)])
        self.env['pos.order'].with_user(self.cashier).sync_from_ui([order])
        self.assertEqual(self.env['pos.order'].search_count([('session_id', '=', self.pos_session.id)]), 1)
        with self.assertRaises(AccessError):
            self.ring.product_tmpl_id.with_user(self.cashier).write({'purity': '22k'})

    def test_daily_sales_report_matches_paid_orders(self):
        orders = [self.create_ui_order_data([(self.ring, 1)]), self.create_ui_order_data([(self.box, 2)])]
        self.env['pos.order'].sync_from_ui(orders)
        paid = self.env['pos.order'].search([('session_id', '=', self.pos_session.id)])
        action = self.env.ref('jewelry_pos.action_daily_sales')
        self.assertEqual(action.res_model, 'report.pos.order')
        rows = self.env['report.pos.order'].read_group(
            [('session_id', '=', self.pos_session.id)], ['price_total:sum'], [])
        self.assertAlmostEqual(rows[0]['price_total'], sum(paid.mapped('amount_total')), places=2)

    def test_daily_sales_menu_for_managers_only(self):
        menu = self.env.ref('jewelry_pos.menu_daily_sales')
        manager = new_test_user(self.env, login='jewelos_counter_manager', password=secrets.token_urlsafe(24),
                                groups='base.group_user,point_of_sale.group_pos_manager',
                                company_id=self.env.company.id)
        employee = new_test_user(self.env, login='jewelos_counter_employee', password=secrets.token_urlsafe(24),
                                 groups='base.group_user', company_id=self.env.company.id)
        self.assertIn(menu.id, self.env['ir.ui.menu'].with_user(manager)._visible_menu_ids())
        self.assertNotIn(menu.id, self.env['ir.ui.menu'].with_user(employee)._visible_menu_ids())
