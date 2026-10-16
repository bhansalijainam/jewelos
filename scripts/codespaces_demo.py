"""Codespaces-only Odoo launcher using Supabase PostgreSQL and a retained filestore."""
import argparse
import configparser
import json
import os
from pathlib import Path
import pwd
import re
import secrets
import signal
import socket
import ssl
import subprocess
import sys
import time
import xmlrpc.client

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path('/var/lib/odoo/jewelos-runtime')
CONFIG = RUNTIME / 'odoo.conf'
PID = RUNTIME / 'odoo.pid'
LOG = RUNTIME / 'odoo.log'


def database_config(values):
    names = ['SUPABASE_DB_HOST', 'SUPABASE_DB_USER', 'SUPABASE_DB_PASSWORD']
    missing = [name for name in names if not values.get(name)]
    if missing:
        raise ValueError('Missing Codespaces secrets: ' + ', '.join(missing))
    host = values['SUPABASE_DB_HOST']
    if not re.fullmatch(r'[A-Za-z0-9.-]+', host) or not host.endswith('.supabase.com') and not host.endswith('.supabase.co'):
        raise ValueError('SUPABASE_DB_HOST must be a Supabase hostname only, not a URL')
    user = values['SUPABASE_DB_USER']
    if user != 'jewelos_odoo' and not re.fullmatch(r'jewelos_odoo\.[a-z0-9]+', user):
        raise ValueError('Use the dedicated jewelos_odoo role, with project suffix for the session pooler')
    if values.get('SUPABASE_DB_PORT', '5432') != '5432':
        raise ValueError('Use direct/session port 5432; transaction pooling is unsupported')
    name = values.get('SUPABASE_DB_NAME', 'postgres')
    if name != 'postgres':
        raise ValueError('This dedicated Supabase-project configuration targets its postgres database')
    if any(char in values['SUPABASE_DB_PASSWORD'] for char in '\r\n'):
        raise ValueError('Database password must not contain a line break')
    return {'host': host, 'port': 5432, 'user': user,
            'password': values['SUPABASE_DB_PASSWORD'], 'dbname': name, 'sslmode': 'verify-full'}


def demo_credentials(path):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.exists():
        return json.loads(path.read_text())
    values = {login: secrets.token_urlsafe(24) for login in [
        'admin', 'demo.manager@example.com', *[f'demo.sales{i}@example.com' for i in range(1, 4)]]}
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as file:
        json.dump(values, file, indent=2)
    return values


def app_command(*args):
    subcommand = ['shell'] if args and args[0] == 'shell' else []
    remaining = args[1:] if subcommand else args
    command = ['/usr/bin/odoo', *subcommand, '-c', str(CONFIG), *remaining]
    if os.getuid() == 0:
        return ['/usr/sbin/runuser', '-u', 'odoo', '--', *command]
    return command


def write_private(path, text):
    path.write_text(text)
    path.chmod(0o600)
    if os.getuid() == 0:
        user = pwd.getpwnam('odoo')
        os.chown(path, user.pw_uid, user.pw_gid)


def configure(connection):
    RUNTIME.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.getuid() == 0:
        user = pwd.getpwnam('odoo')
        os.chown(RUNTIME, user.pw_uid, user.pw_gid)
    ca = os.environ.get('SUPABASE_CA_CERT')
    if ca:
        ssl.create_default_context(cadata=ca)  # Reject malformed trust material; never disable verification.
        ca_path = RUNTIME / 'supabase-ca.crt'
        write_private(ca_path, ca)
    else:
        ca_path = Path('/etc/ssl/certs/ca-certificates.crt')
    os.environ['PGSSLROOTCERT'] = str(ca_path)
    parser = configparser.ConfigParser(interpolation=None)
    options = {
        'addons_path': '/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons',
        'data_dir': '/var/lib/odoo', 'db_name': connection['dbname'],
        'dbfilter': '^' + re.escape(connection['dbname']) + '$',
        'db_host': connection['host'], 'db_port': str(connection['port']),
        'db_user': connection['user'], 'db_password': connection['password'],
        'db_sslmode': 'verify-full', 'db_maxconn': '8',
        'list_db': 'False', 'http_port': '8069', 'workers': '0',
        'max_cron_threads': '1', 'proxy_mode': 'True',
        'admin_passwd': secrets.token_urlsafe(40),
    }
    parser['options'] = options
    from io import StringIO
    output = StringIO()
    parser.write(output)
    write_private(CONFIG, output.getvalue())


def preflight(connection):
    import psycopg2  # Provided by the pinned Odoo image, not a new host dependency.
    try:
        database = psycopg2.connect(**connection, connect_timeout=15,
                                    sslrootcert=os.environ['PGSSLROOTCERT'])
    except psycopg2.Error:
        raise RuntimeError('Supabase connection failed: check session endpoint, password, network restrictions and CA trust') from None
    with database, database.cursor() as cursor:
        cursor.execute("SELECT current_user, rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname=current_user")
        role = cursor.fetchone()
        if role != ('jewelos_odoo', False, False, False):
            raise RuntimeError('Use the restricted jewelos_odoo database role from the provisioning instructions')
        cursor.execute("SELECT has_schema_privilege(current_user, 'public', 'CREATE')")
        if not cursor.fetchone()[0]:
            raise RuntimeError('The Odoo role needs USAGE and CREATE on the dedicated public schema')
        cursor.execute("SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace WHERE e.extname='pg_trgm'")
        if cursor.fetchone() != ('public',):
            raise RuntimeError('Enable pg_trgm in the public schema before initializing Odoo')
        cursor.execute("SELECT to_regclass('public.ir_module_module') IS NOT NULL")
        initialized = cursor.fetchone()[0]
        if not initialized:
            cursor.execute("""SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname='public' AND c.relkind IN ('r','p')
                AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid='pg_class'::regclass
                                AND d.objid=c.oid AND d.deptype='e') LIMIT 1""")
            if cursor.fetchone():
                raise RuntimeError('Public schema contains another application: use a dedicated empty Supabase project')
    database.close()
    return initialized


def running():
    if not PID.exists():
        return None
    try:
        pid = int(PID.read_text())
        command = Path(f'/proc/{pid}/cmdline').read_bytes()
        return pid if str(CONFIG).encode() in command else None
    except (ValueError, FileNotFoundError, ProcessLookupError):
        return None


def seed_and_secure(database, credentials):
    code = (ROOT / 'scripts/demo_seed.py').read_text()
    # The fixture's database guard remains explicit for this new dedicated target.
    code += '\nseed_demo(env, ' + repr(credentials) + ', expected_database=' + repr(database) + ')\n'
    code += "env['ir.config_parameter'].set_param('report.url', 'http://127.0.0.1:8069')\n"
    codespace = os.environ.get('CODESPACE_NAME')
    domain = os.environ.get('GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN', 'app.github.dev')
    if codespace:
        address = f'https://{codespace}-8069.{domain}'
        code += "env['ir.config_parameter'].set_param('web.base.url', " + repr(address) + ")\n"
        code += "env['ir.config_parameter'].set_param('web.base.url.freeze', 'True')\n"
    code += "env.ref('base.user_admin').write({'password': " + repr(credentials['admin']) + "})\nenv.cr.commit()\n"
    with LOG.open('a') as output:
        subprocess.run(app_command('shell', '-d', database, '--no-http', '--max-cron-threads=0'),
                       input=code, text=True, stdout=output, stderr=output, check=True, cwd='/var/lib/odoo')


def verify(database, credentials):
    socket.setdefaulttimeout(10)
    common = xmlrpc.client.ServerProxy('http://127.0.0.1:8069/xmlrpc/2/common')
    for _ in range(45):
        try:
            if common.version()['server_version'].startswith('18.0'):
                break
        except (OSError, xmlrpc.client.Error):
            time.sleep(1)
    else:
        raise RuntimeError('Odoo did not become ready; inspect the private runtime log')
    if common.authenticate(database, 'admin', 'admin', {}):
        raise RuntimeError('Default administrator password still works')
    login = 'demo.sales1@example.com'
    uid = common.authenticate(database, login, credentials[login], {})
    if not uid:
        raise RuntimeError('Demo salesperson authentication failed')
    models = xmlrpc.client.ServerProxy('http://127.0.0.1:8069/xmlrpc/2/object')
    products = models.execute_kw(database, uid, credentials[login], 'product.product', 'search_read',
        [[['default_code', '=', 'DEMO-J001']]], {'fields': ['metal_type', 'purity', 'image_128']})
    if not products or products[0]['purity'] != '18k' or not products[0]['image_128']:
        raise RuntimeError('Jewelry fixture or retained filestore failed validation')
    print('PASS: Odoo 18, default admin rejection, salesperson authentication and illustrated jewelry fixture')


def start(allow_missing=False):
    if running():
        print('Odoo is already running; use status to verify it')
        return
    try:
        connection = database_config(os.environ)
    except ValueError as error:
        if allow_missing and str(error).startswith('Missing Codespaces secrets:'):
            print(str(error) + '\nNo Odoo server started. Follow docs/CODESPACES_SUPABASE.md, then restart the Codespace.')
            return
        raise
    binding = RUNTIME / 'target.json'
    target = {key: connection[key] for key in ('host', 'port', 'user', 'dbname')}
    if binding.exists() and json.loads(binding.read_text()) != target:
        raise RuntimeError('This filestore belongs to a different database target; use its matching Codespace/volume')
    configure(connection)
    initialized = preflight(connection)
    credentials_path = RUNTIME / 'demo_credentials.json'
    if initialized and not credentials_path.exists():
        raise RuntimeError('Existing Odoo database but credentials/filestore volume is missing. Restore the original volume; do not reset accounts.')
    write_private(binding, json.dumps(target))
    credentials = demo_credentials(credentials_path)
    write_private(credentials_path, json.dumps(credentials, indent=2))
    with LOG.open('a') as output:
        subprocess.run(app_command('-d', connection['dbname'], '--init', 'jewelry_inventory,jewelry_enquiry_crm',
            '--without-demo=all', '--stop-after-init', '--no-http', '--max-cron-threads=0'),
            stdout=output, stderr=output, check=True, cwd='/var/lib/odoo')
    marker = RUNTIME / 'bootstrap.ready'
    if not marker.exists():
        seed_and_secure(connection['dbname'], credentials)
        write_private(marker, 'Fictional demo seeded; local credentials secured\n')
    import psycopg2
    with psycopg2.connect(**connection, connect_timeout=15,
                         sslrootcert=os.environ['PGSSLROOTCERT']) as db:
        with db.cursor() as cursor:
            cursor.execute("""SELECT tablename FROM pg_tables
                WHERE schemaname='public' AND tableowner=current_user
                AND (has_table_privilege('anon', quote_ident(schemaname)||'.'||quote_ident(tablename), 'SELECT,INSERT,UPDATE,DELETE')
                  OR has_table_privilege('authenticated', quote_ident(schemaname)||'.'||quote_ident(tablename), 'SELECT,INSERT,UPDATE,DELETE')) LIMIT 1""")
            if cursor.fetchone():
                raise RuntimeError('Supabase API roles have access to Odoo tables. Revoke those grants and keep the Data API disabled before sharing.')
    local = ROOT / '.local' / 'codespaces_credentials.json'
    local.parent.mkdir(exist_ok=True, mode=0o700)
    local.write_text(json.dumps(credentials, indent=2))
    local.chmod(0o600)
    with LOG.open('a') as output:
        process = subprocess.Popen(app_command(), stdout=output, stderr=output, start_new_session=True, cwd='/var/lib/odoo')
    PID.write_text(str(process.pid))
    try:
        verify(connection['dbname'], credentials)
    except Exception:
        os.killpg(process.pid, signal.SIGTERM)
        PID.unlink(missing_ok=True)
        raise
    print('Ready locally. Keep port 8069 private until the forwarded HTTPS URL is verified. Credentials: .local/codespaces_credentials.json')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['start', 'status', 'stop'])
    parser.add_argument('--allow-missing', action='store_true')
    args = parser.parse_args()
    try:
        if args.action == 'start':
            start(args.allow_missing)
        elif args.action == 'status':
            if not running():
                raise RuntimeError('No managed Odoo process is running')
            verify(database_config(os.environ)['dbname'], json.loads((RUNTIME / 'demo_credentials.json').read_text()))
        elif running():
            os.killpg(running(), signal.SIGTERM)
            PID.unlink(missing_ok=True)
            print('Stopped this launcher\'s Odoo process; database and filestore retained')
    except (ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        if isinstance(error, subprocess.CalledProcessError):
            print('Odoo setup failed; inspect /var/lib/odoo/jewelos-runtime/odoo.log without sharing secret values', file=sys.stderr)
        else:
            print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
