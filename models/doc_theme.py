# -*- coding: utf-8 -*-
import json
from odoo import models, fields, api

class DocTheme(models.Model):
    _name = 'doc.theme'
    _description = 'Business Document Studio Theme'

    name = fields.Char(string='Theme Name', required=True)
    font_family = fields.Selection([
        ('inter', 'Inter (Modern Sans)'),
        ('roboto', 'Roboto (Clean Sans)'),
        ('montserrat', 'Montserrat (Geometric Sans)'),
        ('outfit', 'Outfit (Premium Rounded)'),
        ('playfair', 'Playfair Display (Elegant Serif)'),
        ('courier', 'Courier Prime (Technical Monospace)'),
    ], string='Font Family', default='inter', required=True)

    primary_color = fields.Char(string='Primary Color', default='#1E40AF', required=True)
    secondary_color = fields.Char(string='Secondary Color', default='#6B7280', required=True)
    text_color = fields.Char(string='Text Color', default='#1F2937', required=True)
    bg_color = fields.Char(string='Background Color', default='#FFFFFF', required=True)
    border_color = fields.Char(string='Border Color', default='#E5E7EB', required=True)

    spacing = fields.Selection([
        ('compact', 'Compact (Tight Spacing)'),
        ('normal', 'Normal (Standard)'),
        ('relaxed', 'Relaxed (Breathable)'),
    ], string='Spacing Style', default='normal', required=True)

    border_style = fields.Selection([
        ('none', 'None'),
        ('solid', 'Solid'),
        ('dotted', 'Dotted'),
        ('dashed', 'Dashed'),
    ], string='Border Style', default='solid', required=True)

    header_style = fields.Selection([
        ('clean', 'Clean Grid'),
        ('banner', 'Hero Banner'),
        ('minimal', 'Minimalist'),
    ], string='Header Style', default='clean', required=True)

    footer_style = fields.Selection([
        ('basic', 'Basic Bottom Row'),
        ('multi_column', 'Multi-Column Directory'),
        ('compact', 'Compact Single Line'),
    ], string='Footer Style', default='basic', required=True)

    table_style = fields.Selection([
        ('clean', 'Clean Outline'),
        ('borderless', 'Borderless Modern'),
        ('classic', 'Classic Grid'),
    ], string='Table Style', default='clean', required=True)

    table_header_bg = fields.Char(string='Table Header Background', default='#F3F4F6', required=True)
    table_zebra = fields.Boolean(string='Zebra Striping', default=True)
    custom_css = fields.Text(string='Custom CSS Rules')

    def get_computed_css(self):
        """Generates dynamic CSS rules based on theme configuration fields."""
        self.ensure_one()
        font_map = {
            'inter': "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
            'roboto': "'Roboto', 'Helvetica Neue', Arial, sans-serif",
            'montserrat': "'Montserrat', sans-serif",
            'outfit': "'Outfit', sans-serif",
            'playfair': "'Playfair Display', Georgia, serif",
            'courier': "'Courier Prime', Courier, monospace",
        }
        
        spacing_map = {
            'compact': '4px',
            'normal': '8px',
            'relaxed': '16px',
        }
        
        computed = f"""
        :root {{
            --doc-font-family: {font_map.get(self.font_family, 'sans-serif')};
            --doc-primary-color: {self.primary_color};
            --doc-secondary-color: {self.secondary_color};
            --doc-text-color: {self.text_color};
            --doc-bg-color: {self.bg_color};
            --doc-border-color: {self.border_color};
            --doc-spacing: {spacing_map.get(self.spacing, '8px')};
            --doc-border-style: {self.border_style};
            --doc-table-header-bg: {self.table_header_bg};
        }}
        
        .studio-document {{
            font-family: var(--doc-font-family) !important;
            color: var(--doc-text-color) !important;
            background-color: var(--doc-bg-color) !important;
        }}
        
        .studio-primary-text {{ color: var(--doc-primary-color) !important; }}
        .studio-secondary-text {{ color: var(--doc-secondary-color) !important; }}
        .studio-primary-bg {{ background-color: var(--doc-primary-color) !important; color: #FFFFFF !important; }}
        .studio-secondary-bg {{ background-color: var(--doc-secondary-color) !important; color: #FFFFFF !important; }}
        
        .studio-table th {{
            background-color: var(--doc-table-header-bg) !important;
            padding: var(--doc-spacing) !important;
            border-bottom: 2px {self.border_style} var(--doc-border-color) !important;
        }}
        
        .studio-table td {{
            padding: var(--doc-spacing) !important;
            border-bottom: 1px {self.border_style} var(--doc-border-color) !important;
        }}
        """
        if self.table_zebra:
            computed += """
            .studio-table tr:nth-child(even) td {
                background-color: rgba(0,0,0,0.02) !important;
            }
            """
        
        if self.custom_css:
            computed += f"\n/* Custom User Rules */\n{self.custom_css}"
            
        return computed

    def export_to_json(self):
        """Exports the theme to a JSON dictionary."""
        self.ensure_one()
        return {
            'name': self.name,
            'font_family': self.font_family,
            'primary_color': self.primary_color,
            'secondary_color': self.secondary_color,
            'text_color': self.text_color,
            'bg_color': self.bg_color,
            'border_color': self.border_color,
            'spacing': self.spacing,
            'border_style': self.border_style,
            'header_style': self.header_style,
            'footer_style': self.footer_style,
            'table_style': self.table_style,
            'table_header_bg': self.table_header_bg,
            'table_zebra': self.table_zebra,
            'custom_css': self.custom_css or '',
        }

    @api.model
    def import_from_json(self, data):
        """Imports or updates a theme from JSON data."""
        if not data.get('name'):
            return None
        existing = self.search([('name', '=', data['name'])], limit=1)
        vals = {
            'font_family': data.get('font_family', 'inter'),
            'primary_color': data.get('primary_color', '#1E40AF'),
            'secondary_color': data.get('secondary_color', '#6B7280'),
            'text_color': data.get('text_color', '#1F2937'),
            'bg_color': data.get('bg_color', '#FFFFFF'),
            'border_color': data.get('border_color', '#E5E7EB'),
            'spacing': data.get('spacing', 'normal'),
            'border_style': data.get('border_style', 'solid'),
            'header_style': data.get('header_style', 'clean'),
            'footer_style': data.get('footer_style', 'basic'),
            'table_style': data.get('table_style', 'clean'),
            'table_header_bg': data.get('table_header_bg', '#F3F4F6'),
            'table_zebra': data.get('table_zebra', True),
            'custom_css': data.get('custom_css', ''),
        }
        if existing:
            existing.write(vals)
            return existing
        else:
            vals['name'] = data['name']
            return self.create(vals)
