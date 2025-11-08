# -*- coding: utf-8 -*-

from odoo import models, fields
from odoo import models, fields, api

class ProductTemplate(models.Model):
    """Add sustainability fields to products."""
    _inherit = 'product.template'

    # Carbon data
    carbon_per_unit = fields.Float(
        string='Carbon per Unit (kg CO2e)',
        help='Carbon emissions per product unit'
    )
    
    carbon_unit = fields.Char(
        string='Carbon Unit',
        default='kg',
        help='Unit of measurement for carbon calculation'
    )
    
    # Material & Lifecycle
    recyclability_percentage = fields.Float(
        string='Recyclability (%)',
        help='Percentage of product that can be recycled'
    )
    
    material_composition = fields.Text(
        string='Material Composition',
        help='Materials used in this product'
    )
    
    # Certifications
    sustainability_certifications = fields.Char(
        string='Certifications',
        help='e.g., FSC, Fair Trade, Carbon Neutral'
    )
    
    is_eco_friendly = fields.Boolean(
        string='Eco-Friendly Product',
        default=False
    )
    carbon_category = fields.Selection([
        ('raw_materials', 'Raw Materials'),
        ('packaging', 'Packaging'),
        ('transport', 'Transportation'),
        ('production', 'Production'),
        ('other', 'Other'),
    ], string='Carbon Category')
    
    is_sustainable = fields.Boolean(
        string='Sustainable',
        compute='_compute_is_sustainable',
        store=True
    )
    
    sustainability_certification = fields.Char(
        string='Sustainability Certification',
        related='sustainability_certifications',
        readonly=False
    )
    
    production_carbon_kg = fields.Float(
        string='Production Carbon (kg CO2e)',
        help='Carbon emissions from production'
    )
    
    transport_carbon_kg = fields.Float(
        string='Transport Carbon (kg CO2e)',
        help='Carbon emissions from transportation'
    )
    
    total_carbon_kg = fields.Float(
        string='Total Carbon (kg CO2e)',
        compute='_compute_total_carbon_kg',
        store=True
    )
    
    carbon_notes = fields.Text(
        string='Carbon Notes'
    )
    
    emission_count = fields.Integer(
        string='Emission Records',
        compute='_compute_emission_count'
    )

    @api.depends('is_eco_friendly', 'sustainability_certifications')
    def _compute_is_sustainable(self):
        for product in self:
            product.is_sustainable = product.is_eco_friendly or bool(product.sustainability_certifications)

    @api.depends('carbon_per_unit', 'production_carbon_kg', 'transport_carbon_kg')
    def _compute_total_carbon_kg(self):
        for product in self:
            product.total_carbon_kg = (
                product.carbon_per_unit + 
                product.production_carbon_kg + 
                product.transport_carbon_kg
            )

    def _compute_emission_count(self):
        """Count emission records linked to this product."""
        for product in self:
            product.emission_count = self.env['carbon.emission'].search_count([
                ('product_id', '=', product.id)
            ])

    def action_view_emissions(self):
        """Smart button: View emission records for this product."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related Emissions',
            'res_model': 'carbon.emission',
            'view_mode': 'tree,form',
            'domain': [('product_id', '=', self.id)],
            'context': {'default_product_id': self.id},
        }

class ProductProduct(models.Model):
    """Extend product variants."""
    _inherit = 'product.product'

    # Inherit fields from template
    carbon_per_unit = fields.Float(related='product_tmpl_id.carbon_per_unit', readonly=False)


class ResPartner(models.Model):
    """Add sustainability rating to suppliers/customers."""
    _inherit = 'res.partner'

    sustainability_rating = fields.Float(
        string='Sustainability Rating',
        help='Overall sustainability score (0-100)',
        default=50.0
    )
    
    carbon_certifications = fields.Char(
        string='Carbon Certifications',
        help='Supplier certifications'
    )
    
    last_sustainability_audit = fields.Date(
        string='Last Audit Date'
    )