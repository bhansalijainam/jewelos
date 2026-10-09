import secrets

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged('post_install', '-at_install')
class TestJewelryInventory(TransactionCase):
    def values(self, **changes):
        values = {
            'name': 'Test Fictional 18K Diamond Ring', 'default_code': 'TEST-R001',
            'barcode': 'TEST-JEW-0001', 'type': 'consu', 'is_storable': True,
            'jewelry_category': 'ring', 'metal_type': 'gold', 'purity': '18k',
            'gross_weight': 5.2, 'net_metal_weight': 4.8,
            'gemstone_type': 'diamond', 'gemstone_carat': 0.5,
            'certificate_number': 'FICTIONAL-CERT-001',
            'certificate_authority': 'Fictional Demo Laboratory',
            'list_price': 45000,
        }
        values.update(changes)
        return values

    def test_field_contract(self):
        names = {'jewelry_category', 'metal_type', 'purity', 'gross_weight',
                 'net_metal_weight', 'gemstone_type', 'gemstone_carat',
                 'certificate_number', 'certificate_authority'}
        self.assertTrue(names <= self.env['product.template']._fields.keys())
        self.assertTrue(names <= self.env['product.product']._fields.keys())

    def test_create_piece_and_reuse_standard_fields(self):
        product = self.env['product.template'].create(self.values())
        self.assertEqual(product.product_variant_id.metal_type, 'gold')
        self.assertEqual(product.default_code, 'TEST-R001')
        self.assertEqual(product.barcode, 'TEST-JEW-0001')
        self.assertEqual(product.list_price, 45000)
        self.assertEqual(product.gemstone_carat, 0.5)
        self.assertEqual(product.qty_available, 0)
        self.assertTrue(product.is_storable)

    def test_invalid_weights(self):
        for changes in ({'gross_weight': 0}, {'net_metal_weight': -1},
                        {'net_metal_weight': 6}, {'gemstone_carat': -0.2}):
            with self.subTest(changes=changes), self.assertRaises(ValidationError), self.cr.savepoint():
                self.env['product.template'].create(self.values(**changes))

    def test_invalid_metal_purity(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.env['product.template'].create(self.values(metal_type='silver', purity='18k'))

    def test_missing_identifier(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.env['product.template'].create(self.values(barcode=False))

    def test_duplicate_native_identifier(self):
        self.env['product.template'].create(self.values())
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.env['product.template'].create(self.values(default_code='TEST-R002'))

    def test_negative_price(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.env['product.template'].create(self.values(list_price=-1))

    def test_non_jewelry_unaffected(self):
        product = self.env['product.template'].create({'name': 'Ordinary non-jewelry service', 'type': 'service'})
        self.assertFalse(product.jewelry_category)

    def test_salesperson_can_read_but_not_edit_jewelry(self):
        salesperson = new_test_user(self.env, login='jewelos_test_inventory_reader',
            password=secrets.token_urlsafe(24), groups='sales_team.group_sale_salesman')
        product = self.env['product.template'].create(self.values())
        self.assertEqual(product.with_user(salesperson).read(['metal_type'])[0]['metal_type'], 'gold')
        with self.assertRaises(AccessError):
            product.with_user(salesperson).write({'gross_weight': 6})

    def test_create_from_native_variant_model(self):
        product = self.env['product.product'].create(self.values())
        self.assertEqual(product.barcode, 'TEST-JEW-0001')
        self.assertEqual(product.jewelry_category, 'ring')

    def test_cannot_clear_existing_piece_identifier(self):
        product = self.env['product.template'].create(self.values()).product_variant_id
        with self.assertRaises(ValidationError), self.cr.savepoint():
            product.write({'barcode': False})
