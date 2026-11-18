import base64
import hashlib
import hmac
import json
import logging

from odoo import http
from odoo.http import request

from ..services.shopify_adapter import normalize_webhook_order

_logger = logging.getLogger(__name__)
ORDER_TOPICS = {'orders/create', 'orders/updated', 'orders/cancelled'}


class ShopifyWebhook(http.Controller):
    @http.route('/jewelos/shopify/webhook', type='http', auth='public', methods=['POST'], csrf=False, save_session=False)
    def webhook(self):
        body = request.httprequest.get_data()
        headers = request.httprequest.headers
        domain = (headers.get('X-Shopify-Shop-Domain') or '').lower()
        signature = headers.get('X-Shopify-Hmac-Sha256') or ''
        # Public route: sudo only to find the store and read its secret; nothing is
        # parsed or written until the signature over the raw body checks out.
        store = request.env['jewelry.shopify.store'].sudo().search(
            [('shop_domain', '=', domain), ('active', '=', True)], limit=1) if domain else None
        if not store or not store.api_secret or not signature:
            return request.make_response('unauthorized', status=401)
        expected = base64.b64encode(hmac.new(store.api_secret.encode(), body, hashlib.sha256).digest()).decode()
        if not hmac.compare_digest(expected, signature):
            return request.make_response('unauthorized', status=401)
        topic = headers.get('X-Shopify-Topic')
        if topic in ORDER_TOPICS:
            data = normalize_webhook_order(json.loads(body))
            if topic == 'orders/cancelled':
                data['cancelled'] = True
            store._shopify_import_order(data)
        else:
            _logger.info('Ignoring Shopify webhook topic %s', topic)
        return request.make_response('ok', status=200)
