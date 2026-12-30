"""Hosted launcher for the fictional JewelOS demo on any Docker PaaS (Render, Railway, ...).

Reads the database from DATABASE_URL and the five demo-account passwords from platform
secrets, initializes and seeds a fresh database once, updates the custom addons on each
deploy, then replaces itself with the Odoo server in proxy mode on $PORT. Attachments
(product images) are stored in PostgreSQL so no persistent disk is required.
Secrets are written only to a private config file; nothing secret is printed.
"""
import configparser
import re
from io import StringIO
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.parse import unquote, urlsplit

ADDONS = 'jewelry_inventory,jewelry_enquiry_crm,jewelry_shopify,jewelry_pos,jewelry_repair'
SEED = Path('/opt/jewelos/demo_seed.py')
RUNTIME = Path(os.environ.get('JEWELOS_RUNTIME', '/tmp/jewelos'))
ACCOUNTS = {
    'admin': 'ODOO_ADMIN_PASSWORD',
    'demo.manager@example.com': 'DEMO_MANAGER_PASSWORD',
    'demo.sales1@example.com': 'DEMO_SALES1_PASSWORD',
    'demo.sales2@example.com': 'DEMO_SALES2_PASSWORD',
    'demo.sales3@example.com': 'DEMO_SALES3_PASSWORD',
}
SAFE_SSLMODES = {'prefer', 'require', 'verify-ca', 'verify-full'}
SHOPIFY_DOMAIN = re.compile(r'^[a-z0-9][a-z0-9-]*\.myshopify\.com$')


def log(message):
    print('[jewelos] ' + message, flush=True)


def database_config(env):
    url = env.get('DATABASE_URL')
    if not url:
        raise ValueError('DATABASE_URL is required (postgresql://user:password@host:port/database)')
    parts = urlsplit(url)
    if parts.scheme not in ('postgres', 'postgresql') or not parts.hostname or not parts.username:
        raise ValueError('DATABASE_URL must be a postgresql:// URL with host, user and database')
    dbname = parts.path.lstrip('/')
    if not dbname:
        raise ValueError('DATABASE_URL must name a database')
    user = unquote(parts.username)
    if user == 'postgres':
        raise ValueError('Odoo refuses the postgres superuser; use the dedicated database owner role')
    sslmode = env.get('DB_SSLMODE', 'prefer')
    if sslmode not in SAFE_SSLMODES:
        raise ValueError('DB_SSLMODE must be one of ' + ', '.join(sorted(SAFE_SSLMODES)))
    return {'host': parts.hostname, 'port': parts.port or 5432, 'user': user,
            'password': unquote(parts.password or ''), 'dbname': unquote(dbname), 'sslmode': sslmode}


def demo_credentials(env):
    missing = [name for name in ACCOUNTS.values() if not env.get(name)]
    if missing:
        raise ValueError('Missing demo password secrets: ' + ', '.join(missing))
    credentials = {login: env[name] for login, name in ACCOUNTS.items()}
    if any(len(value) < 12 or value.lower() in ('admin', 'password') for value in credentials.values()):
        raise ValueError('Demo passwords must be at least 12 characters and not a default value')
    if len(set(credentials.values())) != len(credentials):
        raise ValueError('Each demo account needs its own unique password')
    return credentials


def shopify_settings(env):
    """Optional Shopify connection from platform secrets; all-or-nothing."""
    names = ('SHOPIFY_SHOP', 'SHOPIFY_ACCESS_TOKEN', 'SHOPIFY_API_SECRET')
    present = [name for name in names if env.get(name)]
    if not present:
        return None
    if len(present) != len(names):
        raise ValueError('Set all of SHOPIFY_SHOP, SHOPIFY_ACCESS_TOKEN and SHOPIFY_API_SECRET, or none')
    domain = env['SHOPIFY_SHOP'].strip().lower()
    if not SHOPIFY_DOMAIN.match(domain):
        raise ValueError('SHOPIFY_SHOP must be only the store domain, like your-store.myshopify.com')
    return {'shop_domain': domain, 'access_token': env['SHOPIFY_ACCESS_TOKEN'],
            'api_secret': env['SHOPIFY_API_SECRET'], 'location_gid': env.get('SHOPIFY_LOCATION_ID', '')}


def public_url(env):
    url = env.get('PUBLIC_URL') or env.get('RENDER_EXTERNAL_URL')
    if not url:
        return None
    if not url.startswith('https://'):
        raise ValueError('PUBLIC_URL must be an https:// address')
    return url.rstrip('/')


def render_config(db, env):
    parser = configparser.ConfigParser(interpolation=None)
    parser['options'] = {
        'addons_path': '/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons',
        'data_dir': '/var/lib/odoo',
        'db_host': db['host'], 'db_port': str(db['port']), 'db_user': db['user'],
        'db_password': db['password'], 'db_name': db['dbname'], 'db_sslmode': db['sslmode'],
        'dbfilter': '^' + re.escape(db['dbname']) + '$', 'db_maxconn': env.get('ODOO_DB_MAXCONN', '8'),
        'list_db': 'False', 'proxy_mode': 'True', 'without_demo': 'all',
        'workers': '0', 'max_cron_threads': '1',
        'limit_time_real': '600',
        'admin_passwd': env.get('ODOO_MASTER_PASSWORD') or secrets.token_urlsafe(40),
    }
    output = StringIO()
    parser.write(output)
    return output.getvalue()


def server_command(config_path, env):
    return ['odoo', '-c', str(config_path), '--http-port', env.get('PORT', '8069'),
            '--proxy-mode', '--no-database-list']


def odoo(config_path, *args, stdin=None):
    subcommand = ['shell'] if args and args[0] == 'shell' else []
    rest = args[1:] if subcommand else args
    subprocess.run(['odoo', *subcommand, '-c', str(config_path), *rest, '--no-http',
                    '--max-cron-threads=0'], input=stdin, text=True, check=True)


def wait_for_database(db, attempts=60):
    import psycopg2  # Provided by the pinned Odoo image.
    for attempt in range(attempts):
        try:
            connection = psycopg2.connect(host=db['host'], port=db['port'], user=db['user'],
                password=db['password'], dbname=db['dbname'], sslmode=db['sslmode'], connect_timeout=10)
        except psycopg2.OperationalError:
            if attempt == attempts - 1:
                raise RuntimeError('Database unreachable: check DATABASE_URL and network access') from None
            time.sleep(2)
            continue
        with connection, connection.cursor() as cursor:
            cursor.execute("SELECT rolsuper FROM pg_roles WHERE rolname = current_user")
            if cursor.fetchone()[0]:
                raise RuntimeError('Refusing a superuser database role; use the database owner role')
            cursor.execute("SELECT to_regclass('public.ir_module_module') IS NOT NULL")
            initialized = cursor.fetchone()[0]
            seeded = False
            if initialized:
                cursor.execute("SELECT 1 FROM ir_config_parameter WHERE key = 'jewelos.demo_seeded'")
                seeded = cursor.fetchone() is not None
        connection.close()
        return initialized, seeded
    raise AssertionError('unreachable')


def bootstrap_script(credentials, dbname, url, seed, shopify=None):
    code = ["ICP = env['ir.config_parameter'].sudo()",
            # Product images and other attachments live in PostgreSQL: no disk needed.
            "ICP.set_param('ir_attachment.location', 'db')",
            "env['ir.attachment'].sudo().force_storage()",
            "env.cr.commit()"]
    if seed:
        code.append(SEED.read_text())
        code.append('seed_demo(env, ' + repr(credentials) + ', expected_database=' + repr(dbname) + ')')
        code.append("ICP.set_param('jewelos.demo_seeded', '1')")
    # Platform secrets stay authoritative: re-apply on each deploy so rotation works.
    for login, password in credentials.items():
        code.append("user = env['res.users'].sudo().with_context(active_test=False).search("
                    "[('login', '=', " + repr(login) + ")], limit=1)")
        code.append("assert user, 'missing demo account'")
        code.append("user.write({'password': " + repr(password) + "})")
    code.append("ICP.set_param('report.url', 'http://127.0.0.1:' + " + repr(os.environ.get('PORT', '8069')) + ")")
    if url:
        code.append("ICP.set_param('web.base.url', " + repr(url) + ")")
        code.append("ICP.set_param('web.base.url.freeze', 'True')")
    if shopify:
        # Platform secrets stay authoritative for the Shopify connection, like passwords.
        values = {k: v for k, v in shopify.items() if v}
        code.append("Store = env['jewelry.shopify.store'].sudo()")
        code.append("store = Store.with_context(active_test=False).search([('shop_domain', '=', "
                    + repr(shopify['shop_domain']) + ")], limit=1)")
        code.append("values = " + repr(values))
        code.append("store.write(values) if store else Store.create(dict(values, name='Shopify'))")
    code.append("env.cr.commit()")
    code.append("print('[jewelos] demo accounts secured')")
    return '\n'.join(code) + '\n'


def main():
    env = os.environ
    try:
        db = database_config(env)
        credentials = demo_credentials(env)
        url = public_url(env)
        shopify = shopify_settings(env)
    except ValueError as error:
        log('configuration error: ' + str(error))
        return 2
    RUNTIME.mkdir(parents=True, exist_ok=True, mode=0o700)
    config_path = RUNTIME / 'odoo.conf'
    config_path.write_text(render_config(db, env))
    config_path.chmod(0o600)
    try:
        initialized, seeded = wait_for_database(db)
        if initialized:
            log('existing database: installing new and updating custom addons')
            odoo(config_path, '-d', db['dbname'], '-i', ADDONS, '-u', ADDONS, '--stop-after-init')
        else:
            log('empty database: installing Odoo apps and JewelOS addons (first boot takes a few minutes)')
            odoo(config_path, '-d', db['dbname'], '-i', ADDONS, '--stop-after-init')
        odoo(config_path, 'shell', '-d', db['dbname'],
             stdin=bootstrap_script(credentials, db['dbname'], url, seed=not seeded, shopify=shopify))
    except (RuntimeError, subprocess.CalledProcessError) as error:
        log('startup failed: ' + (str(error) if isinstance(error, RuntimeError) else 'Odoo command exited non-zero'))
        return 1
    log('starting Odoo' + (' at ' + url if url else ''))
    command = server_command(config_path, env)
    os.execvp(command[0], command)


if __name__ == '__main__':
    sys.exit(main())
