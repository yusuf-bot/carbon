# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class SustainabilitySupplierRating(models.Model):
    """
    Track and rate supplier sustainability performance.
    Links to res.partner (suppliers).
    """
    _name = 'sustainability.supplier.rating'
    _description = 'Supplier Sustainability Rating'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # <-- Add this
    _order = 'overall_score desc'
    _rec_name = 'supplier_id'


    supplier_id = fields.Many2one(
        'res.partner', 
        string='Supplier', 
        required=True,
        domain=[('supplier_rank', '>', 0)]  # Only suppliers
    )
    
    company_id = fields.Many2one('res.company', string='Company', 
                                  default=lambda self: self.env.company)
    
    # Scores (0-100)
    overall_score = fields.Float(
        string='Overall Score',
        compute='_compute_overall_score',
        store=True,
        help='Average of all component scores'
    )
    
    carbon_score = fields.Float(
        string='Carbon Score',
        default=50.0,
        help='Carbon emissions management (0-100)'
    )
    
    social_score = fields.Float(
        string='Social Score',
        default=50.0,
        help='Social responsibility (0-100)'
    )
    
    governance_score = fields.Float(
        string='Governance Score',
        default=50.0,
        help='Corporate governance (0-100)'
    )
    
    # Certifications
    certification_ids = fields.Many2many(
        'carbon.certification',
        string='Certifications',
        help='ISO, Carbon Neutral, etc.'
    )
    
    # Audit Information
    last_audit_date = fields.Date(string='Last Audit Date')
    next_audit_date = fields.Date(string='Next Audit Date')
    auditor_notes = fields.Text(string='Auditor Notes')
    
    # Performance
    average_carbon_per_order = fields.Float(
        string='Avg Carbon per Order (kg)',
        compute='_compute_supplier_metrics',
        store=False
    )
    
    total_orders = fields.Integer(
        string='Total Orders',
        compute='_compute_supplier_metrics',
        store=False
    )
    
    # Status
    rating_status = fields.Selection([
        ('excellent', 'Excellent (80-100)'),
        ('good', 'Good (60-79)'),
        ('fair', 'Fair (40-59)'),
        ('poor', 'Poor (0-39)'),
    ], string='Rating Status', compute='_compute_rating_status', store=True)
    
    # Color for visualization
    color = fields.Integer(string='Color Index', compute='_compute_color')
    
    # Notes
    notes = fields.Html(string='Improvement Notes')

    @api.depends('carbon_score', 'social_score', 'governance_score')
    def _compute_overall_score(self):
        """Calculate overall score as average of components."""
        for record in self:
            scores = [record.carbon_score, record.social_score, record.governance_score]
            record.overall_score = sum(scores) / len(scores) if scores else 0.0

    @api.depends('overall_score')
    def _compute_rating_status(self):
        """Categorize rating into status."""
        for record in self:
            if record.overall_score >= 80:
                record.rating_status = 'excellent'
            elif record.overall_score >= 60:
                record.rating_status = 'good'
            elif record.overall_score >= 40:
                record.rating_status = 'fair'
            else:
                record.rating_status = 'poor'

    @api.depends('overall_score')
    def _compute_color(self):
        """Assign color based on score."""
        for record in self:
            if record.overall_score >= 80:
                record.color = 10  # Green
            elif record.overall_score >= 60:
                record.color = 3   # Yellow
            elif record.overall_score >= 40:
                record.color = 2   # Orange
            else:
                record.color = 1   # Red

    def _compute_supplier_metrics(self):
        """Calculate supplier performance metrics."""
        for record in self:
            # Count purchase orders
            pos = self.env['purchase.order'].search([
                ('partner_id', '=', record.supplier_id.id),
                ('state', 'in', ['purchase', 'done'])
            ])
            record.total_orders = len(pos)
            
            # Average carbon per order
            if pos:
                total_carbon = sum(pos.mapped('estimated_carbon_kg'))
                record.average_carbon_per_order = total_carbon / len(pos) if len(pos) > 0 else 0
            else:
                record.average_carbon_per_order = 0.0

    def action_analyze_with_ai(self):
        """Use AI to analyze supplier sustainability."""
        self.ensure_one()
        
        # Get supplier data
        pos = self.env['purchase.order'].search([
            ('partner_id', '=', self.supplier_id.id),
            ('state', 'in', ['purchase', 'done'])
        ], limit=20)
        
        context_data = {
            'supplier': self.supplier_id.name,
            'total_orders': self.total_orders,
            'avg_carbon': self.average_carbon_per_order,
            'certifications': [cert.name for cert in self.certification_ids],
        }
        
        try:
            gemini = self.env['carbon.gemini.api']
            question = f"Analyze this supplier's sustainability performance and suggest improvements: {context_data}"
            analysis = gemini.answer_query(question, context_data)
            
            self.notes = f"<h3>AI Analysis - {fields.Date.today()}</h3><p>{analysis}</p>"
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Analysis Complete',
                    'message': 'Check the Improvement Notes tab',
                    'type': 'success',
                }
            }
        except Exception as e:
            _logger.error(f"AI analysis failed: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Analysis Failed',
                    'message': str(e),
                    'type': 'warning',
                }
            }

    def action_view_purchase_orders(self):
        """View all purchase orders from this supplier."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Orders from {self.supplier_id.name}',
            'res_model': 'purchase.order',
            'view_mode': 'tree,form',
            'domain': [('partner_id', '=', self.supplier_id.id)],
        }


class CarbonCertification(models.Model):
    """
    Sustainability certifications (ISO 14001, Carbon Neutral, etc.).
    """
    _name = 'carbon.certification'
    _description = 'Sustainability Certification'
    _order = 'name'

    name = fields.Char(string='Certification Name', required=True)
    code = fields.Char(string='Code', help='e.g., ISO 14001')
    description = fields.Text(string='Description')
    issuing_body = fields.Char(string='Issuing Organization')
    active = fields.Boolean(default=True)