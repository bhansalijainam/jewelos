#!/usr/bin/env python3
"""Host launcher: retain randomly generated credentials locally, never print them."""
from pathlib import Path
import json
import os
import secrets
import subprocess
import xmlrpc.client

root = Path(__file__).resolve().parents[1]
os.chdir(root)
local = root / '.local'
local.mkdir(mode=0o700, exist_ok=True)
local.chmod(0o700)
path = local / 'demo_credentials.json'
if path.exists():
    credentials = json.loads(path.read_text())
else:
    credentials = {login: secrets.token_urlsafe(24) for login in [
        'admin', 'demo.manager@example.com', *[f'demo.sales{i}@example.com' for i in range(1, 4)]]}
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as file:
        json.dump(credentials, file, indent=2)
code = (root / 'scripts/demo_seed.py').read_text()
code += '\nseed_demo(env, ' + repr(credentials) + ')\n'
# Rotate initial admin only when the initial credential still authenticates.
common = xmlrpc.client.ServerProxy('http://127.0.0.1:8069/xmlrpc/2/common')
if common.authenticate('jewelos_demo', 'admin', 'admin', {}):
    code += "env.ref('base.user_admin').write({'password': " + repr(credentials['admin']) + "})\nenv.cr.commit()\n"
subprocess.run(['docker', 'compose', 'exec', '-T', 'odoo', '/entrypoint.sh', 'odoo',
    'shell', '-d', 'jewelos_demo', '--no-http', '--max-cron-threads=0'], input=code, text=True, check=True)
if common.authenticate('jewelos_demo', 'admin', 'admin', {}):
    raise SystemExit('FAIL: default administrator password remains usable')
print('PASS: default admin login rejected. Local demo credentials retained in ignored .local/demo_credentials.json; values not printed.')
