# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class PurchaseOrder(models.Model):
    """
    Extend Purchase Orders to track carbon footprint.
    Inherits existing purchase.order model and adds sustainability fields.
    """
    _inherit = 'purchase.order'

    # Carbon tracking fields
    estimated_carbon_kg = fields.Float(
        string='Estimated Carbon (kg CO2e)',
        compute='_compute_carbon_footprint',
        store=True,
        help='Estimated carbon emissions for this purchase'
    )
    
    carbon_calculated = fields.Boolean(
        string='Carbon Calculated',
        default=False,
        help='Whether carbon has been calculated for this PO'
    )
    
    carbon_per_currency = fields.Float(
        string='Carbon Intensity',
        compute='_compute_carbon_footprint',
        store=True,
        help='kg CO2e per currency unit'
    )
    
    sustainability_notes = fields.Text(
        string='Sustainability Notes',
        help='AI-generated recommendations and notes'
    )
    
    supplier_sustainability_rating = fields.Float(
        related='partner_id.sustainability_rating',
        string='Supplier Rating',
        readonly=True
    )
    
    # Count of related emission records
    emission_count = fields.Integer(
        string='Emission Records',
        compute='_compute_emission_count'
    )

    @api.depends('order_line', 'order_line.product_id', 'order_line.product_qty')
    def _compute_carbon_footprint(self):
        """
        Calculate total carbon footprint from all order lines.
        Uses product carbon_per_unit * quantity.
        """
        for order in self:
            total_carbon = 0.0
            for line in order.order_line:
                if line.product_id.carbon_per_unit:
                    line_carbon = line.product_id.carbon_per_unit * line.product_qty
                    total_carbon += line_carbon
            
            order.estimated_carbon_kg = total_carbon
            
            # Calculate intensity (carbon per dollar/currency)
            if order.amount_total > 0:
                order.carbon_per_currency = total_carbon / order.amount_total
            else:
                order.carbon_per_currency = 0.0

    def _compute_emission_count(self):
        """Count emission records linked to this PO."""
        for order in self:
            order.emission_count = self.env['carbon.emission'].search_count([
                ('purchase_id', '=', order.id)
            ])

    def action_analyze_carbon_ai(self):
        """
        Button action: Analyze carbon footprint with Gemini AI.
        Generates recommendations and creates emission record.
        """
        self.ensure_one()
        
        if not self.order_line:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'No Products',
                    'message': 'Add products to the purchase order first.',
                    'type': 'warning',
                }
            }
        
        try:
            # Call Gemini API
            gemini = self.env['carbon.gemini.api']
            analysis = gemini.analyze_purchase_carbon(self)
            
            # Update PO with results
            self.write({
                'estimated_carbon_kg': analysis.get('total_carbon_kg', self.estimated_carbon_kg),
                'sustainability_notes': analysis.get('recommendations', ''),
                'carbon_calculated': True,
            })
            
            # Create emission record
            self.env['carbon.emission'].create({
                'name': f"PO-{self.name}",
                'date': fields.Date.today(),
                'emission_type': 'other',
                'scope': '3',
                'amount': analysis.get('total_carbon_kg', 0),
                'source': 'purchase',
                'description': f"Estimated emissions from purchase order {self.name}",
                'purchase_id': self.id,
                'ai_analyzed': True,
                'ai_notes': analysis.get('recommendations', ''),
            })
            
            # Update supplier rating if provided
            if 'supplier_rating' in analysis:
                self.partner_id.sustainability_rating = analysis['supplier_rating'] * 10
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Analysis Complete',
                    'message': f"Estimated carbon: {analysis.get('total_carbon_kg', 0):.2f} kg CO2e",
                    'type': 'success',
                    'sticky': False,
                }
            }
            
        except Exception as e:
            _logger.error(f"Carbon analysis failed: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Analysis Failed',
                    'message': str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def action_view_emissions(self):
        """Smart button: View emission records for this PO."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related Emissions',
            'res_model': 'carbon.emission',
            'view_mode': 'tree,form',
            'domain': [('purchase_id', '=', self.id)],
            'context': {'default_purchase_id': self.id},
        }


class PurchaseOrderLine(models.Model):
    """Extend purchase order lines with carbon data."""
    _inherit = 'purchase.order.line'

    line_carbon_kg = fields.Float(
        string='Line Carbon (kg CO2e)',
        compute='_compute_line_carbon',
        store=True
    )

    @api.depends('product_id', 'product_qty', 'product_id.carbon_per_unit')
    def _compute_line_carbon(self):
        """Calculate carbon for this line."""
        for line in self:
            if line.product_id.carbon_per_unit:
                line.line_carbon_kg = line.product_id.carbon_per_unit * line.product_qty
            else:
                line.line_carbon_kg = 0.0