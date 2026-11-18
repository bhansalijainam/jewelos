"""Hosted (Render/Railway/any Docker PaaS) launcher guard tests; no database is contacted."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

PASSWORDS = {
    'ODOO_ADMIN_PASSWORD': 'test-admin-not-real-0001',
    'DEMO_MANAGER_PASSWORD': 'test-manager-not-real-02',
    'DEMO_SALES1_PASSWORD': 'test-sales1-not-real-003',
    'DEMO_SALES2_PASSWORD': 'test-sales2-not-real-004',
    'DEMO_SALES3_PASSWORD': 'test-sales3-not-real-005',
}


class TestHostedConfiguration(unittest.TestCase):
    def load(self):
        spec = importlib.util.spec_from_file_location('hosted_entrypoint', ROOT / 'deploy/hosted_entrypoint.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def env(self, **extra):
        return {'DATABASE_URL': 'postgresql://jewelos_odoo:s3cret-db@dpg-example-a:5432/jewelos_demo',
                **PASSWORDS, **extra}

    def test_database_url_parsed(self):
        db = self.load().database_config(self.env())
        self.assertEqual(db, {'host': 'dpg-example-a', 'port': 5432, 'user': 'jewelos_odoo',
                              'password': 's3cret-db', 'dbname': 'jewelos_demo', 'sslmode': 'prefer'})

    def test_url_encoded_password_and_sslmode(self):
        db = self.load().database_config(self.env(
            DATABASE_URL='postgres://u:p%40ss%2Fword@h.example.com/demo', DB_SSLMODE='require'))
        self.assertEqual(db['password'], 'p@ss/word')
        self.assertEqual(db['port'], 5432)
        self.assertEqual(db['sslmode'], 'require')

    def test_missing_database_rejected(self):
        with self.assertRaises(ValueError):
            self.load().database_config(PASSWORDS)

    def test_superuser_names_rejected(self):
        with self.assertRaises(ValueError):
            self.load().database_config(self.env(DATABASE_URL='postgresql://postgres:x@h/db'))

    def test_invalid_url_error_does_not_echo_password(self):
        with self.assertRaises(ValueError) as error:
            self.load().database_config(self.env(DATABASE_URL='mysql://u:topsecret@h/db'))
        self.assertNotIn('topsecret', str(error.exception))

    def test_insecure_sslmode_rejected(self):
        with self.assertRaises(ValueError):
            self.load().database_config(self.env(DB_SSLMODE='disable'))

    def test_credentials_required_unique_and_strong(self):
        module = self.load()
        creds = module.demo_credentials(self.env())
        self.assertEqual(creds['admin'], PASSWORDS['ODOO_ADMIN_PASSWORD'])
        self.assertEqual(creds['demo.sales2@example.com'], PASSWORDS['DEMO_SALES2_PASSWORD'])
        self.assertEqual(len(creds), 5)
        with self.assertRaises(ValueError):
            module.demo_credentials({k: v for k, v in self.env().items() if k != 'DEMO_SALES3_PASSWORD'})
        with self.assertRaises(ValueError):
            module.demo_credentials(self.env(DEMO_SALES1_PASSWORD='admin'))
        with self.assertRaises(ValueError):
            module.demo_credentials(self.env(DEMO_SALES1_PASSWORD=PASSWORDS['DEMO_SALES2_PASSWORD']))

    def test_public_url_must_be_https(self):
        module = self.load()
        self.assertEqual(module.public_url({'RENDER_EXTERNAL_URL': 'https://jewelos-demo.onrender.com/'}),
                         'https://jewelos-demo.onrender.com')
        self.assertEqual(module.public_url({'PUBLIC_URL': 'https://demo.example.com',
                                            'RENDER_EXTERNAL_URL': 'https://x.onrender.com'}),
                         'https://demo.example.com')
        self.assertIsNone(module.public_url({}))
        with self.assertRaises(ValueError):
            module.public_url({'PUBLIC_URL': 'http://demo.example.com'})

    def test_server_command_is_proxy_mode_without_db_manager(self):
        command = self.load().server_command('/tmp/x.conf', {'PORT': '10000'})
        self.assertIn('--proxy-mode', command)
        self.assertIn('--no-database-list', command)
        self.assertEqual(command[command.index('--http-port') + 1], '10000')

    def test_config_keeps_password_out_of_command_line(self):
        module = self.load()
        db = module.database_config(self.env())
        text = module.render_config(db, {'ODOO_MASTER_PASSWORD': 'master-test-value'})
        self.assertIn('db_password = s3cret-db', text)
        self.assertIn('list_db = False', text)
        self.assertIn('dbfilter = ^jewelos_demo$', text)
        self.assertIn('admin_passwd = master-test-value', text)
        self.assertNotIn('s3cret-db', ' '.join(module.server_command('/tmp/x.conf', {})))


    def test_shopify_settings_optional(self):
        self.assertIsNone(self.load().shopify_settings(self.env()))

    def test_shopify_settings_parsed(self):
        settings = self.load().shopify_settings(self.env(
            SHOPIFY_SHOP='Jewelos-Dev.myshopify.com', SHOPIFY_ACCESS_TOKEN='test-token-value',
            SHOPIFY_API_SECRET='test-secret-value', SHOPIFY_LOCATION_ID='gid://shopify/Location/9'))
        self.assertEqual(settings['shop_domain'], 'jewelos-dev.myshopify.com')
        self.assertEqual(settings['location_gid'], 'gid://shopify/Location/9')

    def test_shopify_partial_or_bad_settings_rejected_without_echo(self):
        module = self.load()
        with self.assertRaises(ValueError):
            module.shopify_settings(self.env(SHOPIFY_SHOP='jewelos-dev.myshopify.com'))
        with self.assertRaises(ValueError) as error:
            module.shopify_settings(self.env(SHOPIFY_SHOP='https://evil.example.com',
                SHOPIFY_ACCESS_TOKEN='leak-me-not', SHOPIFY_API_SECRET='x' * 12))
        self.assertNotIn('leak-me-not', str(error.exception))

    def test_bootstrap_installs_new_addons_and_configures_store(self):
        module = self.load()
        settings = {'shop_domain': 'jewelos-dev.myshopify.com', 'access_token': 't0ken-value',
                    'api_secret': 's3cret-value', 'location_gid': ''}
        self.assertIn('jewelry_shopify', module.ADDONS)
        script = module.bootstrap_script(module.demo_credentials(self.env()), 'jewelos_demo', None,
                                         seed=False, shopify=settings)
        self.assertIn("'jewelry.shopify.store'", script)
        self.assertIn('jewelos-dev.myshopify.com', script)


if __name__ == '__main__':
    unittest.main()
