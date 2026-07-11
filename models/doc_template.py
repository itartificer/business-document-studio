# -*- coding: utf-8 -*-
import json
import logging
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from markupsafe import Markup

_logger = logging.getLogger(__name__)

class DocTemplate(models.Model):
    _name = 'doc.template'
    _description = 'Business Document Studio Template'

    name = fields.Char(string='Template Name', required=True)
    document_type = fields.Selection([
        ('customer_invoice', 'Customer Invoice'),
        ('credit_note', 'Credit Note'),
        ('vendor_bill', 'Vendor Bill / Supplier Invoice'),
        ('vendor_credit', 'Vendor Credit / Refund'),
        ('sale_order', 'Sales Quotation & Order'),
        ('purchase_order', 'Purchase Order / RFQ'),
        ('delivery_slip', 'Delivery Slip / Picking'),
        ('mrp_production', 'Manufacturing Order'),
        ('hr_expense', 'Expense Report'),
        ('account_payment', 'Payment Receipt'),
        ('hr_payslip', 'Payslip'),
        ('partner_statement', 'Customer/Vendor Statement'),
        ('product_label', 'Product Label'),
        ('custom_report', 'Custom Developer Report'),
    ], string='Document Type', required=True, default='customer_invoice')

    theme_id = fields.Many2one('doc.theme', string='Theme', required=True)
    layout_json = fields.Text(string='Layout Config (JSON)', default='{}', required=True)
    custom_css = fields.Text(string='Custom Template CSS')
    is_active = fields.Boolean(string='Active Template', default=False,
                               help='Set this as the active rendering layout for this document type.')
    paperformat_id = fields.Many2one('report.paperformat', string='Paper Format')

    @api.constrains('is_active', 'document_type')
    def _check_single_active_per_type(self):
        """Ensures that only one template can be active per document type."""
        for record in self:
            if record.is_active:
                duplicates = self.search([
                    ('document_type', '=', record.document_type),
                    ('is_active', '=', True),
                    ('id', '!=', record.id)
                ])
                if duplicates:
                    raise ValidationError(_("Only one template can be active at a time for '%s'. Please deactivate '%s' first.") % (
                        dict(self._fields['document_type'].selection).get(record.document_type),
                        duplicates[0].name
                    ))

    def action_activate(self):
        """Activates this template and deactivates all other templates of the same document type."""
        self.ensure_one()
        self.search([
            ('document_type', '=', self.document_type),
            ('id', '!=', self.id)
        ]).write({'is_active': False})
        self.write({'is_active': True})
        return True

    def action_duplicate(self):
        """Duplicates the template, resetting is_active to False."""
        self.ensure_one()
        default = {
            'name': _("%s (Copy)") % self.name,
            'is_active': False,
        }
        new_template = self.copy(default)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'doc.template',
            'view_mode': 'form',
            'res_id': new_template.id,
            'target': 'current',
        }

    def compile_html(self, record):
        """Compiles the template JSON layout into an HTML document using the record's values."""
        self.ensure_one()
        engine = self.env['doc.engine']
        try:
            layout = json.loads(self.layout_json or '{}')
        except Exception as e:
            _logger.error("Failed to parse JSON for template %s: %s", self.name, e)
            layout = {}

        html_body = engine.render_layout(layout, record, self.theme_id)
        
        # Load theme styles and custom rules
        theme_css = self.theme_id.get_computed_css()
        custom_css = self.custom_css or ''
        
        full_html = f"""
        <div class="studio-document-wrapper">
            <style>
                {theme_css}
                {custom_css}
            </style>
            <div class="studio-document">
                {html_body}
            </div>
        </div>
        """
        return Markup(full_html)

    def export_template(self):
        """Packages the template and its theme into a JSON-serializable dictionary."""
        self.ensure_one()
        return {
            'template': {
                'name': self.name,
                'document_type': self.document_type,
                'layout_json': self.layout_json,
                'custom_css': self.custom_css or '',
            },
            'theme': self.theme_id.export_to_json()
        }

    @api.model
    def import_template(self, export_data):
        """Imports a template package (template + theme) into the system."""
        theme_data = export_data.get('theme')
        template_data = export_data.get('template')
        
        if not theme_data or not template_data:
            raise ValidationError(_("Invalid import package structure. Missing theme or template data."))
            
        theme = self.env['doc.theme'].import_from_json(theme_data)
        
        vals = {
            'name': template_data.get('name'),
            'document_type': template_data.get('document_type'),
            'layout_json': template_data.get('layout_json', '{}'),
            'custom_css': template_data.get('custom_css', ''),
            'theme_id': theme.id,
            'is_active': False
        }
        
        return self.create(vals)
