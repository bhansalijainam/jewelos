"""Read-only live demo readiness check; credentials are read locally, never printed."""
from pathlib import Path
import json
import os
import socket
import subprocess
import xmlrpc.client

root = Path(__file__).resolve().parents[1]
os.chdir(root)
socket.setdefaulttimeout(15)
credentials = json.loads((root / '.local/demo_credentials.json').read_text())
url = 'http://127.0.0.1:8069'
database = 'jewelos_demo'
common = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/common')
assert not common.authenticate(database, 'admin', 'admin', {}), 'Default admin password still works'
models = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/object')


def client(login):
    password = credentials[login]
    uid = common.authenticate(database, login, password, {})
    assert uid, f'Login failed for {login}; update ignored local credentials if changed'
    def call(model, method, args, kwargs=None):
        return models.execute_kw(database, uid, password, model, method, args, kwargs or {})
    return call


administrator = client('admin')
manager = client('demo.manager@example.com')
for number in range(1, 4):
    client(f'demo.sales{number}@example.com')
sales = client('demo.sales1@example.com')
counts = {}
for model, prefix, count in [('product.product', 'product_', 15), ('res.partner', 'customer_', 10),
                              ('crm.lead', 'enquiry_', 12), ('res.users', 'sales_', 3)]:
    entries = administrator('ir.model.data', 'search_read', [[['module', '=', 'jewelos_demo'],
        ['model', '=', model], ['name', '=like', prefix + '%']]], {'fields': ['res_id']})
    assert len(entries) == count, (model, len(entries))
    counts[model] = count
products = sales('product.product', 'search_read', [[['default_code', '=', 'DEMO-J001']]],
    {'fields': ['name', 'barcode', 'metal_type', 'purity', 'gemstone_type', 'qty_available', 'free_qty', 'lst_price', 'image_128']})
assert len(products) == 1
ring = products[0]
assert ring['metal_type'] == 'gold' and ring['purity'] == '18k' and ring['gemstone_type'] == 'diamond'
assert ring['barcode'] and ring['image_128']
assert ring['qty_available'] == 1 and ring['free_qty'] == 1, 'Primary ring sold/reserved; choose another piece or perform a native return before next rehearsal'
assert len(sales('crm.lead', 'search_read', [[['name', '=like', 'Fictional Enquiry %']]], {'fields': ['name']})) == 4
modules = administrator('ir.module.module', 'search_read', [[['name', 'in', ['jewelry_inventory', 'jewelry_enquiry_crm']]]],
    {'fields': ['name', 'state']})
assert len(modules) == 2 and all(module['state'] == 'installed' for module in modules)
subprocess.run([str(root / 'scripts/dev.sh'), 'smoke'], check=True,
    env={**os.environ, 'ODOO_SMOKE_LOGIN': 'admin',
         'ODOO_SMOKE_PASSWORD': credentials['admin']})
print('PASS: 4 fictional demo accounts authenticate; default admin rejected; fixture counts 15/10/12/3; images and 18K diamond ring available; own-document visibility; 2 addons installed')
