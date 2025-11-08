# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class CarbonEmission(models.Model):
    """
    Main model for tracking carbon emissions.
    Each record represents a single emission event/measurement.
    """
    _name = 'carbon.emission'
    _description = 'Carbon Emission Record'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Enable chatter
    _order = 'date desc, id desc'
    _rec_name = 'display_name'

    # Basic Information
    name = fields.Char(string='Reference', required=True, copy=False, 
                       default='New', readonly=True, tracking=True)
    date = fields.Date(string='Date', required=True, default=fields.Date.today, tracking=True)
    company_id = fields.Many2one('res.company', string='Company', 
                                  default=lambda self: self.env.company)
    
    # Emission Details
    emission_type = fields.Selection([
        ('electricity', 'Electricity'),
        ('natural_gas', 'Natural Gas'),
        ('fuel_diesel', 'Diesel Fuel'),
        ('fuel_petrol', 'Petrol/Gasoline'),
        ('transport', 'Transportation'),
        ('waste', 'Waste'),
        ('water', 'Water'),
        ('other', 'Other'),
    ], string='Emission Type', required=True)
    
    scope = fields.Selection([
        ('1', 'Scope 1 - Direct Emissions'),
        ('2', 'Scope 2 - Indirect (Energy)'),
        ('3', 'Scope 3 - Value Chain'),
    ], string='Scope', required=True)
    
    # Quantities
    activity_amount = fields.Float(string='Activity Amount', 
                                    help='e.g., 100 kWh, 50 liters')
    activity_unit = fields.Char(string='Unit', default='kg')
    
    amount = fields.Float(string='CO2e Emissions (kg)', required=True,
                          help='Total carbon emissions in kg CO2 equivalent', tracking=True)
    
    # Source Tracking
    source = fields.Selection([
        ('manual', 'Manual Entry'),
        ('purchase', 'Purchase Order'),
        ('invoice', 'Invoice'),
        ('automatic', 'Automatic Calculation'),
        ('api', 'External API'),
    ], string='Source', default='manual')
    
    description = fields.Text(string='Description')
    
    # Related Records (links to other Odoo objects)
    purchase_id = fields.Many2one('purchase.order', string='Related Purchase Order')
    product_id = fields.Many2one('product.product', string='Related Product')
    invoice_id = fields.Many2one('account.move', string='Related Invoice')
    project_id = fields.Many2one('project.project', string='Related Project')
    
    # Responsible Person
    user_id = fields.Many2one('res.users', string='Responsible', 
                               default=lambda self: self.env.user)
    
    # AI Analysis
    ai_analyzed = fields.Boolean(string='AI Analyzed', default=False)
    ai_notes = fields.Text(string='AI Insights')
    
    # Computed Fields
    display_name = fields.Char(string='Display Name', compute='_compute_display_name', 
                                store=True)
    
    @api.depends('name', 'emission_type', 'amount')
    def _compute_display_name(self):
        """Create a readable display name."""
        for record in self:
            type_label = dict(self._fields['emission_type'].selection).get(record.emission_type, '')
            record.display_name = f"{record.name} - {type_label} ({record.amount:.2f} kg CO2e)"
    
    @api.model_create_multi
    def create(self, vals_list):
        """Generate sequence number for new records."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('carbon.emission') or 'New'
        return super().create(vals_list)
    
    @api.constrains('amount')
    def _check_amount(self):
        """Validate that emission amount is positive."""
        for record in self:
            if record.amount < 0:
                raise ValidationError("Emission amount cannot be negative!")
    
    def action_analyze_with_ai(self):
        """
        Button action: Analyze this emission with Gemini AI.
        Shows insights about the emission and suggestions.
        """
        self.ensure_one()
        
        gemini = self.env['carbon.gemini.api']
        
        # Prepare context
        context_data = {
            'type': self.emission_type,
            'scope': self.scope,
            'amount': self.amount,
            'activity': f"{self.activity_amount} {self.activity_unit}",
            'date': str(self.date),
        }
        
        question = f"Analyze this emission record and suggest ways to reduce it: {context_data}"
        
        try:
            analysis = gemini.answer_query(question, context_data)
            self.write({
                'ai_analyzed': True,
                'ai_notes': analysis,
            })
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'AI Analysis Complete',
                    'message': 'Check the AI Insights tab for recommendations.',
                    'type': 'success',
                    'sticky': False,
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
                    'sticky': True,
                }
            }
    
    def action_view_related_purchase(self):
        """Smart button: View related purchase order."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related Purchase Order',
            'res_model': 'purchase.order',
            'res_id': self.purchase_id.id,
            'view_mode': 'form',
            'target': 'current',
        }


class CarbonEmissionFactor(models.Model):
    """
    Conversion factors for calculating emissions.
    Example: 1 kWh electricity = 0.5 kg CO2e
    """
    _name = 'carbon.emission.factor'
    _description = 'Carbon Emission Factor'
    _order = 'category, name'

    name = fields.Char(string='Name', required=True)
    category = fields.Selection([
        ('electricity', 'Electricity'),
        ('fuel', 'Fuel'),
        ('transport', 'Transportation'),
        ('waste', 'Waste'),
        ('water', 'Water'),
        ('material', 'Material/Product'),
    ], string='Category', required=True)
    
    emission_factor = fields.Float(string='Emission Factor', required=True,
                                    help='kg CO2e per unit')
    unit = fields.Char(string='Unit', required=True,
                       help='e.g., kWh, liter, km, kg')
    
    source = fields.Char(string='Data Source',
                         help='e.g., EPA 2024, UK DEFRA')
    region = fields.Char(string='Region/Country',
                         help='Where this factor applies')
    
    valid_from = fields.Date(string='Valid From')
    valid_to = fields.Date(string='Valid To')
    
    active = fields.Boolean(string='Active', default=True)
    
    notes = fields.Text(string='Notes')
    
    _sql_constraints = [
        ('factor_positive', 'CHECK(emission_factor >= 0)', 
         'Emission factor must be positive!')
    ]