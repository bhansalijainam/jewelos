import math

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    customer_budget = fields.Monetary(currency_field='company_currency')
    interested_product_ids = fields.Many2many(
        'product.product', 'jewelry_enquiry_product_rel', 'lead_id', 'product_id',
        string='Interested Jewelry', domain=[('jewelry_category', '!=', False)],
        help='Candidate pieces; select the final purchase on the native quotation.')
    next_followup_date = fields.Date('Next Follow-up Date', index=True)
    customer_preferences = fields.Text('Requirements / Preferences')

    @api.constrains('customer_budget')
    def _check_customer_budget(self):
        for lead in self:
            if not math.isfinite(lead.customer_budget) or lead.customer_budget < 0:
                raise ValidationError(_('Customer budget cannot be negative.'))
