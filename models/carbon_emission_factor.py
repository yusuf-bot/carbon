# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class CarbonEmissionFactor(models.Model):
    """
    Conversion factors for calculating emissions.
    Example: 1 kWh electricity = 0.5 kg CO2e
    
    This is the master data table that stores emission factors
    from various authoritative sources (EPA, DEFRA, etc.)
    """
    _name = 'carbon.emission.factor'
    _description = 'Carbon Emission Factor'
    _order = 'category, name'
    _rec_name = 'name'

    name = fields.Char(
        string='Name', 
        required=True,
        help='Descriptive name of the emission factor'
    )
    
    category = fields.Selection([
        ('electricity', 'Electricity'),
        ('fuel', 'Fuel'),
        ('transport', 'Transportation'),
        ('waste', 'Waste'),
        ('water', 'Water'),
        ('material', 'Material/Product'),
    ], string='Category', required=True, index=True)
    
    emission_factor = fields.Float(
        string='Emission Factor', 
        required=True,
        digits=(12, 6),  # High precision for accurate calculations
        help='kg CO2e per unit'
    )
    
    unit = fields.Char(
        string='Unit', 
        required=True,
        help='Unit of measurement (e.g., kWh, liter, km, kg)'
    )
    
    # Source Information
    source = fields.Char(
        string='Data Source',
        help='Organization that published this factor (e.g., EPA 2024, UK DEFRA)'
    )
    
    region = fields.Char(
        string='Region/Country',
        help='Geographic region where this factor applies'
    )
    
    # Validity Period
    valid_from = fields.Date(
        string='Valid From',
        help='Start date of validity'
    )
    
    valid_to = fields.Date(
        string='Valid To',
        help='End date of validity (leave empty if still valid)'
    )
    
    # Status
    active = fields.Boolean(
        string='Active', 
        default=True,
        help='Only active factors will be used in calculations'
    )
    
    # Additional Info
    notes = fields.Text(
        string='Notes',
        help='Additional information or methodology details'
    )
    
    # Metadata
    company_id = fields.Many2one(
        'res.company', 
        string='Company',
        default=lambda self: self.env.company,
        help='Company-specific factors (optional)'
    )

    # SQL Constraints
    _sql_constraints = [
        ('factor_positive', 
         'CHECK(emission_factor >= 0)', 
         'Emission factor must be positive or zero!'),
        
        ('name_unique', 
         'UNIQUE(name, company_id)', 
         'Factor name must be unique per company!'),
    ]

    @api.constrains('valid_from', 'valid_to')
    def _check_validity_dates(self):
        """Ensure valid_to is after valid_from."""
        for record in self:
            if record.valid_from and record.valid_to:
                if record.valid_to < record.valid_from:
                    raise ValidationError(
                        "End date must be after start date!"
                    )

    def name_get(self):
        """
        Custom display name showing factor value and unit.
        Example: "Grid Electricity - UAE (0.475 kg/kWh)"
        """
        result = []
        for record in self:
            name = f"{record.name} ({record.emission_factor} kg/{record.unit})"
            result.append((record.id, name))
        return result

    @api.model
    def get_factor_for_calculation(self, category, region=None, date=None):
        """
        Helper method to find the appropriate emission factor.
        
        Args:
            category (str): Category of emission (electricity, fuel, etc.)
            region (str, optional): Region/country code
            date (date, optional): Date for validity check
            
        Returns:
            float: Emission factor value or 0 if not found
        """
        domain = [
            ('category', '=', category),
            ('active', '=', True),
        ]
        
        if region:
            domain.append(('region', 'ilike', region))
        
        if date:
            domain.extend([
                '|',
                ('valid_from', '=', False),
                ('valid_from', '<=', date),
                '|',
                ('valid_to', '=', False),
                ('valid_to', '>=', date),
            ])
        
        factor = self.search(domain, limit=1, order='valid_from desc')
        
        if factor:
            _logger.info(f"Using emission factor: {factor.name} = {factor.emission_factor}")
            return factor.emission_factor
        else:
            _logger.warning(f"No emission factor found for category: {category}")
            return 0.0

    def action_duplicate(self):
        """Create a copy of this factor (useful for versioning)."""
        self.ensure_one()
        new_factor = self.copy({
            'name': f"{self.name} (Copy)",
            'active': False,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'carbon.emission.factor',
            'res_id': new_factor.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.model
    def import_factors_from_source(self, source_data):
        """
        Bulk import emission factors from external source.
        
        Args:
            source_data (list): List of dicts with factor data
            
        Returns:
            int: Number of factors imported
        """
        count = 0
        for data in source_data:
            try:
                self.create({
                    'name': data.get('name'),
                    'category': data.get('category'),
                    'emission_factor': data.get('factor'),
                    'unit': data.get('unit'),
                    'source': data.get('source'),
                    'region': data.get('region'),
                })
                count += 1
            except Exception as e:
                _logger.error(f"Failed to import factor: {data.get('name')} - {str(e)}")
        
        return count