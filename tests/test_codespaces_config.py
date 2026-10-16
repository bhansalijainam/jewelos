"""Deployment guard tests; these do not claim a Supabase or Codespaces connection."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TestCodespacesConfiguration(unittest.TestCase):
    def load(self):
        spec = importlib.util.spec_from_file_location('codespaces_demo', ROOT / 'scripts/codespaces_demo.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def values(self):
        return {'SUPABASE_DB_HOST': 'aws-0-example.pooler.supabase.com',
                'SUPABASE_DB_USER': 'jewelos_odoo.example',
                'SUPABASE_DB_PASSWORD': 'test-only-not-a-real-password'}

    def test_missing_credentials_do_not_connect_or_start(self):
        with self.assertRaises(ValueError):
            self.load().database_config({})

    def test_session_mode_and_verified_tls(self):
        result = self.load().database_config(self.values())
        self.assertEqual(result['port'], 5432)
        self.assertEqual(result['dbname'], 'postgres')
        self.assertEqual(result['sslmode'], 'verify-full')

    def test_transaction_pooler_rejected(self):
        with self.assertRaises(ValueError):
            self.load().database_config({**self.values(), 'SUPABASE_DB_PORT': '6543'})

    def test_admin_role_rejected(self):
        with self.assertRaises(ValueError):
            self.load().database_config({**self.values(), 'SUPABASE_DB_USER': 'postgres.example'})

    def test_connection_url_rejected_without_echoing_password(self):
        with self.assertRaises(ValueError) as error:
            self.load().database_config({**self.values(), 'SUPABASE_DB_HOST': 'postgres://user:secret@host/db'})
        self.assertNotIn('secret', str(error.exception))

    def test_private_credentials_are_reused(self):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'credentials.json'
            first = module.demo_credentials(path)
            second = module.demo_credentials(path)
            self.assertEqual(first, second)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertNotEqual(first['admin'], 'admin')

    def test_shell_subcommand_precedes_server_options(self):
        command = self.load().app_command('shell', '-d', 'postgres')
        self.assertEqual(command[command.index('/usr/bin/odoo') + 1], 'shell')
