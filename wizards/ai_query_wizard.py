# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class AIQueryWizard(models.TransientModel):
    """
    Wizard for asking questions to Gemini AI about carbon data.
    Provides a chat-like interface for natural language queries.
    """
    _name = 'ai.query.wizard'
    _description = 'Ask AI About Carbon Data'

    query = fields.Text(
        string='Your Question',
        required=True,
        placeholder='e.g., What were our highest emission sources last month?'
    )
    
    response = fields.Html(
        string='AI Response',
        readonly=True
    )
    
    include_context = fields.Boolean(
        string='Include Recent Data',
        default=True,
        help='Include recent emission data as context for the AI'
    )
    
    context_period_days = fields.Integer(
        string='Context Period (days)',
        default=30,
        help='Number of days of data to include as context'
    )

    def action_ask_ai(self):
        """Submit query to Gemini AI."""
        self.ensure_one()
        
        try:
            # Prepare context if requested
            context_data = None
            if self.include_context:
                context_data = self._prepare_context()
            
            # Call Gemini API
            gemini = self.env['carbon.gemini.api']
            response = gemini.answer_query(self.query, context_data)
            
            # Format response with HTML
            formatted_response = f"""
                <div class="ai-response">
                    <h4>🤖 AI Assistant</h4>
                    <div class="response-content">
                        {response}
                    </div>
                    <p class="text-muted mt-2">
                        <small>Response generated on {fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</small>
                    </p>
                </div>
            """
            
            self.response = formatted_response
            
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'ai.query.wizard',
                'res_id': self.id,
                'view_mode': 'form',
                'target': 'new',
            }
            
        except Exception as e:
            _logger.error(f"AI query failed: {str(e)}")
            self.response = f"""
                <div class="alert alert-danger">
                    <h5>❌ Error</h5>
                    <p>{str(e)}</p>
                </div>
            """
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'ai.query.wizard',
                'res_id': self.id,
                'view_mode': 'form',
                'target': 'new',
            }

    def _prepare_context(self):
        """Gather recent carbon data as context for the AI."""
        from datetime import timedelta
        
        cutoff_date = fields.Date.today() - timedelta(days=self.context_period_days)
        
        # Get recent emissions
        emissions = self.env['carbon.emission'].search([
            ('date', '>=', cutoff_date),
        ], order='date desc', limit=100)
        
        # Aggregate by type
        by_type = {}
        by_scope = {}
        total = 0
        
        for emission in emissions:
            total += emission.amount
            
            # By type
            type_label = dict(emission._fields['emission_type'].selection).get(
                emission.emission_type, emission.emission_type
            )
            by_type[type_label] = by_type.get(type_label, 0) + emission.amount
            
            # By scope
            scope_label = dict(emission._fields['scope'].selection).get(
                emission.scope, emission.scope
            )
            by_scope[scope_label] = by_scope.get(scope_label, 0) + emission.amount
        
        # Get active targets
        targets = self.env['carbon.target'].search([
            ('status', '=', 'active'),
        ])
        
        target_info = []
        for target in targets:
            target_info.append({
                'name': target.name,
                'target_date': str(target.target_date),
                'target_emissions': target.target_emissions,
                'current_emissions': target.current_emissions,
                'progress': target.progress_percentage,
            })
        
        return {
            'period_days': self.context_period_days,
            'total_emissions_kg': round(total, 2),
            'emissions_by_type': {k: round(v, 2) for k, v in by_type.items()},
            'emissions_by_scope': {k: round(v, 2) for k, v in by_scope.items()},
            'record_count': len(emissions),
            'active_targets': target_info,
        }

    def action_clear(self):
        """Clear the form and response."""
        self.write({
            'query': '',
            'response': False,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'ai.query.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }