"""Explicit native return of the fictional browser rehearsal; never replenishes quants directly."""
from pathlib import Path
import json
import socket
import xmlrpc.client

root = Path(__file__).resolve().parents[1]
socket.setdefaulttimeout(15)
credentials = json.loads((root / '.local/demo_credentials.json').read_text())
order = json.loads((root / '.local/rehearsal_ids.json').read_text())
url = 'http://127.0.0.1:8069'
database = 'jewelos_demo'
common = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/common')
models = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/object')
login = 'demo.manager@example.com'
password = credentials[login]
uid = common.authenticate(database, login, password, {})
assert uid

def call(model, method, args, kwargs=None):
    return models.execute_kw(database, uid, password, model, method, args, kwargs or {})

product = call('product.product', 'search_read', [[['default_code', '=', 'DEMO-J001']]],
               {'fields': ['qty_available', 'free_qty']})[0]
if product['qty_available'] == 1 and product['free_qty'] == 1:
    print('PASS: fictional rehearsal ring already available; no stock adjustment made')
else:
    assert product['qty_available'] == 0, 'Only an actually delivered fictional piece may be returned'
    picking_id = order['picking_ids'][0]
    picking = call('stock.picking', 'read', [[picking_id]],
                   {'fields': ['state', 'move_ids', 'partner_id']})[0]
    assert picking['state'] == 'done'
    assert picking['partner_id'][1].startswith('Fictional Demo Customer')
    moves = call('stock.move', 'read', [picking['move_ids']], {'fields': ['product_id', 'quantity']})
    assert len(moves) == 1 and moves[0]['product_id'][0] == product['id'] and moves[0]['quantity'] == 1
    wizard_id = call('stock.return.picking', 'create', [{'picking_id': picking_id}])
    lines = call('stock.return.picking.line', 'search_read', [[['wizard_id', '=', wizard_id]]],
                 {'fields': ['product_id']})
    assert len(lines) == 1 and lines[0]['product_id'][0] == product['id']
    call('stock.return.picking.line', 'write', [[lines[0]['id']], {'quantity': 1}])
    action = call('stock.return.picking', 'action_create_returns', [[wizard_id]])
    returned_id = action['res_id']
    returned = call('stock.picking', 'read', [[returned_id]], {'fields': ['move_ids']})[0]
    call('stock.move', 'write', [returned['move_ids'], {'quantity': 1, 'picked': True}])
    call('stock.picking', 'button_validate', [[returned_id]])
    assert call('stock.picking', 'read', [[returned_id]], {'fields': ['state']})[0]['state'] == 'done'
    product = call('product.product', 'read', [[product['id']]], {'fields': ['qty_available', 'free_qty']})[0]
    assert product['qty_available'] == 1 and product['free_qty'] == 1
    print('PASS: delivered fictional ring returned using native return wizard/transfer; On Hand and Available restored to 1')
