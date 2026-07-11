# -*- coding: utf-8 -*-
import json
import logging
from odoo import http, fields, _
from odoo.http import request, content_disposition
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class StudioController(http.Controller):

    @http.route('/doc_studio/render_preview', type='json', auth='user')
    def render_preview(self, template_id=None, layout_json=None, theme_vals=None, record_id=None):
        """Compiles template layouts dynamically. Supports unsaved frontend states for live rendering."""
        # 1. Resolve template
        template = None
        doc_type = 'customer_invoice'
        if template_id:
            template = request.env['doc.template'].browse(template_id)
            if template.exists():
                doc_type = template.document_type

        # 2. Resolve theme
        theme = None
        if theme_vals:
            # Unsaved temporary theme
            theme = request.env['doc.theme'].new(theme_vals)
        elif template:
            theme = template.theme_id
            
        if not theme:
            theme = request.env['doc.theme'].search([], limit=1)
            if not theme:
                # Mock default theme
                theme = request.env['doc.theme'].new({
                    'name': 'Default',
                    'primary_color': '#1E40AF',
                    'secondary_color': '#6B7280',
                    'font_family': 'inter',
                })

        # 3. Resolve record to render
        model_name = self._get_model_for_doc_type(doc_type)
        record = None
        if record_id:
            record = request.env[model_name].browse(record_id)
        
        # If no record selected, find the latest one in the database
        if not record or not record.exists():
            record = request.env[model_name].search([], order='id desc', limit=1)
            
        # If database is completely empty for this model, create a mock record wrapper in memory
        if not record:
            record = self._get_mock_record(model_name)

        # 4. Parse layout
        try:
            layout = json.loads(layout_json) if layout_json else (json.loads(template.layout_json) if template else {})
        except Exception as e:
            _logger.error("Error parsing preview JSON: %s", e)
            layout = {}

        # 5. Compile HTML
        engine = request.env['doc.engine']
        html_body = engine.render_layout(layout, record, theme)
        
        theme_css = theme.get_computed_css()
        custom_css = template.custom_css if template else ''
        
        full_html = f"""
        <html>
            <head>
                <style>
                    body {{
                        margin: 0;
                        padding: 20px;
                        background-color: #F3F4F6;
                        display: flex;
                        justify-content: center;
                    }}
                    .studio-document-wrapper {{
                        background-color: white;
                        box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1), 0 4px 6px -2px rgba(0,0,0,0.05);
                        border-radius: 8px;
                        width: 100%;
                        max-width: 800px;
                        min-height: 1120px; /* Standard A4 ratio */
                        padding: 40px;
                        box-sizing: border-box;
                    }}
                    {theme_css}
                    {custom_css}
                </style>
            </head>
            <body>
                <div class="studio-document-wrapper">
                    <div class="studio-document">
                        {html_body}
                    </div>
                </div>
            </body>
        </html>
        """
        return {'success': True, 'html': full_html}

    @http.route('/doc_studio/export_package/<int:template_id>', type='http', auth='user')
    def export_package(self, template_id):
        """Downloads a portable JSON bundle of the template and theme."""
        template = request.env['doc.template'].browse(template_id)
        if not template.exists():
            raise UserError(_("Template not found."))
            
        package = template.export_template()
        filename = f"{template.name.lower().replace(' ', '_')}_package.json"
        
        return request.make_response(
            json.dumps(package, indent=4),
            headers=[
                ('Content-Type', 'application/json'),
                ('Content-Disposition', content_disposition(filename))
            ]
        )

    @http.route('/doc_studio/import_package', type='json', auth='user')
    def import_package(self, file_content):
        """Imports a package structure from JSON file content."""
        try:
            data = json.loads(file_content)
            template = request.env['doc.template'].import_template(data)
            return {
                'success': True,
                'template_id': template.id,
                'message': _("Template '%s' imported successfully.") % template.name
            }
        except Exception as e:
            return {
                'success': False,
                'message': str(e)
            }

    def _get_model_for_doc_type(self, doc_type):
        """Helper to get core model names for document types."""
        mapping = {
            'customer_invoice': 'account.move',
            'credit_note': 'account.move',
            'vendor_bill': 'account.move',
            'vendor_credit': 'account.move',
            'sale_order': 'sale.order',
            'purchase_order': 'purchase.order',
            'delivery_slip': 'stock.picking',
            'mrp_production': 'mrp.production',
            'hr_expense': 'hr.expense.sheet',
            'account_payment': 'account.payment',
            'hr_payslip': 'hr.payslip',
            'partner_statement': 'res.partner',
            'product_label': 'product.product',
        }
        return mapping.get(doc_type, 'res.partner')

    def _get_mock_record(self, model_name):
        """Generates mock in-memory Odoo record wrapper if database is empty."""
        class MockRecord:
            def __init__(self, model):
                self._name = model
                self.id = 1
                self.name = "INV/2026/07/0001" if model == 'account.move' else "SO001" if model == 'sale.order' else "PO001" if model == 'purchase.order' else "WH/OUT/0001"
                self.invoice_date = fields.Date.today()
                self.invoice_date_due = fields.Date.today()
                self.date_order = fields.Date.today()
                self.amount_untaxed = 1000.00
                self.amount_tax = 150.00
                self.amount_total = 1150.00
                self.amount_total_words = "One Thousand One Hundred and Fifty Dollars"
                
                # Setup sub-relations
                self.company_id = request.env.company
                self.currency_id = request.env.company.currency_id
                self.partner_id = request.env.user.partner_id
                self.invoice_user_id = request.env.user
                
                # Mock table lines
                self.invoice_line_ids = self._get_mock_lines(model)
                self.order_line = self._get_mock_lines(model)
                self.move_ids_without_package = self._get_mock_lines(model)
                self.move_raw_ids = self._get_mock_lines(model)
                
            def _get_mock_lines(self, model):
                class MockLine:
                    def __init__(self, index):
                        self.display_type = 'line_product'
                        self.name = f"Premium Design Services {index}" if model == 'account.move' else f"Commercial Product {index}"
                        self.quantity = 2.0
                        self.product_qty = 2.0
                        self.product_uom_qty = 2.0
                        self.quantity_done = 2.0
                        self.price_unit = 500.00
                        self.discount = 10.0 if index == 1 else 0.0
                        self.price_subtotal = 900.00 if index == 1 else 1000.00
                        
                        # Product
                        class MockProduct:
                            def __init__(self):
                                self.name = "Development Consultations"
                                self.default_code = "DEV-01"
                        self.product_id = MockProduct()
                return [MockLine(1), MockLine(2)]

        return MockRecord(model_name)
