from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_round

STATUS = [('received', 'Received'), ('at_karigar', 'At karigar'), ('ready', 'Ready'), ('delivered', 'Delivered')]
MANAGER_GROUPS = ('sales_team.group_sale_manager', 'stock.group_stock_manager')


class ResCompany(models.Model):
    _inherit = 'res.company'

    repair_weight_tolerance_g = fields.Float(
        'Repair weight tolerance (g)', digits=(12, 3), default=0.0,
        help='A repaired piece whose weight out differs from its weight in by more than this needs '
             'a manager note. 0 warns on any difference.')


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    repair_weight_tolerance_g = fields.Float(
        related='company_id.repair_weight_tolerance_g', readonly=False, digits=(12, 3))


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_karigar = fields.Boolean('Karigar', help='Artisan who takes repairs and job work.')


class RepairOrder(models.Model):
    _inherit = 'repair.order'

    jewelry_status = fields.Selection(STATUS, string='Repair status', default='received',
                                      required=True, tracking=True, copy=False)
    issue_description = fields.Text('Problem described by the customer')
    photo_ids = fields.Many2many('ir.attachment', string='Photos at intake')
    weight_in_g = fields.Float('Weight in (g)', digits=(12, 3), tracking=True)
    weight_out_g = fields.Float('Weight out (g)', digits=(12, 3), tracking=True, copy=False)
    weight_difference_g = fields.Float('Weight difference (g)', digits=(12, 3),
                                       compute='_compute_weight_difference', store=True)
    weight_warning = fields.Boolean('Weight changed beyond tolerance', readonly=True, copy=False)
    weight_note = fields.Text('Manager note on weight change', copy=False)
    karigar_id = fields.Many2one('res.partner', 'Karigar', domain=[('is_karigar', '=', True)], tracking=True)
    estimate_amount = fields.Monetary('Estimate', currency_field='company_currency_id')
    company_currency_id = fields.Many2one(related='company_id.currency_id', string='Company currency')
    invoice_id = fields.Many2one('account.move', 'Invoice', readonly=True, copy=False)
    delivery_override = fields.Boolean(
        'Deliver without invoice', copy=False, groups='sales_team.group_sale_manager,stock.group_stock_manager',
        help='Manager approval to hand the piece back before it is invoiced.')

    @api.depends('weight_in_g', 'weight_out_g')
    def _compute_weight_difference(self):
        for repair in self:
            repair.weight_difference_g = float_round(
                (repair.weight_out_g - repair.weight_in_g) if repair.weight_out_g else 0.0, precision_digits=3)

    def _is_counter_manager(self):
        return any(self.env.user.has_group(group) for group in MANAGER_GROUPS)

    def _log_status(self, label, detail=''):
        for repair in self:
            repair.message_post(body=_('%(step)s%(detail)s', step=label, detail=f' — {detail}' if detail else ''))

    def action_send_to_karigar(self):
        for repair in self:
            if repair.jewelry_status != 'received':
                raise UserError(_('Only a received repair can be sent to a karigar.'))
            if not repair.karigar_id:
                raise UserError(_('Choose the karigar before sending the piece out.'))
            if not repair.weight_in_g:
                raise UserError(_('Record the weight in before sending the piece out.'))
            repair.action_repair_start()
            repair.jewelry_status = 'at_karigar'
            repair._log_status(_('Sent to karigar'), repair.karigar_id.display_name)
        return True

    def action_back_from_karigar(self):
        tolerance = self.env.company.repair_weight_tolerance_g
        for repair in self:
            if repair.jewelry_status != 'at_karigar':
                raise UserError(_('Only a repair at the karigar can come back.'))
            if not repair.weight_out_g:
                raise UserError(_('Weigh the piece and record the weight out.'))
            difference = repair.weight_difference_g
            over = float_compare(abs(difference), tolerance, precision_digits=3) > 0
            if over:
                if not repair.weight_note:
                    raise UserError(_(
                        'Weight changed by %(diff)s g (in %(win)s g, out %(wout)s g), beyond the %(tol)s g tolerance. '
                        'A manager must add a note explaining the change before accepting the piece.',
                        diff=f'{difference:+.3f}', win=f'{repair.weight_in_g:.3f}',
                        wout=f'{repair.weight_out_g:.3f}', tol=f'{tolerance:.3f}'))
                if not repair._is_counter_manager():
                    raise UserError(_('Only a manager can accept a piece whose weight changed beyond tolerance.'))
            repair.with_context(jewelry_weight_checked=True).action_repair_end()
            repair.write({'jewelry_status': 'ready', 'weight_warning': over})
            detail = _('weight %(out)s g (%(diff)s g)', out=f'{repair.weight_out_g:.3f}', diff=f'{difference:+.3f}')
            if over:
                detail += _('; accepted by %(user)s: %(note)s', user=self.env.user.name, note=repair.weight_note)
            repair._log_status(_('Ready for the customer'), detail)
        return True

    def action_repair_end(self):
        # The native "End Repair" must not skip the karigar weight check.
        if not self.env.context.get('jewelry_weight_checked') and any(
                repair.jewelry_status == 'at_karigar' for repair in self):
            raise UserError(_('Use "Back from karigar" so the returned weight is checked.'))
        return super().action_repair_end()

    def _repair_service_product(self):
        product = self.env.ref('jewelry_repair.product_repair_service', raise_if_not_found=False)
        if not product:
            raise UserError(_('The jewellery repair service product is missing; update the Jewelry Repairs module.'))
        return product

    def action_create_invoice(self):
        """Invoice the estimate from the repair: native quotation → confirmed order → posted invoice."""
        for repair in self:
            if repair.invoice_id:
                raise UserError(_('This repair is already invoiced.'))
            if not repair.estimate_amount:
                raise UserError(_('Enter the estimate before invoicing.'))
            if not repair.sale_order_id:
                repair.action_create_sale_order()
            order = repair.sale_order_id
            self.env['sale.order.line'].create({
                'order_id': order.id, 'product_id': repair._repair_service_product().id,
                'name': _('Jewellery repair %(ref)s: %(issue)s', ref=repair.name, issue=repair.issue_description or ''),
                'product_uom_qty': 1, 'price_unit': repair.estimate_amount})
            order.action_confirm()
            invoice = order._create_invoices()
            invoice.action_post()
            repair.invoice_id = invoice
            repair._log_status(_('Invoiced'), invoice.name)
        return True

    def action_deliver(self):
        for repair in self:
            if repair.jewelry_status != 'ready':
                raise UserError(_('Only a repair that is ready can be delivered.'))
            invoiced = repair.invoice_id.state == 'posted'
            if not invoiced and not repair.sudo().delivery_override:
                raise UserError(_('Invoice the repair before handing the piece back, or ask a manager to approve delivery without an invoice.'))
            repair.jewelry_status = 'delivered'
            repair._log_status(_('Delivered'), '' if invoiced else _('without invoice, manager approved'))
        return True
