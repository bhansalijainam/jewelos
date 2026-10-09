import secrets

from odoo import Command, fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged('post_install', '-at_install')
class TestJewelryEnquiry(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sales = new_test_user(cls.env, login='jewelos_test_sales_one',
            password=secrets.token_urlsafe(24), groups='sales_team.group_sale_salesman')
        cls.other = new_test_user(cls.env, login='jewelos_test_sales_two',
            password=secrets.token_urlsafe(24), groups='sales_team.group_sale_salesman')
        cls.employee = new_test_user(cls.env, login='jewelos_test_employee',
            password=secrets.token_urlsafe(24), groups='base.group_user')
        cls.manager = new_test_user(cls.env, login='jewelos_test_manager',
            password=secrets.token_urlsafe(24),
            groups='sales_team.group_sale_manager,stock.group_stock_manager')
        cls.partner = cls.env['res.partner'].create({'name': 'Fictional Test Customer',
            'email': 'fictional.test@example.com'})
        cls.products = cls.env['product.product'].create([
            {'name': 'Fictional Test Ring', 'type': 'consu', 'is_storable': True, 'list_price': 45000,
             'jewelry_category': 'ring', 'metal_type': 'gold', 'purity': '18k',
             'gross_weight': 5.2, 'net_metal_weight': 4.8, 'barcode': 'TEST-FLOW-R001'},
            {'name': 'Fictional Test Necklace', 'type': 'consu', 'is_storable': True, 'list_price': 90000,
             'jewelry_category': 'necklace', 'metal_type': 'gold', 'purity': '22k',
             'gross_weight': 12, 'net_metal_weight': 12, 'barcode': 'TEST-FLOW-N001'}])
        cls.source = cls.env['utm.source'].create({'name': 'Fictional walk-in'})
        cls.new = cls.env['crm.stage'].create({'name': 'Test New', 'sequence': 1})
        cls.qualified = cls.env['crm.stage'].create({'name': 'Test Qualified', 'sequence': 2})
        cls.won = cls.env['crm.stage'].create({'name': 'Test Won', 'sequence': 3, 'is_won': True})

    def enquiry(self, **changes):
        values = {'name': 'Fictional ring enquiry', 'type': 'opportunity',
            'partner_id': self.partner.id, 'user_id': self.sales.id,
            'stage_id': self.new.id, 'source_id': self.source.id,
            'customer_budget': 50000,
            'interested_product_ids': [Command.set(self.products.ids)],
            'next_followup_date': fields.Date.today(),
            'customer_preferences': 'Fictional preference: 18K gold ring'}
        values.update(changes)
        return self.env['crm.lead'].with_user(self.sales).create(values)

    def test_create_enquiry_multiple_links(self):
        lead = self.enquiry()
        self.assertEqual(lead.interested_product_ids, self.products)
        self.assertEqual(lead.user_id, self.sales)
        self.assertEqual(lead.source_id, self.source)
        self.assertEqual(lead.customer_budget, 50000)
        self.assertEqual(lead.next_followup_date, fields.Date.today())
        self.assertTrue(lead.customer_preferences)

    def test_native_assignment_and_stages(self):
        lead = self.enquiry()
        lead.with_user(self.manager).write({'user_id': self.other.id, 'stage_id': self.qualified.id})
        self.assertEqual(lead.with_user(self.other).stage_id, self.qualified)
        with self.assertRaises(AccessError):
            lead.with_user(self.sales).read(['customer_budget'])

    def test_own_documents_access(self):
        lead = self.enquiry()
        self.assertTrue(lead.with_user(self.sales).read(['interested_product_ids']))
        with self.assertRaises(AccessError):
            lead.with_user(self.other).read(['interested_product_ids'])
        with self.assertRaises(AccessError):
            lead.with_user(self.other).write({'customer_budget': 1})
        with self.assertRaises(AccessError):
            lead.with_user(self.employee).read(['name'])

    def test_unassigned_enquiry_is_native_shared(self):
        lead = self.enquiry(user_id=False)
        self.assertTrue(lead.with_user(self.other).read(['name']))

    def test_negative_budget(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.enquiry(customer_budget=-1)

    def test_quote_from_opportunity_and_native_stock_flow(self):
        lead = self.enquiry()
        action = lead.action_new_quotation()
        with Form(self.env['sale.order'].with_user(self.sales).with_context(action['context'])) as form:
            with form.order_line.new() as line:
                line.product_id = self.products[0]
                line.product_uom_qty = 1
        order = form.save()
        self.assertEqual(order.opportunity_id, lead)
        self.assertEqual(order.partner_id, self.partner)
        self.assertEqual(order.user_id, self.sales)
        self.assertEqual(order.order_line.price_unit, 45000)
        with self.assertRaises(AccessError):
            order.with_user(self.other).read(['name'])
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        product = self.products[0].with_context(warehouse_id=warehouse.id)
        self.env['stock.quant']._update_available_quantity(product, warehouse.lot_stock_id, 1)
        self.assertEqual(product.qty_available, 1)
        order.action_confirm()
        self.assertEqual(order.state, 'sale')
        self.assertEqual(product.qty_available, 1)
        self.assertEqual(product.free_qty, 0)
        picking = order.picking_ids.with_user(self.manager)
        self.assertEqual(len(picking), 1)
        self.assertEqual(picking.state, 'assigned')
        picking.move_ids.write({'quantity': 1, 'picked': True})
        picking.button_validate()
        self.assertEqual(picking.state, 'done')
        self.assertEqual(product.qty_available, 0)
        lead.action_set_won()
        self.assertEqual(lead.probability, 100)

    def test_cancellation_releases_native_reservation(self):
        lead = self.enquiry()
        order = self.env['sale.order'].with_user(self.sales).with_context(
            lead.action_new_quotation()['context']).create({'order_line': [Command.create({
                'product_id': self.products[0].id, 'product_uom_qty': 1})]})
        warehouse = order.warehouse_id
        product = self.products[0].with_context(warehouse_id=warehouse.id)
        self.env['stock.quant']._update_available_quantity(product, warehouse.lot_stock_id, 1)
        order.action_confirm()
        self.assertEqual(product.free_qty, 0)
        order.with_context(disable_cancel_warning=True).action_cancel()
        self.assertEqual(product.free_qty, 1)
        self.assertEqual(product.qty_available, 1)
