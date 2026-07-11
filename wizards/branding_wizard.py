# -*- coding: utf-8 -*-
import json
from odoo import models, fields, api, _

class DocBrandingWizard(models.TransientModel):
    _name = 'doc.branding.wizard'
    _description = 'One-Click Branding Wizard'

    company_name = fields.Char(string='Company Name', required=True)
    logo = fields.Binary(string='Company Logo')
    primary_color = fields.Char(string='Primary Brand Color', default='#1E40AF', required=True,
                                help="Primary color for titles, borders, and main elements.")
    secondary_color = fields.Char(string='Secondary Brand Color', default='#6B7280', required=True,
                                  help="Secondary accent color.")
    
    industry = fields.Selection([
        ('corporate', 'Corporate Classic'),
        ('luxury', 'Luxury & Elegant'),
        ('minimal', 'Modern Minimalist'),
        ('creative', 'Creative & Vibrant'),
        ('tech', 'Tech & Clean'),
    ], string='Design Vibe', default='corporate', required=True)

    address = fields.Text(string='Address')
    phone = fields.Char(string='Phone')
    email = fields.Char(string='Email')
    website = fields.Char(string='Website')
    vat = fields.Char(string='VAT / Tax ID')
    bank_details = fields.Text(string='Bank Details')
    signature_label = fields.Char(string='Signature Label', default='Authorized Representative')

    @api.model
    def default_get(self, fields_list):
        res = super(DocBrandingWizard, self).default_get(fields_list)
        company = self.env.company
        if company:
            res.update({
                'company_name': company.name,
                'logo': company.logo,
                'address': f"{company.street or ''}\n{company.street2 or ''}\n{company.city or ''} {company.state_id.name or ''} {company.zip or ''}\n{company.country_id.name or ''}".strip(),
                'phone': company.phone,
                'email': company.email,
                'website': company.website,
                'vat': company.vat,
            })
        return res

    def action_generate_branding(self):
        """Generates theme, template, and updates company settings."""
        self.ensure_one()
        company = self.env.company
        
        # 1. Update company settings
        company_vals = {
            'name': self.company_name,
            'phone': self.phone,
            'email': self.email,
            'website': self.website,
            'vat': self.vat,
        }
        if self.logo:
            company_vals['logo'] = self.logo
        company.write(company_vals)

        # 2. Map industry to theme properties
        font_map = {
            'corporate': 'inter',
            'luxury': 'playfair',
            'minimal': 'outfit',
            'creative': 'montserrat',
            'tech': 'roboto',
        }
        
        spacing_map = {
            'corporate': 'normal',
            'luxury': 'relaxed',
            'minimal': 'relaxed',
            'creative': 'normal',
            'tech': 'compact',
        }
        
        table_style_map = {
            'corporate': 'clean',
            'luxury': 'borderless',
            'minimal': 'borderless',
            'creative': 'classic',
            'tech': 'clean',
        }

        # 3. Create theme
        theme_vals = {
            'name': f"{self.company_name} {dict(self._fields['industry'].selection).get(self.industry)} Theme",
            'font_family': font_map.get(self.industry, 'inter'),
            'primary_color': self.primary_color,
            'secondary_color': self.secondary_color,
            'spacing': spacing_map.get(self.industry, 'normal'),
            'table_style': table_style_map.get(self.industry, 'clean'),
            'table_zebra': True if self.industry in ('corporate', 'creative', 'tech') else False,
            'table_header_bg': self.primary_color if self.industry in ('corporate', 'tech') else '#F3F4F6',
        }
        theme = self.env['doc.theme'].create(theme_vals)

        # 4. Construct layout JSON
        layout = self._get_default_layout_json()
        
        # 5. Create active document template
        template_vals = {
            'name': f"{self.company_name} Custom Invoice Template",
            'document_type': 'customer_invoice',
            'theme_id': theme.id,
            'layout_json': json.dumps(layout),
            'is_active': True,
        }
        
        # Deactivate previous active templates for customer_invoice
        self.env['doc.template'].search([
            ('document_type', '=', 'customer_invoice'),
            ('is_active', '=', True)
        ]).write({'is_active': False})
        
        template = self.env['doc.template'].create(template_vals)

        # Return action to open the template form view
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'doc.template',
            'view_mode': 'form',
            'res_id': template.id,
            'target': 'current',
        }

    def _get_default_layout_json(self):
        """Generates standard clean template structure."""
        return {
            'header': [
                {
                    'type': 'row',
                    'columns': [
                        {
                            'width': '6',
                            'widgets': [
                                {'type': 'company_logo', 'align': 'left', 'height': '60px'}
                            ]
                        },
                        {
                            'width': '6',
                            'widgets': [
                                {'type': 'company_info', 'align': 'right'}
                            ]
                        }
                    ]
                },
                {'type': 'widget', 'type': 'divider'}
            ],
            'body': [
                {
                    'type': 'row',
                    'style': {'margin-top': '20px'},
                    'columns': [
                        {
                            'width': '6',
                            'widgets': [
                                {'type': 'partner_info', 'label': 'Invoice Recipient', 'align': 'left'}
                            ]
                        },
                        {
                            'width': '6',
                            'widgets': [
                                {'type': 'field', 'label': 'Invoice #', 'field_path': 'name', 'align': 'right', 'style': {'font-size': '16px', 'font-weight': 'bold'}},
                                {'type': 'field', 'label': 'Date', 'field_path': 'invoice_date', 'align': 'right'},
                                {'type': 'field', 'label': 'Due Date', 'field_path': 'invoice_date_due', 'align': 'right', 'condition': 'invoice_date_due'},
                                {'type': 'field', 'label': 'Salesperson', 'field_path': 'invoice_user_id.name', 'align': 'right', 'condition': 'invoice_user_id'}
                            ]
                        }
                    ]
                },
                {'type': 'widget', 'type': 'spacer', 'height': '20px'},
                {
                    'type': 'widget',
                    'type': 'table',
                    'columns': [
                        {'name': 'Description', 'path': 'name'},
                        {'name': 'Quantity', 'path': 'quantity', 'align': 'right'},
                        {'name': 'Unit Price', 'path': 'price_unit', 'align': 'right'},
                        {'name': 'Disc. %', 'path': 'discount', 'align': 'right', 'condition': 'discount_exists'},
                        {'name': 'Amount', 'path': 'price_subtotal', 'align': 'right'}
                    ]
                },
                {'type': 'widget', 'type': 'tax_summary'},
                {'type': 'widget', 'type': 'spacer', 'height': '15px'},
                {
                    'type': 'row',
                    'columns': [
                        {
                            'width': '7',
                            'widgets': [
                                {'type': 'text_block', 'content': f'<strong>Payment Info:</strong><br/>{self.bank_details or "Please transfer amount to official company account."}'}
                            ]
                        },
                        {
                            'width': '5',
                            'widgets': [
                                {'type': 'signature', 'label': self.signature_label, 'align': 'center'}
                            ]
                        }
                    ]
                }
            ],
            'footer': [
                {'type': 'widget', 'type': 'divider'},
                {
                    'type': 'row',
                    'columns': [
                        {
                            'width': '12',
                            'widgets': [
                                {'type': 'text_block', 'content': f'{self.company_name} &bull; {self.website or ""} &bull; Phone: {self.phone or ""}', 'align': 'center', 'style': {'font-size': '10px', 'color': '#777'}}
                            ]
                        }
                    ]
                }
            ]
        }
Model = DocBrandingWizard
