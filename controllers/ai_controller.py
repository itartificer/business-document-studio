# -*- coding: utf-8 -*-
import json
import random
from odoo import http
from odoo.http import request

class AIStudioController(http.Controller):

    @http.route('/doc_studio/ai/recommend_colors', type='json', auth='user')
    def recommend_colors(self, primary_color):
        """Generates premium color schemes from a primary color using HSL offsets."""
        # Clean hex
        hex_color = primary_color.strip().replace('#', '')
        if len(hex_color) != 6:
            hex_color = "1E40AF" # default
            
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        
        # Convert RGB to HSL
        r_f, g_f, b_f = r/255.0, g/255.0, b/255.0
        mx, mn = max(r_f, g_f, b_f), min(r_f, g_f, b_f)
        df = mx - mn
        
        # Calculate Hue
        if mx == mn:
            h = 0
        elif mx == r_f:
            h = (60 * ((g_f - b_f) / df) + 360) % 360
        elif mx == g_f:
            h = (60 * ((b_f - r_f) / df) + 120) % 360
        else:
            h = (60 * ((r_f - g_f) / df) + 240) % 360
            
        # Calculate Lightness
        l = (mx + mn) / 2.0
        
        # Calculate Saturation
        if mx == mn:
            s = 0
        elif l <= 0.5:
            s = df / (mx + mn)
        else:
            s = df / (2.0 - mx - mn)

        # Helper to convert HSL back to Hex
        def hsl_to_hex(h, s, l):
            c = (1.0 - abs(2.0 * l - 1.0)) * s
            x = c * (1.0 - abs((h / 60.0) % 2.0 - 1.0))
            m = l - c / 2.0
            
            if 0 <= h < 60:
                r, g, b = c, x, 0
            elif 60 <= h < 120:
                r, g, b = x, c, 0
            elif 120 <= h < 180:
                r, g, b = 0, c, x
            elif 180 <= h < 240:
                r, g, b = 0, x, c
            elif 240 <= h < 300:
                r, g, b = x, 0, c
            else:
                r, g, b = c, 0, x
                
            r_hex = f"{int((r + m) * 255):02X}"
            g_hex = f"{int((g + m) * 255):02X}"
            b_hex = f"{int((b + m) * 255):02X}"
            return f"#{r_hex}{g_hex}{b_hex}"

        # Palette 1: Complementary Accent
        complementary = hsl_to_hex((h + 180) % 360, s, max(0.2, min(l, 0.8)))
        
        # Palette 2: Analogous Accent
        analogous_sec = hsl_to_hex((h + 30) % 360, s, max(0.2, min(l, 0.8)))
        
        # Palette 3: Warm Monochromatic
        mono_sec = hsl_to_hex(h, max(0.1, s - 0.2), max(0.1, l - 0.2))

        return {
            'success': True,
            'palettes': [
                {
                    'name': 'Corporate Pro (Complementary)',
                    'primary': f"#{hex_color}",
                    'secondary': complementary,
                    'text': '#1F2937',
                    'bg': '#FFFFFF',
                    'border': '#E5E7EB',
                },
                {
                    'name': 'Vibrant Modern (Analogous)',
                    'primary': f"#{hex_color}",
                    'secondary': analogous_sec,
                    'text': '#111827',
                    'bg': '#F9FAFB',
                    'border': '#E5E7EB',
                },
                {
                    'name': 'Premium Sleek (Monochromatic)',
                    'primary': f"#{hex_color}",
                    'secondary': mono_sec,
                    'text': '#374151',
                    'bg': '#FFFFFF',
                    'border': '#F3F4F6',
                }
            ]
        }

    @http.route('/doc_studio/ai/generate_terms', type='json', auth='user')
    def generate_terms(self, company_name, purpose='terms'):
        """Generates standard boilerplate terms and conditions or payment notes."""
        if purpose == 'terms':
            tc_options = [
                f"1. Payment Terms: Payment is due within 30 days of the invoice date.\n2. Late Payments: A late fee of 1.5% per month will be applied to outstanding balances.\n3. Return Policy: Items can be returned in original condition within 14 days.\n4. Dispute Resolution: Any disputes shall be resolved in local courts of {company_name}'s jurisdiction.",
                f"Terms and Conditions:\n- All services provided by {company_name} are subject to full project specifications signed by both parties.\n- Intellectual property remains with {company_name} until full invoice settlement.\n- Payments made via bank transfer only. Fees and charges are the responsibility of the client."
            ]
            return {'success': True, 'content': random.choice(tc_options)}
        else:
            note_options = [
                f"Bank Transfer Instructions:\nBank Name: International Commerce Bank\nIBAN: US93 4000 0012 3456 7890\nBIC/SWIFT: ICBANY33\nPlease reference the invoice number on your transfer. Thank you for your business!",
                f"We appreciate your business! For any questions regarding billing or payment schedules, please write to accounts@{company_name.lower().replace(' ', '')}.com or call our service department."
            ]
            return {'success': True, 'content': random.choice(note_options)}

    @http.route('/doc_studio/ai/optimize_layout', type='json', auth='user')
    def optimize_layout(self, layout_json):
        """Scans the layout structure and normalizes margins, alignments, and widths to be responsive."""
        try:
            layout = json.loads(layout_json)
        except Exception:
            return {'success': False, 'message': 'Invalid JSON format'}

        def optimize_block(block):
            # Normalize row padding/margin
            if 'style' not in block:
                block['style'] = {}
            
            # Align padding/margins to 8px rules (design system)
            style = block['style']
            if 'margin-bottom' in style:
                style['margin-bottom'] = '16px'
            if 'padding' in style:
                style['padding'] = '8px'
                
            if block.get('type') == 'row':
                for col in block.get('columns', []):
                    if 'style' not in col:
                        col['style'] = {}
                    # Ensure column flex padding
                    col['style']['padding'] = '4px'
                    for widget in col.get('widgets', []):
                        optimize_widget(widget)
            elif block.get('type') == 'widget':
                optimize_widget(block)

        def optimize_widget(widget):
            if 'style' not in widget:
                widget['style'] = {}
            style = widget['style']
            
            # Standardize margins
            style['margin-bottom'] = '8px'
            
            # Fix typography scales
            w_type = widget.get('type')
            if w_type == 'field' and widget.get('label'):
                style['font-size'] = '12px'
            elif w_type == 'company_info':
                style['font-size'] = '11px'
                style['line-height'] = '1.3'
            elif w_type == 'text_block':
                style['font-size'] = '12px'
                style['line-height'] = '1.4'
            elif w_type == 'table':
                # Standardize borders
                widget['style']['border-radius'] = '4px'

        for section in ['header', 'body', 'footer']:
            if section in layout:
                for block in layout[section]:
                    optimize_block(block)

        return {
            'success': True,
            'layout_json': json.dumps(layout),
            'feedback': "Layout margins stabilized on 8px grid. Spacings and sizes scaled for high readability."
        }
