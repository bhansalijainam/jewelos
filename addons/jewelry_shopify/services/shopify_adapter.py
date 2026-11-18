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
import base64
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
        if payload.get('images'):
            # UNVERIFIED: whether omitting `files` keeps existing media must be checked live.
            product_input['files'] = [{'originalSource': self._staged_upload(image), 'contentType': 'IMAGE',
                                       'alt': image['alt'], 'filename': image['filename']}
                                      for image in payload['images']]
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

    def _staged_upload(self, image):
        """Upload image bytes to Shopify's staged storage; return the resource URL for productSet."""
        data = self._graphql("""
            mutation JewelosStagedUpload($input: [StagedUploadInput!]!) {
              stagedUploadsCreate(input: $input) {
                stagedTargets { url resourceUrl parameters { name value } }
                userErrors { field message }
              }
            }""", {'input': [{'resource': 'IMAGE', 'filename': image['filename'], 'mimeType': image['mime_type'],
                              'httpMethod': 'POST', 'fileSize': str(image['size'])}]})['stagedUploadsCreate']
        self._user_errors(data)
        target = data['stagedTargets'][0]
        form = {p['name']: p['value'] for p in target['parameters']}
        try:
            response = requests.post(target['url'], data=form, timeout=TIMEOUT, files={
                'file': (image['filename'], base64.b64decode(image['data']), image['mime_type'])})
        except requests.RequestException as error:
            raise ShopifyError(f'Image upload failed: {type(error).__name__}') from None
        if response.status_code >= 300:
            raise ShopifyError(f'Image upload failed (HTTP {response.status_code})')
        return target['resourceUrl']

    # -- storefront setup (each method finds by handle first, so re-running is safe) ----
    def ensure_metafield_definition(self, definition):
        found = self._graphql("""
            query JewelosMetafieldDefinition($ownerType: MetafieldOwnerType!, $namespace: String!, $key: String!) {
              metafieldDefinitions(first: 1, ownerType: $ownerType, namespace: $namespace, key: $key) { nodes { id } }
            }""", {'ownerType': definition['owner_type'], 'namespace': definition['namespace'],
                   'key': definition['key']})['metafieldDefinitions']['nodes']
        if found:
            return found[0]['id']
        data = self._graphql("""
            mutation JewelosMetafieldDefinitionCreate($definition: MetafieldDefinitionInput!) {
              metafieldDefinitionCreate(definition: $definition) {
                createdDefinition { id } userErrors { field message code }
              }
            }""", {'definition': {
                'name': definition['name'], 'namespace': definition['namespace'], 'key': definition['key'],
                'type': definition['type'], 'ownerType': definition['owner_type'],
                'access': {'storefront': 'PUBLIC_READ'},
                'capabilities': {'smartCollectionCondition': {'enabled': definition['filterable']}}}})
        result = data['metafieldDefinitionCreate']
        self._user_errors(result)
        return result['createdDefinition']['id']

    def ensure_collection(self, collection):
        found = self._graphql("""
            query JewelosCollection($handle: String!) { collectionByHandle(handle: $handle) { id } }""",
            {'handle': collection['handle']})['collectionByHandle']
        if found:
            return found['id']
        data = self._graphql("""
            mutation JewelosCollectionCreate($input: CollectionInput!) {
              collectionCreate(input: $input) { collection { id } userErrors { field message } }
            }""", {'input': {'handle': collection['handle'], 'title': collection['title'],
                             'ruleSet': {'appliedDisjunctively': collection['disjunctive'],
                                         'rules': collection['rules']}}})
        result = data['collectionCreate']
        self._user_errors(result)
        return result['collection']['id']

    def ensure_page(self, page):
        found = self._graphql("""
            query JewelosPage($query: String!) { pages(first: 1, query: $query) { nodes { id handle } } }""",
            {'query': f"handle:{page['handle']}"})['pages']['nodes']
        if found and found[0]['handle'] == page['handle']:
            return found[0]['id']
        data = self._graphql("""
            mutation JewelosPageCreate($page: PageCreateInput!) {
              pageCreate(page: $page) { page { id } userErrors { field message } }
            }""", {'page': {'handle': page['handle'], 'title': page['title'], 'body': page['body_html'],
                            'isPublished': True}})
        result = data['pageCreate']
        self._user_errors(result)
        return result['page']['id']

    def ensure_menu(self, menu, links):
        items = [{'title': item['title'], 'type': 'COLLECTION' if item['kind'] == 'collection' else 'PAGE',
                  'resourceId': links[(item['kind'], item['handle'])]}
                 for item in menu['items'] if (item['kind'], item['handle']) in links]
        found = self._graphql("""
            query JewelosMenus { menus(first: 25) { nodes { id handle } } }""")['menus']['nodes']
        existing = next((m['id'] for m in found if m['handle'] == menu['handle']), None)
        if existing:
            data = self._graphql("""
                mutation JewelosMenuUpdate($id: ID!, $title: String!, $items: [MenuItemUpdateInput!]!) {
                  menuUpdate(id: $id, title: $title, items: $items) { menu { id } userErrors { field message } }
                }""", {'id': existing, 'title': menu['title'], 'items': items})
            result = data['menuUpdate']
        else:
            data = self._graphql("""
                mutation JewelosMenuCreate($title: String!, $handle: String!, $items: [MenuItemCreateInput!]!) {
                  menuCreate(title: $title, handle: $handle, items: $items) { menu { id } userErrors { field message } }
                }""", {'title': menu['title'], 'handle': menu['handle'], 'items': items})
            result = data['menuCreate']
        self._user_errors(result)
        return result['menu']['id']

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
