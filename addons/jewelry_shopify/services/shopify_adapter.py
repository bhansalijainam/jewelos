"""The ONLY place that knows Shopify's wire format.

UNVERIFIED: the GraphQL documents and field names below were written without access to
shopify.dev (blocked in the build environment on 2026-11-17). Before any live use, check
every document against the dev store with schema introspection (see docs/SHOPIFY.md) and
fix field names here. The rest of the addon talks to this class through plain dicts:

    payload  -> see ShopifyBinding._shopify_payload()
    refs     -> {'product_gid', 'variant_gid', 'inventory_item_gid'}
    order    -> {'gid', 'name', 'email', 'customer_name', 'cancelled', 'currency',
                 'lines': [{'variant_gid', 'sku', 'title', 'quantity', 'price'}]}
"""
import logging
import time

import requests

_logger = logging.getLogger(__name__)

DEFAULT_API_VERSION = '2026-01'
TIMEOUT = 30


class ShopifyError(Exception):
    """A Shopify call failed. Messages never contain the access token."""


class ShopifyAdapter:
    def __init__(self, shop_domain, access_token, api_version=None):
        self.url = f'https://{shop_domain}/admin/api/{api_version or DEFAULT_API_VERSION}/graphql.json'
        self._headers = {'X-Shopify-Access-Token': access_token, 'Content-Type': 'application/json'}

    # -- transport -------------------------------------------------------------------
    def _graphql(self, query, variables=None, attempts=4):
        for attempt in range(attempts):
            try:
                response = requests.post(self.url, json={'query': query, 'variables': variables or {}},
                                         headers=self._headers, timeout=TIMEOUT)
            except requests.RequestException as error:
                raise ShopifyError(f'Shopify unreachable: {type(error).__name__}') from None
            if response.status_code == 429 or response.status_code >= 500:
                time.sleep(2 ** attempt)
                continue
            if response.status_code in (401, 403):
                raise ShopifyError(f'Shopify refused the credentials (HTTP {response.status_code})')
            if response.status_code != 200:
                raise ShopifyError(f'Shopify HTTP {response.status_code}')
            body = response.json()
            errors = body.get('errors') or []
            if any((e.get('extensions') or {}).get('code') == 'THROTTLED' for e in errors):
                time.sleep(2 ** attempt)
                continue
            if errors:
                raise ShopifyError('; '.join(e.get('message', 'GraphQL error') for e in errors)[:500])
            return body['data']
        raise ShopifyError('Shopify rate limit: retries exhausted')

    @staticmethod
    def _user_errors(result):
        errors = result.get('userErrors') or []
        if errors:
            raise ShopifyError('; '.join(f"{'.'.join(e.get('field') or [])}: {e.get('message')}"
                                         for e in errors)[:500])

    # -- store -----------------------------------------------------------------------
    def test_connection(self):
        data = self._graphql('{ shop { name } locations(first: 10) { nodes { id name } } }')
        return {'shop_name': data['shop']['name'],
                'locations': [(n['id'], n['name']) for n in data['locations']['nodes']]}

    # -- products --------------------------------------------------------------------
    def upsert_product(self, payload, refs):
        variant = {
            'optionValues': [{'optionName': 'Title', 'name': 'Default Title'}],
            'price': payload['price'], 'barcode': payload['barcode'],
            'inventoryPolicy': 'DENY',
            'inventoryItem': {'sku': payload['sku'], 'tracked': True},
        }
        if refs.get('variant_gid'):
            variant['id'] = refs['variant_gid']
        product_input = {
            'handle': payload['handle'], 'title': payload['title'],
            'descriptionHtml': payload['description_html'], 'vendor': payload['vendor'],
            'productType': payload['product_type'], 'tags': payload['tags'],
            'status': payload['status'], 'metafields': payload['metafields'],
            'productOptions': [{'name': 'Title', 'values': [{'name': 'Default Title'}]}],
            'variants': [variant],
        }
        identifier = {'id': refs['product_gid']} if refs.get('product_gid') else {'handle': payload['handle']}
        data = self._graphql("""
            mutation JewelosProductSet($input: ProductSetInput!, $identifier: ProductSetIdentifiers) {
              productSet(synchronous: true, input: $input, identifier: $identifier) {
                product { id variants(first: 1) { nodes { id inventoryItem { id } } } }
                userErrors { field message code }
              }
            }""", {'input': product_input, 'identifier': identifier})
        result = data['productSet']
        self._user_errors(result)
        node = result['product']['variants']['nodes'][0]
        return {'product_gid': result['product']['id'], 'variant_gid': node['id'],
                'inventory_item_gid': node['inventoryItem']['id']}

    def set_inventory(self, inventory_item_gid, location_gid, quantity):
        data = self._graphql("""
            mutation JewelosInventorySet($input: InventorySetQuantitiesInput!) {
              inventorySetQuantities(input: $input) { userErrors { field message code } }
            }""", {'input': {'name': 'available', 'reason': 'correction', 'ignoreCompareQuantity': True,
                             'quantities': [{'inventoryItemId': inventory_item_gid,
                                             'locationId': location_gid, 'quantity': int(quantity)}]}})
        self._user_errors(data['inventorySetQuantities'])

    def set_status(self, product_gid, status):
        data = self._graphql("""
            mutation JewelosProductStatus($input: ProductInput!) {
              productUpdate(input: $input) { userErrors { field message } }
            }""", {'input': {'id': product_gid, 'status': status}})
        self._user_errors(data['productUpdate'])

    # -- orders ----------------------------------------------------------------------
    def fetch_orders(self, updated_since):
        query = f"updated_at:>'{updated_since.strftime('%Y-%m-%dT%H:%M:%SZ')}'" if updated_since else ''
        orders, cursor = [], None
        while True:
            data = self._graphql("""
                query JewelosOrders($query: String, $after: String) {
                  orders(first: 50, after: $after, query: $query, sortKey: UPDATED_AT) {
                    pageInfo { hasNextPage endCursor }
                    nodes { id name email cancelledAt currencyCode
                      customer { firstName lastName }
                      lineItems(first: 50) { nodes { sku title quantity variant { id }
                        originalUnitPriceSet { shopMoney { amount } } } } }
                  }
                }""", {'query': query, 'after': cursor})['orders']
            for node in data['nodes']:
                customer = node.get('customer') or {}
                orders.append({
                    'gid': node['id'], 'name': node['name'], 'email': node.get('email'),
                    'customer_name': ' '.join(filter(None, [customer.get('firstName'), customer.get('lastName')])),
                    'cancelled': bool(node.get('cancelledAt')), 'currency': node.get('currencyCode'),
                    'lines': [{'variant_gid': (line.get('variant') or {}).get('id'), 'sku': line.get('sku'),
                               'title': line.get('title'), 'quantity': line.get('quantity') or 0,
                               'price': float(line['originalUnitPriceSet']['shopMoney']['amount'])}
                              for line in node['lineItems']['nodes']],
                })
            if not data['pageInfo']['hasNextPage']:
                return orders
            cursor = data['pageInfo']['endCursor']

    def create_fulfillment(self, order_gid):
        data = self._graphql("""
            query JewelosFulfillmentOrders($id: ID!) {
              order(id: $id) { fulfillmentOrders(first: 10) { nodes { id status } } }
            }""", {'id': order_gid})
        open_orders = [n['id'] for n in data['order']['fulfillmentOrders']['nodes']
                       if n['status'] in ('OPEN', 'IN_PROGRESS')]
        if not open_orders:
            return
        data = self._graphql("""
            mutation JewelosFulfil($fulfillment: FulfillmentInput!) {
              fulfillmentCreate(fulfillment: $fulfillment) { userErrors { field message } }
            }""", {'fulfillment': {'notifyCustomer': False, 'lineItemsByFulfillmentOrder':
                                   [{'fulfillmentOrderId': gid} for gid in open_orders]}})
        self._user_errors(data['fulfillmentCreate'])


def normalize_webhook_order(payload):
    """Shopify order webhooks deliver REST-shaped JSON; convert to the internal order dict."""
    customer = payload.get('customer') or {}
    return {
        'gid': payload.get('admin_graphql_api_id') or f"gid://shopify/Order/{payload['id']}",
        'name': payload.get('name'), 'email': payload.get('email'),
        'customer_name': ' '.join(filter(None, [customer.get('first_name'), customer.get('last_name')])),
        'cancelled': bool(payload.get('cancelled_at')), 'currency': payload.get('currency'),
        'lines': [{'variant_gid': f"gid://shopify/ProductVariant/{line['variant_id']}" if line.get('variant_id') else None,
                   'sku': line.get('sku'), 'title': line.get('title'),
                   'quantity': line.get('quantity') or 0, 'price': float(line.get('price') or 0)}
                  for line in payload.get('line_items') or []],
    }
