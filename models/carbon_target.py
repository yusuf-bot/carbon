# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging
from datetime import timedelta

_logger = logging.getLogger(__name__)


class CarbonTarget(models.Model):
    """
    Carbon reduction targets and goals.
    Track progress towards emission reduction objectives.
    """
    _name = 'carbon.target'
    _description = 'Carbon Reduction Target'
    _order = 'target_date desc'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # <- Add this


    name = fields.Char(string='Target Name', required=True)
    description = fields.Text(string='Description')
    
    company_id = fields.Many2one('res.company', string='Company', 
                                  default=lambda self: self.env.company)
    
    # Target Dates
    target_date = fields.Date(string='Target Date', required=True)
    start_date = fields.Date(string='Start Date', default=fields.Date.today)
    
    # Baseline and Goals
    baseline_emissions = fields.Float(
        string='Baseline Emissions (kg CO2e)',
        required=True,
        help='Starting point for reduction'
    )
    
    target_emissions = fields.Float(
        string='Target Emissions (kg CO2e)',
        required=True,
        help='Desired emission level'
    )
    
    reduction_percentage = fields.Float(
        string='Reduction Target (%)',
        compute='_compute_reduction_percentage',
        store=True
    )
    
    # Current Progress
    current_emissions = fields.Float(
        string='Current Emissions (kg CO2e)',
        compute='_compute_current_emissions',
        store=False
    )
    
    progress_percentage = fields.Float(
        string='Progress (%)',
        compute='_compute_progress',
        store=False
    )
    
    # Status
    status = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('achieved', 'Achieved'),
        ('failed', 'Not Achieved'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True)
    
    # Related Project (optional)
    project_id = fields.Many2one('project.project', string='Related Project')
    
    # Responsible
    user_id = fields.Many2one('res.users', string='Responsible', 
                               default=lambda self: self.env.user)
    
    # Notes
    notes = fields.Html(string='Action Plan')
    
    # Color for kanban
    color = fields.Integer(string='Color Index')

    @api.depends('baseline_emissions', 'target_emissions')
    def _compute_reduction_percentage(self):
        """Calculate reduction percentage from baseline."""
        for record in self:
            if record.baseline_emissions > 0:
                reduction = record.baseline_emissions - record.target_emissions
                record.reduction_percentage = (reduction / record.baseline_emissions) * 100
            else:
                record.reduction_percentage = 0.0

    def _compute_current_emissions(self):
        """Get current emission level from recent records."""
        for record in self:
            # Get emissions from last 30 days
            recent_emissions = self.env['carbon.emission'].search([
                ('date', '>=', fields.Date.today() - timedelta(days=30)),
                ('company_id', '=', record.company_id.id),
            ])
            record.current_emissions = sum(recent_emissions.mapped('amount'))

    @api.depends('baseline_emissions', 'target_emissions', 'current_emissions')
    def _compute_progress(self):
        """Calculate progress towards target."""
        for record in self:
            if record.baseline_emissions > record.target_emissions:
                total_reduction_needed = record.baseline_emissions - record.target_emissions
                achieved_reduction = record.baseline_emissions - record.current_emissions
                if total_reduction_needed > 0:
                    record.progress_percentage = min(
                        (achieved_reduction / total_reduction_needed) * 100, 
                        100
                    )
                else:
                    record.progress_percentage = 0.0
            else:
                record.progress_percentage = 0.0

    @api.constrains('baseline_emissions', 'target_emissions')
    def _check_target_emissions(self):
        """Validate that target is less than baseline."""
        for record in self:
            if record.target_emissions >= record.baseline_emissions:
                raise ValidationError(
                    "Target emissions must be less than baseline emissions!"
                )

    def action_activate(self):
        """Activate this target."""
        self.write({'status': 'active'})

    def action_check_achievement(self):
        """Check if target has been achieved."""
        self.ensure_one()
        
        if self.current_emissions <= self.target_emissions:
            self.status = 'achieved'
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': '🎉 Target Achieved!',
                    'message': f'Congratulations! Target "{self.name}" has been achieved.',
                    'type': 'success',
                    'sticky': True,
                }
            }
        else:
            remaining = self.current_emissions - self.target_emissions
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Target In Progress',
                    'message': f'{remaining:.2f} kg CO2e remaining to reach target.',
                    'type': 'info',
                }
            }

    def action_view_emissions(self):
        """View emissions related to this target period."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related Emissions',
            'res_model': 'carbon.emission',
            'view_mode': 'tree,graph,pivot',
            'domain': [
                ('date', '>=', self.start_date),
                ('date', '<=', self.target_date),
                ('company_id', '=', self.company_id.id),
            ],
        }