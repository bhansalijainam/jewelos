#!/usr/bin/env python3
"""Go-live checks for a deployed JewelOS app (Odoo on Render) or the marketing website.

    python3 scripts/launch_check.py app https://jewelos-demo.onrender.com
    python3 scripts/launch_check.py site https://jewelos.vercel.app

Optional for `app`: set LAUNCH_CHECK_LOGIN and LAUNCH_CHECK_PASSWORD (a demo account)
to also prove a real login works. Nothing secret is printed. Exit code 1 on any FAIL.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import xmlrpc.client

SITE_HEADERS = ('content-security-policy', 'strict-transport-security', 'x-content-type-options',
                'referrer-policy')


class Report:
    def __init__(self):
        self.failed = 0

    def check(self, name, ok, detail=''):
        self.failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}{f' ({detail})' if detail else ''}")


def fetch(url, data=None, headers=None):
    request = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, dict(response.headers.items()), response.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers.items()), error.read().decode('utf-8', 'replace')


def check_https(report, url, allow_http):
    if url.startswith('https://'):
        report.check('served over HTTPS with a verified certificate', True)
    elif allow_http:
        print('SKIP  HTTPS (plain http allowed for local testing only)')
    else:
        report.check('served over HTTPS with a verified certificate', False, 'URL is not https://')


def check_app(report, url, db):
    status, _headers, body = fetch(url + '/web/health')
    report.check('health endpoint', status == 200 and '"pass"' in body, f'HTTP {status}')
    status, _headers, body = fetch(url + '/web/login')
    report.check('login page loads', status == 200 and 'name="login"' in body, f'HTTP {status}')
    status, _headers, body = fetch(url + '/web/database/manager')
    report.check('database manager disabled', 'database manager has been disabled' in body.lower(), f'HTTP {status}')
    payload = json.dumps({'jsonrpc': '2.0', 'method': 'call',
                          'params': {'service': 'db', 'method': 'list', 'args': []}}).encode()
    _status, _headers, body = fetch(url + '/jsonrpc', payload, {'Content-Type': 'application/json'})
    report.check('database list hidden', '"error"' in body and 'AccessDenied' in body)
    common = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/common')
    version = common.version().get('server_version', '')
    report.check('Odoo 18 responding', version.startswith('18.0'), version)
    report.check('default admin/admin rejected', not common.authenticate(db, 'admin', 'admin', {}))
    login, password = os.environ.get('LAUNCH_CHECK_LOGIN'), os.environ.get('LAUNCH_CHECK_PASSWORD')
    if login and password:
        uid = common.authenticate(db, login, password, {})
        report.check('demo account can log in', bool(uid), login)
        if uid:
            models = xmlrpc.client.ServerProxy(url + '/xmlrpc/2/object')
            count = models.execute_kw(db, uid, password, 'product.product', 'search_count',
                                      [[['jewelry_category', '!=', False]]])
            report.check('jewelry catalog visible to the demo account', count > 0, f'{count} pieces')
    else:
        print('SKIP  demo account login (set LAUNCH_CHECK_LOGIN and LAUNCH_CHECK_PASSWORD)')


def check_site(report, url):
    status, headers, body = fetch(url + '/')
    report.check('home page loads', status == 200 and 'JewelOS' in body, f'HTTP {status}')
    lower = {k.lower(): v for k, v in headers.items()}
    missing = [h for h in SITE_HEADERS if h not in lower]
    report.check('security headers set', not missing, 'missing: ' + ', '.join(missing) if missing else '')
    report.check('demo contact address filled in', 'CONTACT_EMAIL' not in body)
    for path in ('/styles.css', '/favicon.svg', '/img/02-inventory.jpg', '/img/og.jpg'):
        status, _headers, _body = fetch(url + path)
        report.check(f'asset {path}', status == 200, f'HTTP {status}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('target', choices=['app', 'site'])
    parser.add_argument('url')
    parser.add_argument('--db', default='jewelos_demo', help='Odoo database name (render.yaml uses jewelos_demo)')
    parser.add_argument('--allow-http', action='store_true', help='local testing only')
    args = parser.parse_args(argv)
    url = args.url.rstrip('/')
    report = Report()
    check_https(report, url, args.allow_http)
    try:
        check_app(report, url, args.db) if args.target == 'app' else check_site(report, url)
    except (OSError, xmlrpc.client.Error) as error:
        report.check('reachable', False, type(error).__name__)
    print(f"\n{'READY' if not report.failed else 'NOT READY'}: {report.failed} check(s) failed")
    return 1 if report.failed else 0


if __name__ == '__main__':
    sys.exit(main())
