# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api

_logger = logging.getLogger(__name__)

class IrActionsReport(models.Model):
    _inherit = 'ir.actions.report'

    def _render(self, report_ref, res_ids, data=None):
        """Intercepts report rendering to apply custom Business Document Studio layouts."""
        report = self._get_report(report_ref)
        
        # Check if the model is supported and maps to a template document type
        doc_type = self._map_report_to_doc_type(report, res_ids)
        
        if doc_type:
            template = self.env['doc.template'].search([
                ('document_type', '=', doc_type),
                ('is_active', '=', True)
            ], limit=1)
            
            if template:
                # Redirect rendering to our studio report action
                studio_report_ref = 'business_doc_studio.action_report_studio_document'
                studio_report = self.env.ref(studio_report_ref, raise_if_not_found=False)
                
                if studio_report:
                    # Dynamically set paper format to match user selections
                    if template.paperformat_id:
                        studio_report.write({'paperformat_id': template.paperformat_id.id})
                    elif report.paperformat_id:
                        studio_report.write({'paperformat_id': report.paperformat_id.id})
                        
                    data = data or {}
                    data.update({
                        'studio_template_id': template.id,
                        'studio_original_report_ref': report_ref,
                    })
                    
                    _logger.info("Redirecting report %s to Business Document Studio template '%s'", report_ref, template.name)
                    return super(IrActionsReport, self)._render(studio_report_ref, res_ids, data=data)
                    
        return super(IrActionsReport, self)._render(report_ref, res_ids, data=data)

    def _map_report_to_doc_type(self, report, res_ids):
        """Maps Odoo report models/references to studio template document types."""
        model = report.model
        if not model:
            return None
            
        # Determine based on account.move invoice types
        if model == 'account.move' and res_ids:
            try:
                move = self.env[model].browse(res_ids)[0]
                if move.move_type == 'out_refund':
                    return 'credit_note'
                elif move.move_type == 'in_invoice':
                    return 'vendor_bill'
                elif move.move_type == 'in_refund':
                    return 'vendor_credit'
                return 'customer_invoice'
            except Exception as e:
                _logger.warning("Error resolving account.move type: %s", e)
                return 'customer_invoice'
                
        # Standard reports mappings
        mapping = {
            'sale.order': 'sale_order',
            'purchase.order': 'purchase_order',
            'stock.picking': 'delivery_slip',
            'mrp.production': 'mrp_production',
            'hr.expense.sheet': 'hr_expense',
            'account.payment': 'account_payment',
            'hr.payslip': 'hr_payslip',
            'product.product': 'product_label',
            'product.template': 'product_label',
        }
        
        # Match by model
        if model in mapping:
            return mapping[model]
            
        # Fallback mappings for specific report technical references
        ref_mapping = {
            'account.report_invoice': 'customer_invoice',
            'sale.report_saleorder': 'sale_order',
            'purchase.report_purchaseorder': 'purchase_order',
            'purchase.report_purchasequotation': 'purchase_order',
            'stock.report_deliveryslip': 'delivery_slip',
            'stock.report_picking_operations': 'delivery_slip',
            'mrp.report_mrp_production': 'mrp_production',
        }
        
        return ref_mapping.get(report.report_name)
