# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    """
    Extend invoices/bills to track carbon emissions.
    Inherits account.move (invoices, bills, credit notes).
    """
    _inherit = 'account.move'

    # Carbon tracking
    estimated_carbon_kg = fields.Float(
        string='Estimated Carbon (kg CO2e)',
        help='Carbon emissions associated with this invoice/bill'
    )
    
    carbon_category = fields.Selection([
        ('electricity', 'Electricity'),
        ('fuel', 'Fuel'),
        ('transport', 'Transportation'),
        ('materials', 'Materials'),
        ('services', 'Services'),
        ('other', 'Other'),
    ], string='Carbon Category')
    
    carbon_analyzed = fields.Boolean(
        string='Carbon Analyzed',
        default=False,
        help='Whether this invoice has been analyzed for carbon'
    )
    
    # Count of related emissions
    emission_count = fields.Integer(
        string='Emission Records',
        compute='_compute_emission_count'
    )

    def _compute_emission_count(self):
        """Count emission records linked to this invoice."""
        for move in self:
            move.emission_count = self.env['carbon.emission'].search_count([
                ('invoice_id', '=', move.id)
            ])

    def action_analyze_carbon_ai(self):
        """
        Analyze invoice with AI to extract carbon data.
        Useful for utility bills (electricity, gas, water).
        """
        self.ensure_one()
        
        if self.move_type not in ['in_invoice', 'in_refund']:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Not Applicable',
                    'message': 'Carbon analysis is only for supplier bills.',
                    'type': 'info',
                }
            }
        
        try:
            # Prepare invoice data for AI
            invoice_data = {
                'partner': self.partner_id.name,
                'amount': self.amount_total,
                'date': str(self.invoice_date),
                'lines': [],
            }
            
            for line in self.invoice_line_ids:
                invoice_data['lines'].append({
                    'description': line.name,
                    'quantity': line.quantity,
                    'uom': line.product_uom_id.name,
                    'price': line.price_unit,
                })
            
            # Call Gemini API
            gemini = self.env['carbon.gemini.api']
            
            prompt = f"""
Analyze this supplier invoice for carbon emissions:

Partner: {invoice_data['partner']}
Date: {invoice_data['date']}
Total: {invoice_data['amount']}

Line Items:
{invoice_data['lines']}

Task: Estimate carbon emissions in kg CO2e and suggest the carbon category.
Return as JSON: {{"carbon_kg": <number>, "category": "<category>", "explanation": "<text>"}}
"""
            
            response = gemini._call_gemini(prompt, temperature=0.3)
            
            # Try to parse JSON response
            import json
            if '```json' in response:
                json_str = response.split('```json')[1].split('```')[0].strip()
            else:
                json_str = response.strip()
            
            try:
                data = json.loads(json_str)
                carbon_kg = data.get('carbon_kg', 0)
                category = data.get('category', 'other')
                explanation = data.get('explanation', '')
                
                # Update invoice
                self.write({
                    'estimated_carbon_kg': carbon_kg,
                    'carbon_category': category,
                    'carbon_analyzed': True,
                })
                
                # Create emission record
                self.env['carbon.emission'].create({
                    'name': f"INV-{self.name}",
                    'date': self.invoice_date or fields.Date.today(),
                    'emission_type': category if category in ['electricity', 'fuel_diesel', 'transport', 'waste', 'water'] else 'other',
                    'scope': '3',
                    'amount': carbon_kg,
                    'source': 'invoice',
                    'description': explanation,
                    'invoice_id': self.id,
                    'ai_analyzed': True,
                    'ai_notes': explanation,
                })
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Analysis Complete',
                        'message': f'Estimated: {carbon_kg:.2f} kg CO2e',
                        'type': 'success',
                    }
                }
                
            except json.JSONDecodeError:
                _logger.warning(f"Could not parse AI response: {response}")
                self.carbon_analyzed = True
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Partial Success',
                        'message': 'Invoice analyzed but could not extract structured data.',
                        'type': 'info',
                    }
                }
                
        except Exception as e:
            _logger.error(f"Invoice carbon analysis failed: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Analysis Failed',
                    'message': str(e),
                    'type': 'danger',
                }
            }

    def action_view_emissions(self):
        """Smart button: View emission records for this invoice."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related Emissions',
            'res_model': 'carbon.emission',
            'view_mode': 'tree,form',
            'domain': [('invoice_id', '=', self.id)],
            'context': {'default_invoice_id': self.id},
        }