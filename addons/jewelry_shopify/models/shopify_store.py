import logging
import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..services.shopify_adapter import DEFAULT_API_VERSION, ShopifyAdapter, ShopifyError

_logger = logging.getLogger(__name__)
DOMAIN = re.compile(r'^[a-z0-9][a-z0-9-]*\.myshopify\.com$')


class ShopifyStore(models.Model):
    _name = 'jewelry.shopify.store'
    _description = 'Shopify store'

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    shop_domain = fields.Char(required=True, help='e.g. your-store.myshopify.com')
    api_version = fields.Char('API version', default=DEFAULT_API_VERSION, required=True)
    access_token = fields.Char(groups='base.group_system', copy=False)
    api_secret = fields.Char('Webhook secret', groups='base.group_system', copy=False)
    location_gid = fields.Char('Shopify location ID')
    pricelist_id = fields.Many2one('product.pricelist')
    team_id = fields.Many2one('crm.team', string='Sales team')
    responsible_id = fields.Many2one('res.users', string='Responsible',
        default=lambda self: self.env.user, help='Receives activities for orders needing attention.')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True)
    last_order_poll = fields.Datetime(readonly=True)
    binding_ids = fields.One2many('jewelry.shopify.binding', 'store_id')
    setup_item_ids = fields.One2many('jewelry.shopify.setup.item', 'store_id')

    def action_setup_storefront(self):
        self.ensure_one()
        self.check_access('write')
        self._shopify_setup_storefront()
        failed = self.setup_item_ids.filtered(lambda item: item.state == 'error')
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'type': 'warning' if failed else 'success',
            'title': _('Storefront set up') if not failed else _('Storefront set up with %s problem(s)', len(failed)),
            'message': _('Run it again to retry; finished items are skipped.') if failed
                       else _('Metafields, collections, pages and the main menu are in place.'),
            'next': {'type': 'ir.actions.act_window_close'}}}

    def _shopify_setup_step(self, adapter_call, kind, handle, definition):
        """Run one idempotent setup step; skip it if already done, record errors and go on."""
        Item = self.env['jewelry.shopify.setup.item']
        item = Item.search([('store_id', '=', self.id), ('kind', '=', kind), ('handle', '=', handle)], limit=1)
        if item.state == 'done':
            return item.shopify_gid
        try:
            gid = adapter_call(definition)
            values = {'state': 'done', 'shopify_gid': gid, 'last_error': False}
        except Exception as error:  # recorded on the item; the remaining steps still run
            gid, values = None, {'state': 'error', 'last_error': str(error)[:1000]}
        if item:
            item.write(values)
        else:
            Item.create(dict(values, store_id=self.id, kind=kind, handle=handle))
        return gid

    def _shopify_setup_storefront(self):
        self.ensure_one()
        adapter = self._get_adapter()
        definitions = self.env['jewelry.shopify.storefront']._definitions()
        for definition in definitions['metafields']:
            self._shopify_setup_step(adapter.ensure_metafield_definition, 'metafield', definition['key'], definition)
        links = {}
        for kind, call in (('collection', adapter.ensure_collection), ('page', adapter.ensure_page)):
            for definition in definitions[kind + 's']:
                gid = self._shopify_setup_step(call, kind, definition['handle'], definition)
                if gid:
                    links[(kind, definition['handle'])] = gid
        menu = definitions['menu']
        self._shopify_setup_step(lambda m: adapter.ensure_menu(m, links), 'menu', menu['handle'], menu)

    _sql_constraints = [('shop_domain_unique', 'unique(shop_domain)', 'This Shopify store is already configured.')]

    @api.constrains('shop_domain')
    def _check_shop_domain(self):
        for store in self:
            if not DOMAIN.match(store.shop_domain or ''):
                raise ValidationError(_('Enter only the store domain, like your-store.myshopify.com.'))

    # -- adapter -----------------------------------------------------------------------
    def _is_configured(self):
        self.ensure_one()
        store = self.sudo()  # credentials are system-only fields; read for the integration only
        return bool(store.active and store.access_token and store.location_gid)

    def _get_adapter(self):
        self.ensure_one()
        store = self.sudo()
        return ShopifyAdapter(store.shop_domain, store.access_token, store.api_version)

    def action_test_connection(self):
        self.ensure_one()
        try:
            info = self._get_adapter().test_connection()
        except ShopifyError as error:
            raise UserError(_('Connection failed: %s', error)) from None
        if not self.location_gid and info['locations']:
            self.location_gid = info['locations'][0][0]
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'type': 'success', 'title': _('Connected to %s', info['shop_name']),
            'message': ', '.join(name for _gid, name in info['locations'])}}

    @api.model
    def _default_store(self):
        return self.sudo().search([('active', '=', True), ('company_id', 'in', self.env.companies.ids)], limit=1)

    # -- sync ---------------------------------------------------------------------------
    def _push_pending_bindings(self, limit=50):
        for store in self:
            bindings = self.env['jewelry.shopify.binding'].sudo().search(
                [('store_id', '=', store.id), ('state', 'in', ('pending', 'error'))], limit=limit)
            adapter = store._get_adapter()
            for binding in bindings:
                binding._shopify_push(adapter)

    def _push_pending_fulfillments(self, limit=50):
        for store in self:
            pickings = self.env['stock.picking'].sudo().search([
                ('shopify_fulfillment_state', 'in', ('pending', 'error')),
                ('sale_id.shopify_store_id', '=', store.id)], limit=limit)
            adapter = store._get_adapter()
            for picking in pickings:
                try:
                    adapter.create_fulfillment(picking.sale_id.shopify_order_gid)
                    picking.shopify_fulfillment_state = 'done'
                except Exception as error:  # recorded and retried by the next cron run
                    picking.shopify_fulfillment_state = 'error'
                    picking.message_post(body=_('Shopify fulfilment failed: %s', str(error)[:300]))

    def _poll_orders(self):
        for store in self:
            started = fields.Datetime.now()
            for data in store._get_adapter().fetch_orders(store.last_order_poll):
                try:
                    with self.env.cr.savepoint():
                        store._shopify_import_order(data)
                except Exception:
                    _logger.exception('Shopify order %s could not be imported', data.get('name'))
            store.last_order_poll = started

    @api.model
    def _cron_sync(self):
        for store in self.sudo().search([('active', '=', True)]):
            if not store._is_configured():
                continue
            try:
                store._push_pending_bindings()
                store._push_pending_fulfillments()
                store._poll_orders()
            except ShopifyError as error:
                _logger.warning('Shopify sync for %s stopped: %s', store.shop_domain, error)

    @api.model
    def _trigger_sync(self):
        cron = self.env.ref('jewelry_shopify.ir_cron_shopify_sync', raise_if_not_found=False)
        if cron and self._default_store():
            cron.sudo()._trigger()

    # -- orders -------------------------------------------------------------------------
    def _shopify_partner(self, data):
        Partner = self.env['res.partner'].sudo()
        email = (data.get('email') or '').strip().lower()
        if email:
            partner = Partner.search([('email', '=ilike', email)], limit=1)
            if partner:
                return partner
        return Partner.create({'name': data.get('customer_name') or email or _('Shopify customer %s', data.get('name')),
                               'email': email or False, 'customer_rank': 1, 'company_id': self.company_id.id})

    def _shopify_match_product(self, line):
        Binding = self.env['jewelry.shopify.binding'].sudo()
        if line.get('variant_gid'):
            binding = Binding.search([('store_id', '=', self.id), ('variant_gid', '=', line['variant_gid'])], limit=1)
            if binding:
                return binding.product_id
        sku = line.get('sku')
        if sku:
            return self.env['product.product'].sudo().search(
                ['|', ('default_code', '=', sku), ('barcode', '=', sku)], limit=1)
        return self.env['product.product']

    def _shopify_import_order(self, data):
        """Create (once) or cancel the Odoo order for one normalized Shopify order."""
        self.ensure_one()
        SaleOrder = self.env['sale.order'].sudo()
        order = SaleOrder.search([('shopify_order_gid', '=', data['gid'])], limit=1)
        if data.get('cancelled'):
            if order and order.state != 'cancel':
                order._action_cancel()
                order.message_post(body=_('Cancelled on Shopify.'))
            return order
        if order:
            return order
        problems, lines = [], []
        for line in data.get('lines') or []:
            product = self._shopify_match_product(line)
            if not product:
                problems.append(_('Unknown Shopify item: %(title)s (SKU %(sku)s, qty %(qty)s)',
                                  title=line.get('title'), sku=line.get('sku') or '-', qty=line.get('quantity')))
                lines.append((0, 0, {'display_type': 'line_note', 'name': problems[-1]}))
                continue
            # Shopify's price is what the customer paid; taxes are reconciled in Phase 2 (GST).
            lines.append((0, 0, {'product_id': product.id, 'product_uom_qty': line.get('quantity') or 1,
                                 'price_unit': line.get('price') or 0.0, 'tax_id': [(5, 0, 0)]}))
        values = {'partner_id': self._shopify_partner(data).id, 'shopify_order_gid': data['gid'],
                  'shopify_store_id': self.id, 'client_order_ref': data.get('name'),
                  'origin': _('Shopify %s', data.get('name')), 'company_id': self.company_id.id,
                  'order_line': lines}
        if self.pricelist_id:
            values['pricelist_id'] = self.pricelist_id.id
        if self.team_id:
            values['team_id'] = self.team_id.id
            values['user_id'] = self.team_id.user_id.id
        order = SaleOrder.create(values)
        if any(not l.display_type for l in order.order_line):
            order.action_confirm()
            waiting = order.picking_ids.filtered(lambda p: p.state not in ('assigned', 'done', 'cancel'))
            if waiting:
                problems.append(_('Not enough free stock to reserve: %s',
                                  ', '.join(waiting.move_ids.product_id.mapped('display_name'))))
        if problems:
            order.shopify_needs_attention = True
            order.activity_schedule('mail.mail_activity_data_todo',
                summary=_('Shopify order %s needs attention', data.get('name')),
                note='<br/>'.join(problems), user_id=(self.responsible_id or self.env.user).id)
        return order
