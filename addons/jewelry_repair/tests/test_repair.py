"""Repairs intake: ticket, karigar round trip, weight check, invoice, delivery."""
import secrets

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged('post_install', '-at_install')
class TestJewelryRepair(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sales = new_test_user(cls.env, login='jewelos_repair_sales', password=secrets.token_urlsafe(24),
                                  groups='base.group_user,sales_team.group_sale_salesman')
        cls.manager = new_test_user(cls.env, login='jewelos_repair_manager', password=secrets.token_urlsafe(24),
                                    groups='base.group_user,sales_team.group_sale_manager,'
                                           'stock.group_stock_manager,account.group_account_invoice')
        cls.customer = cls.env['res.partner'].create({'name': 'Fictional Repair Customer',
                                                      'email': 'fictional.repair@example.com'})
        cls.karigar = cls.env['res.partner'].create({'name': 'Fictional Karigar Workshop', 'is_karigar': True})
        cls.ring = cls.env['product.product'].create({
            'name': 'Fictional Showroom Ring', 'type': 'consu', 'is_storable': True, 'list_price': 45000,
            'barcode': 'REPAIR-TEST-0001', 'jewelry_category': 'ring', 'metal_type': 'gold', 'purity': '18k',
            'gross_weight': 5.2, 'net_metal_weight': 4.8})
        stock = cls.env['stock.warehouse'].search([('company_id', '=', cls.env.company.id)], limit=1).lot_stock_id
        cls.env['stock.quant'].with_context(inventory_mode=True).create({
            'product_id': cls.ring.id, 'location_id': stock.id, 'inventory_quantity': 1}).action_apply_inventory()

    def ticket(self, **values):
        vals = {'partner_id': self.customer.id, 'issue_description': 'Fictional: loose stone, resize to 14',
                'weight_in_g': 5.200, 'estimate_amount': 1500, 'karigar_id': self.karigar.id,
                'schedule_date': fields.Datetime.now()}
        vals.update(values)
        return self.env['repair.order'].with_user(self.sales).create(vals)

    def test_full_lifecycle_with_audit_trail(self):
        repair = self.ticket()
        self.assertEqual(repair.jewelry_status, 'received')
        repair.action_send_to_karigar()
        self.assertEqual((repair.jewelry_status, repair.state), ('at_karigar', 'under_repair'))
        repair.weight_out_g = 5.200
        repair.action_back_from_karigar()
        self.assertEqual((repair.jewelry_status, repair.state), ('ready', 'done'))
        self.assertFalse(repair.weight_warning)
        invoice = repair.with_user(self.manager).action_create_invoice() and repair.invoice_id
        self.assertEqual(invoice.state, 'posted')
        self.assertEqual(invoice.amount_untaxed, 1500)
        self.assertEqual(invoice.partner_id, self.customer)
        repair.action_deliver()
        self.assertEqual(repair.jewelry_status, 'delivered')
        trail = ' '.join(repair.message_ids.mapped('body'))
        for step in ('karigar', 'Ready', 'Delivered'):
            self.assertIn(step, trail)

    def test_karigar_required_to_send(self):
        repair = self.ticket(karigar_id=False)
        with self.assertRaises(UserError):
            repair.action_send_to_karigar()

    def test_default_tolerance_warns_on_any_difference(self):
        self.assertEqual(self.env.company.repair_weight_tolerance_g, 0.0)
        repair = self.ticket()
        repair.action_send_to_karigar()
        repair.weight_out_g = 5.199
        with self.assertRaisesRegex(UserError, '0.001'):
            repair.action_back_from_karigar()
        repair.weight_note = 'Fictional: polishing loss'
        with self.assertRaises(UserError):
            repair.action_back_from_karigar()  # a salesperson cannot accept a weight change
        repair.with_user(self.manager).action_back_from_karigar()
        self.assertTrue(repair.weight_warning)
        self.assertEqual(repair.jewelry_status, 'ready')

    def test_difference_within_raised_tolerance_passes(self):
        self.env.company.repair_weight_tolerance_g = 0.05
        repair = self.ticket()
        repair.action_send_to_karigar()
        repair.weight_out_g = 5.170
        repair.action_back_from_karigar()
        self.assertFalse(repair.weight_warning)
        self.assertEqual(repair.jewelry_status, 'ready')

    def test_delivery_needs_invoice_or_manager_override(self):
        repair = self.ticket()
        repair.action_send_to_karigar()
        repair.weight_out_g = 5.2
        repair.action_back_from_karigar()
        with self.assertRaises(UserError):
            repair.action_deliver()
        with self.assertRaises(AccessError):
            repair.write({'delivery_override': True})
        repair.with_user(self.manager).delivery_override = True
        repair.action_deliver()
        self.assertEqual(repair.jewelry_status, 'delivered')

    def test_repair_never_touches_showroom_stock(self):
        repair = self.ticket()
        repair.action_send_to_karigar()
        repair.weight_out_g = 5.2
        repair.action_back_from_karigar()
        self.assertEqual(self.ring.free_qty, 1)
        self.assertEqual(self.ring.qty_available, 1)

    def test_salesperson_cannot_change_tolerance(self):
        with self.assertRaises(AccessError):
            self.env.company.with_user(self.sales).write({'repair_weight_tolerance_g': 1.0})

    def test_counter_staff_can_reach_repairs_from_sales(self):
        menu = self.env.ref('jewelry_repair.menu_jewelry_repairs', raise_if_not_found=False)
        self.assertTrue(menu, 'counter staff need a Repairs menu: the native one is for stock users only')
        visible = self.env['ir.ui.menu'].with_user(self.sales)._visible_menu_ids()
        self.assertIn(menu.id, visible)

    def test_native_end_repair_cannot_skip_the_weight_check(self):
        repair = self.ticket()
        repair.action_send_to_karigar()
        repair.weight_out_g = 4.000
        with self.assertRaises(UserError):
            repair.action_repair_end()
        self.assertEqual((repair.state, repair.jewelry_status), ('under_repair', 'at_karigar'))
