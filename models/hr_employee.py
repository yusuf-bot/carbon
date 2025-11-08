# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    """
    Extend employees to track commute emissions.
    Track personal carbon footprints and sustainability engagement.
    """
    _inherit = 'hr.employee'

    # Commute Information
    commute_mode = fields.Selection([
        ('car_solo', 'Car (Alone)'),
        ('car_carpool', 'Car (Carpool)'),
        ('public_transport', 'Public Transport'),
        ('bike', 'Bicycle'),
        ('walk', 'Walking'),
        ('remote', 'Remote Work'),
        ('electric_vehicle', 'Electric Vehicle'),
        ('hybrid', 'Hybrid Vehicle'),
    ], string='Commute Mode', default='car_solo')
    
    commute_distance_km = fields.Float(
        string='One-way Distance (km)',
        help='Distance from home to office'
    )
    
    commute_days_per_week = fields.Integer(
        string='Days in Office',
        default=5,
        help='Number of days commuting per week'
    )
    
    # Carbon Footprint
    monthly_carbon_footprint = fields.Float(
        string='Monthly Commute Carbon (kg CO2e)',
        compute='_compute_monthly_carbon',
        store=True,
        help='Estimated monthly carbon from commuting'
    )
    
    annual_carbon_footprint = fields.Float(
        string='Annual Commute Carbon (kg CO2e)',
        compute='_compute_monthly_carbon',
        store=True
    )
    
    # Sustainability Engagement
    sustainability_training_completed = fields.Boolean(
        string='Sustainability Training',
        default=False
    )
    
    sustainability_training_date = fields.Date(
        string='Training Date'
    )
    
    volunteer_hours = fields.Float(
        string='CSR Volunteer Hours',
        help='Hours volunteered for environmental initiatives'
    )
    
    # Carbon offset preferences
    carbon_offset_opt_in = fields.Boolean(
        string='Opt-in Carbon Offset Program',
        default=False,
        help='Employee participates in company carbon offset program'
    )

    @api.depends('commute_mode', 'commute_distance_km', 'commute_days_per_week')
    def _compute_monthly_carbon(self):
        """
        Calculate monthly carbon footprint from commuting.
        Uses emission factors per mode of transport.
        """
        # Emission factors (kg CO2e per km)
        emission_factors = {
            'car_solo': 0.171,          # Average gasoline car
            'car_carpool': 0.085,       # Divided by 2
            'public_transport': 0.089,  # Bus/train average
            'bike': 0.0,
            'walk': 0.0,
            'remote': 0.0,
            'electric_vehicle': 0.053,  # Grid average
            'hybrid': 0.120,
        }
        
        for employee in self:
            if employee.commute_mode and employee.commute_distance_km > 0:
                factor = emission_factors.get(employee.commute_mode, 0)
                
                # Round trip per day * days per week * 4.33 weeks per month
                daily_carbon = employee.commute_distance_km * 2 * factor
                monthly = daily_carbon * employee.commute_days_per_week * 4.33
                
                employee.monthly_carbon_footprint = monthly
                employee.annual_carbon_footprint = monthly * 12
            else:
                employee.monthly_carbon_footprint = 0.0
                employee.annual_carbon_footprint = 0.0

    def action_create_commute_emission(self):
        """Create an emission record for this employee's commute."""
        self.ensure_one()
        
        if self.monthly_carbon_footprint <= 0:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'No Emissions',
                    'message': 'Configure commute details first.',
                    'type': 'info',
                }
            }
        
        # Create emission record
        emission = self.env['carbon.emission'].create({
            'name': f"Commute-{self.name}-{fields.Date.today().strftime('%B %Y')}",
            'date': fields.Date.today(),
            'emission_type': 'transport',
            'scope': '3',
            'amount': self.monthly_carbon_footprint,
            'source': 'manual',
            'description': f"Monthly commute emissions for {self.name}\n"
                          f"Mode: {dict(self._fields['commute_mode'].selection).get(self.commute_mode)}\n"
                          f"Distance: {self.commute_distance_km} km one-way\n"
                          f"Days: {self.commute_days_per_week} per week",
            'user_id': self.user_id.id if self.user_id else False,
        })
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Emission Record Created',
                'message': f'Created record for {self.monthly_carbon_footprint:.2f} kg CO2e',
                'type': 'success',
            }
        }

    def action_view_carbon_footprint(self):
        """View all emissions related to this employee."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name} - Carbon Footprint',
            'res_model': 'carbon.emission',
            'view_mode': 'tree,graph',
            'domain': [('user_id', '=', self.user_id.id)],
        }

    # Count of related emissions
    emission_count = fields.Integer(
        string='Emission Records',
        compute='_compute_emission_count'
    )
    
    annual_commute_emissions = fields.Float(
        string='Annual Commute Emissions',
        related='annual_carbon_footprint',
        readonly=True
    )
    
    total_carbon_kg = fields.Float(
        string='Total Carbon (kg CO2e)',
        compute='_compute_total_carbon',
        store=True
    )

    def _compute_emission_count(self):
        """Count emission records linked to this employee."""
        for employee in self:
            employee.emission_count = self.env['carbon.emission'].search_count([
                ('user_id', '=', employee.user_id.id)
            ]) if employee.user_id else 0

    @api.depends('annual_carbon_footprint')
    def _compute_total_carbon(self):
        """Calculate total carbon including commute and other emissions."""
        for employee in self:
            employee.total_carbon_kg = employee.annual_carbon_footprint

    def action_view_emissions(self):
        """Smart button: View emission records for this employee."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related Emissions',
            'res_model': 'carbon.emission',
            'view_mode': 'tree,form',
            'domain': [('user_id', '=', self.user_id.id)],
            'context': {'default_user_id': self.user_id.id} if self.user_id else {},
        }