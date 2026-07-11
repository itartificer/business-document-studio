# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api

_logger = logging.getLogger(__name__)

class DocEngine(models.AbstractModel):
    _name = 'doc.engine'
    _description = 'Document Layout Compiler Engine'

    def render_layout(self, layout, record, theme):
        """Compiles a layout JSON structure into an HTML string based on an Odoo record."""
        if not layout:
            return "<div class='alert alert-warning'>Empty Layout Configuration</div>"

        # The layout is typically composed of three primary blocks: Header, Body, and Footer
        header_html = self._render_section(layout.get('header', []), record, 'header', theme)
        body_html = self._render_section(layout.get('body', []), record, 'body', theme)
        footer_html = self._render_section(layout.get('footer', []), record, 'footer', theme)

        # Standard layout templates that wkhtmltopdf hooks into for page formatting
        return f"""
        <div class="header" style="width: 100%;">
            {header_html}
        </div>
        <div class="article" data-oe-model="{record._name}" data-oe-id="{record.id}" style="width: 100%;">
            {body_html}
        </div>
        <div class="footer" style="width: 100%;">
            {footer_html}
        </div>
        """

    def _render_section(self, blocks, record, section_name, theme):
        """Compiles a list of structural layout blocks (rows, grids) in a section."""
        html = []
        for block in blocks:
            # Check visibility condition
            if not self._check_condition(block.get('condition'), record):
                continue
                
            block_type = block.get('type', 'row')
            style_str = self._build_style_string(block.get('style', {}))
            
            if block_type == 'row':
                columns = block.get('columns', [])
                col_htmls = []
                for col in columns:
                    if not self._check_condition(col.get('condition'), record):
                        continue
                    width = col.get('width', '12') # standard 12-col bootstrap grid
                    col_style = self._build_style_string(col.get('style', {}))
                    widgets_html = self._render_widgets(col.get('widgets', []), record, theme)
                    
                    # Convert bootstrap columns to flex width percentages for robust wkhtmltopdf printing
                    flex_basis = int(width) * 8.333
                    col_htmls.append(f"""
                    <div style="flex: 0 0 {flex_basis}%; max-width: {flex_basis}%; padding: 4px; box-sizing: border-box; {col_style}">
                        {widgets_html}
                    </div>
                    """)
                
                joined_cols = "".join(col_htmls)
                html.append(f"""
                <div style="display: flex; flex-wrap: wrap; margin-right: -4px; margin-left: -4px; width: 100%; {style_str}">
                    {joined_cols}
                </div>
                """)
            elif block_type == 'widget':
                # Leaf level widget rendered directly in a block
                html.append(self._render_widget(block, record, theme))
        return "".join(html)

    def _render_widgets(self, widgets, record, theme):
        """Renders a series of widgets sequentially inside a column container."""
        html = []
        for widget in widgets:
            if self._check_condition(widget.get('condition'), record):
                html.append(self._render_widget(widget, record, theme))
        return "".join(html)

    def _render_widget(self, widget, record, theme):
        """Renders a single specific widget type."""
        w_type = widget.get('type')
        style = widget.get('style', {})
        style_str = self._build_style_string(style)
        align = widget.get('align', 'left')
        align_style = f"text-align: {align};"

        if w_type == 'company_logo':
            logo_url = f"/web/image?model=res.company&id={record.company_id.id}&field=logo"
            height = widget.get('height', '60px')
            return f"""
            <div style="{align_style} {style_str}">
                <img src="{logo_url}" style="max-height: {height}; width: auto;" alt="Logo"/>
            </div>
            """

        elif w_type == 'company_info':
            company = record.company_id
            addr_parts = [
                company.name,
                company.street or '',
                company.street2 or '',
                f"{company.city or ''} {company.state_id.name or ''} {company.zip or ''}".strip(),
                company.country_id.name or '',
                f"Phone: {company.phone}" if company.phone else '',
                f"Email: {company.email}" if company.email else '',
                f"VAT: {company.vat}" if company.vat else '',
            ]
            clean_addr = "<br/>".join([p for p in addr_parts if p])
            return f"<div style='font-size: 12px; line-height: 1.4; {align_style} {style_str}'>{clean_addr}</div>"

        elif w_type == 'partner_info':
            # Resolves dynamic partner depending on report type
            partner = self._detect_partner(record)
            if not partner:
                return "<div class='text-muted' style='font-size: 11px;'>[No Partner Info Available]</div>"
            
            # Determine label (e.g. Shipping Address vs Billing Address)
            label = widget.get('label', 'Billing Address')
            addr_parts = [
                partner.name,
                partner.street or '',
                partner.street2 or '',
                f"{partner.city or ''} {partner.state_id.name or ''} {partner.zip or ''}".strip(),
                partner.country_id.name or '',
                f"Phone: {partner.phone}" if partner.phone else '',
                f"Email: {partner.email}" if partner.email else '',
                f"VAT: {partner.vat}" if partner.vat else '',
            ]
            clean_addr = "<br/>".join([p for p in addr_parts if p])
            return f"""
            <div style="font-size: 12px; line-height: 1.4; {align_style} {style_str}">
                <strong class="studio-primary-text" style="font-size: 13px;">{label}</strong><br/>
                {clean_addr}
            </div>
            """

        elif w_type == 'field':
            label = widget.get('label')
            path = widget.get('field_path')
            value = self._resolve_field_path(record, path)
            label_html = f"<span class='text-muted' style='font-weight: 500;'>{label}: </span>" if label else ""
            return f"""
            <div style="font-size: 12px; {align_style} {style_str}">
                {label_html}<span>{value}</span>
            </div>
            """

        elif w_type == 'text_block':
            content = widget.get('content', '')
            return f"<div style='font-size: 12px; line-height: 1.5; {align_style} {style_str}'>{content}</div>"

        elif w_type == 'custom_html':
            content = widget.get('content', '')
            return f"<div style='{style_str}'>{content}</div>"

        elif w_type == 'divider':
            thickness = widget.get('thickness', '1px')
            color = widget.get('color', 'var(--doc-border-color)')
            return f"<hr style='border: 0; border-top: {thickness} var(--doc-border-style) {color}; margin: 12px 0; {style_str}'/>"

        elif w_type == 'spacer':
            height = widget.get('height', '15px')
            return f"<div style='height: {height}; width: 100%; {style_str}'></div>"

        elif w_type == 'barcode':
            path = widget.get('field_path', 'name')
            value = self._resolve_field_path(record, path)
            if not value:
                return ""
            # Simple mock barcode rendering (Odoo has standard /report/barcode controller)
            barcode_url = f"/report/barcode/?type=Code128&value={value}&width=400&height=50"
            return f"""
            <div style="{align_style} {style_str}">
                <img src="{barcode_url}" style="max-height: 40px; max-width: 100%;" alt="Barcode"/>
                <div style="font-size: 10px; color: #666; margin-top: 2px;">{value}</div>
            </div>
            """

        elif w_type == 'qr_code':
            path = widget.get('field_path', 'name')
            value = self._resolve_field_path(record, path)
            if not value:
                return ""
            qr_url = f"/report/barcode/?type=QR&value={value}&width=150&height=150"
            return f"""
            <div style="{align_style} {style_str}">
                <img src="{qr_url}" style="max-height: 90px; max-width: 90px;" alt="QR Code"/>
            </div>
            """

        elif w_type == 'table':
            # Dynamic products/lines table compilation
            return self._render_products_table(widget, record, theme, style_str)

        elif w_type == 'tax_summary':
            # Renders dynamic tax details and invoice totals breakdown
            return self._render_tax_summary(widget, record, theme, style_str)

        elif w_type == 'signature':
            label = widget.get('label', 'Authorized Signature')
            stamp_url = widget.get('stamp_image_url')
            stamp_img = f"<img src='{stamp_url}' style='max-height: 80px; display: block; margin: 0 auto 5px auto;'/>" if stamp_url else ""
            return f"""
            <div style="display: inline-block; min-width: 180px; text-align: center; font-size: 12px; margin-top: 20px; {style_str}">
                <div style="height: 60px; border-bottom: 1px solid var(--doc-border-color); margin-bottom: 5px; position: relative;">
                    {stamp_img}
                </div>
                <div>{label}</div>
            </div>
            """

        return ""

    def _render_products_table(self, widget, record, theme, style_str):
        """Compiles the dynamic products/lines table for the record."""
        # Find which relation to loop over
        line_field = widget.get('line_field')
        if not line_field:
            line_field = self._detect_line_relation(record)
            
        if not line_field or not hasattr(record, line_field):
            return "<div class='alert alert-warning' style='font-size: 11px;'>No product lines found for this record</div>"
            
        lines = getattr(record, line_field)
        if not lines:
            return "<div class='text-muted' style='font-size: 12px; padding: 10px;'>No items on this document.</div>"

        # Determine columns
        columns = widget.get('columns')
        if not columns:
            # Fallback to standard columns depending on the model
            columns = self._get_default_columns_for_model(record._name)

        # Build table header
        header_cols = []
        for col in columns:
            col_name = col.get('name', '')
            align = col.get('align', 'left')
            header_cols.append(f"<th class='studio-secondary-bg' style='text-align: {align}; font-size: 11px; font-weight: 600;'>{col_name}</th>")
        
        # Build table body
        body_rows = []
        for line in lines:
            # Skip section/note lines in odoo (which are standard in invoice/sale lines)
            if hasattr(line, 'display_type') and line.display_type in ('line_section', 'line_note'):
                # Span section/notes full width
                section_lbl = line.name or ''
                italic_style = "font-style: italic; color: #555;" if line.display_type == 'line_note' else "font-weight: bold; background-color: rgba(0,0,0,0.01);"
                body_rows.append(f"""
                <tr>
                    <td colspan="{len(columns)}" style="padding: 6px; font-size: 11px; {italic_style}">
                        {section_lbl}
                    </td>
                </tr>
                """)
                continue

            tds = []
            for col in columns:
                path = col.get('path')
                align = col.get('align', 'left')
                val = self._resolve_field_path(line, path)
                
                # Check for list properties to format tags nicely
                if col.get('format') == 'tags':
                    # Value might look like list of record names, make them comma-separated badge spans
                    pass
                
                tds.append(f"<td style='text-align: {align}; font-size: 11px; vertical-align: top;'>{val}</td>")
            body_rows.append(f"<tr>{''.join(tds)}</tr>")

        return f"""
        <table class="studio-table" style="width: 100%; border-collapse: collapse; margin-top: 15px; margin-bottom: 15px; {style_str}">
            <thead>
                <tr>{''.join(header_cols)}</tr>
            </thead>
            <tbody>
                {''.join(body_rows)}
            </tbody>
        </table>
        """

    def _render_tax_summary(self, widget, record, theme, style_str):
        """Renders standard subtotal, tax breakdown, and total sections."""
        is_invoice = record._name == 'account.move'
        
        # Resolve values dynamically based on model fields
        subtotal = self._resolve_field_path(record, 'amount_untaxed') or '0.00'
        tax = self._resolve_field_path(record, 'amount_tax') or '0.00'
        total = self._resolve_field_path(record, 'amount_total') or '0.00'
        
        currency = getattr(record, 'currency_id', None)
        symbol = currency.symbol if currency else '$'
        
        # Build tax rows dynamically if invoice has tax lines
        tax_rows = []
        if is_invoice and hasattr(record, 'line_ids'):
            tax_lines = record.line_ids.filtered(lambda l: l.display_type == 'tax')
            for t_line in tax_lines:
                tax_rows.append(f"""
                <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
                    <span style="color: #666;">{t_line.name or 'Tax'}</span>
                    <span style="font-weight: 500;">{t_line.credit - l.debit if hasattr(t_line, 'credit') else t_line.price_subtotal} {symbol}</span>
                </div>
                """)
        
        # If no tax lines resolved, print single tax row
        if not tax_rows and tax != '0.00':
            tax_rows.append(f"""
            <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
                <span style="color: #666;">Taxes</span>
                <span style="font-weight: 500;">{tax} {symbol}</span>
            </div>
            """)

        # Add Amount in Words if invoice or order
        words_html = ""
        if hasattr(record, 'amount_total_words'):
            words = record.amount_total_words
            if words:
                words_html = f"<div style='font-size: 11px; font-style: italic; color: #777; margin-top: 8px; text-align: right;'>Amount in words: {words}</div>"

        return f"""
        <div style="width: 100%; display: flex; justify-content: flex-end; margin-top: 15px; {style_str}">
            <div style="width: 250px; min-width: 250px; max-width: 100%;">
                <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px; border-bottom: 1px dashed var(--doc-border-color); padding-bottom: 4px;">
                    <span style="color: #666;">Subtotal</span>
                    <span style="font-weight: 500;">{subtotal} {symbol}</span>
                </div>
                {"".join(tax_rows)}
                <div class="studio-primary-bg" style="display: flex; justify-content: space-between; font-size: 14px; font-weight: 700; padding: 6px var(--doc-spacing); margin-top: 6px; border-radius: 4px;">
                    <span>Total</span>
                    <span>{total} {symbol}</span>
                </div>
                {words_html}
            </div>
        </div>
        """

    def _resolve_field_path(self, record, path):
        """Traverses an Odoo record field path recursively and formats it."""
        if not path or not record:
            return ''
        curr = record
        for part in path.split('.'):
            try:
                curr = getattr(curr, part)
            except Exception:
                return ''
            if not curr:
                break
        
        if not curr:
            return ''

        # Handle many2one record formatting
        if isinstance(curr, models.BaseModel):
            return curr.display_name or ''

        # Handle datetime/date formatting
        if hasattr(curr, 'strftime'):
            return curr.strftime('%Y-%m-%d')
            
        # Handle float/integer formatting
        if isinstance(curr, float):
            return f"{curr:,.2f}"

        return str(curr)

    def _check_condition(self, condition, record):
        """Evaluates visibility conditions securely without eval."""
        if not condition:
            return True
            
        # Strip simple tokens
        cond = str(condition).strip()
        
        # Simple logical toggles
        if cond.startswith('!'):
            return not self._check_condition(cond[1:], record)
            
        # Resolves specific properties
        if cond == 'discount_exists':
            # Check lines for discount greater than zero
            lines_field = self._detect_line_relation(record)
            if lines_field and hasattr(record, lines_field):
                for line in getattr(record, lines_field):
                    if getattr(line, 'discount', 0.0) > 0.0:
                        return True
            return False

        if cond == 'has_tax':
            tax = getattr(record, 'amount_tax', 0.0)
            return float(tax) > 0.0

        if cond == 'is_paid':
            state = getattr(record, 'payment_state', '')
            return state in ('paid', 'in_payment')

        # Check if condition maps to a field path, check truthiness
        val = self._resolve_field_path(record, cond)
        if not val or val == '0.00' or val == '0':
            return False
            
        return True

    def _detect_partner(self, record):
        """Auto-detects the partner record depending on the model."""
        for field in ['partner_id', 'partner_shipping_id', 'dest_address_id', 'employee_id']:
            if hasattr(record, field) and getattr(record, field):
                # If employee, return partner_id of employee if available
                res = getattr(record, field)
                if res._name == 'hr.employee':
                    return res.work_contact_id or res.address_home_id or res.user_id.partner_id
                return res
        return None

    def _detect_line_relation(self, record):
        """Returns the lines relation field name for a record."""
        model_map = {
            'account.move': 'invoice_line_ids',
            'sale.order': 'order_line',
            'purchase.order': 'order_line',
            'stock.picking': 'move_ids_without_package',
            'mrp.production': 'move_raw_ids',
            'hr.expense.sheet': 'expense_line_ids',
            'hr.payslip': 'line_ids',
        }
        if record._name in model_map:
            return model_map[record._name]
            
        # Scan fields for first one2many relation
        for name, field in record._fields.items():
            if field.type == 'one2many':
                return name
        return None

    def _get_default_columns_for_model(self, model_name):
        """Returns default column specifications for standard Odoo models."""
        # Standard columns definitions
        invoice_cols = [
            {'name': 'Product / Description', 'path': 'name'},
            {'name': 'Quantity', 'path': 'quantity', 'align': 'right'},
            {'name': 'Unit Price', 'path': 'price_unit', 'align': 'right'},
            {'name': 'Disc. %', 'path': 'discount', 'align': 'right'},
            {'name': 'Amount', 'path': 'price_subtotal', 'align': 'right'}
        ]
        
        sale_cols = [
            {'name': 'Product / Description', 'path': 'name'},
            {'name': 'Qty', 'path': 'product_uom_qty', 'align': 'right'},
            {'name': 'Unit Price', 'path': 'price_unit', 'align': 'right'},
            {'name': 'Disc. %', 'path': 'discount', 'align': 'right'},
            {'name': 'Amount', 'path': 'price_subtotal', 'align': 'right'}
        ]
        
        purchase_cols = [
            {'name': 'Product Description', 'path': 'name'},
            {'name': 'Quantity', 'path': 'product_qty', 'align': 'right'},
            {'name': 'Unit Price', 'path': 'price_unit', 'align': 'right'},
            {'name': 'Amount', 'path': 'price_subtotal', 'align': 'right'}
        ]
        
        picking_cols = [
            {'name': 'Product', 'path': 'product_id.name'},
            {'name': 'Demand', 'path': 'product_uom_qty', 'align': 'right'},
            {'name': 'Done', 'path': 'quantity_done', 'align': 'right'},
        ]
        
        default_cols = [
            {'name': 'Description', 'path': 'name'},
            {'name': 'Quantity', 'path': 'quantity', 'align': 'right'},
        ]
        
        mapping = {
            'account.move': invoice_cols,
            'sale.order': sale_cols,
            'purchase.order': purchase_cols,
            'stock.picking': picking_cols,
        }
        
        return mapping.get(model_name, default_cols)

    def _build_style_string(self, style_dict):
        """Converts a dictionary of style properties into a CSS style string."""
        if not style_dict:
            return ""
        styles = []
        for prop, val in style_dict.items():
            if val is not None:
                styles.append(f"{prop}: {val};")
        return " ".join(styles)
