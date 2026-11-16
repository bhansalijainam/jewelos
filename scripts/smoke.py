"""Read-only functional foundation check inside the Odoo container."""
import os
import socket
import urllib.request
import xmlrpc.client

socket.setdefaulttimeout(10)
url = 'http://127.0.0.1:8069'
database = 'jewelos_demo'
login = os.environ.get('ODOO_SMOKE_LOGIN', 'admin')
password = os.environ.get('ODOO_SMOKE_PASSWORD', 'admin')
with urllib.request.urlopen(url + '/web/login', timeout=10) as response:
    html = response.read().decode()
    assert response.status == 200 and 'name="login"' in html, 'Login page missing'
common = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/common')
version = common.version()['server_version']
assert version.startswith('18.0'), version
uid = common.authenticate(database, login, password, {})
assert uid, 'Authentication failed; set ODOO_SMOKE_LOGIN/PASSWORD after changing admin login'
models = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/object')
required = ['crm', 'sale_management', 'sale_crm', 'sale_stock', 'stock']
modules = models.execute_kw(database, uid, password, 'ir.module.module', 'search_read',
    [[['name', 'in', required]]], {'fields': ['name', 'state']})
assert {m['name'] for m in modules if m['state'] == 'installed'} == set(required), modules
assert models.execute_kw(database, uid, password, 'res.company', 'search_count', [[]]) >= 1
print(f'PASS: Odoo {version}; login HTML, authenticated RPC, 5 required modules installed, company query')
