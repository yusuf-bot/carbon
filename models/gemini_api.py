# -*- coding: utf-8 -*-

import requests
import json
import logging
from odoo import models, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class GeminiAPI(models.AbstractModel):
    """
    Central hub for all Gemini API interactions.
    This is an AbstractModel (no database table) - just utility methods.
    """
    _name = 'carbon.gemini.api'
    _description = 'Gemini API Integration'

    @api.model
    def _get_api_key(self):
        """
        Get Gemini API key from system parameters.
        Configure in: Settings > Technical > Parameters > System Parameters
        Key: 'gemini.api.key'
        """
        api_key = self.env['ir.config_parameter'].sudo().get_param('gemini.api.key')
        if not api_key:
            raise UserError(
                "Gemini API key not configured!\n"
                "Go to: Settings > Technical > Parameters > System Parameters\n"
                "Create parameter: 'gemini.api.key' with your API key"
            )
        return api_key

    @api.model
    def _call_gemini(self, prompt, temperature=0.7):
        """
        Make API call to Gemini.
        
        Args:
            prompt (str): The prompt to send to Gemini
            temperature (float): Creativity level (0-1)
            
        Returns:
            str: Gemini's response text
        """
        api_key = self._get_api_key()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        
        headers = {'Content-Type': 'application/json'}
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": 2048,
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            text = result['candidates'][0]['content']['parts'][0]['text']
            return text
            
        except requests.exceptions.RequestException as e:
            _logger.error(f"Gemini API call failed: {str(e)}")
            raise UserError(f"AI service unavailable: {str(e)}")
        except (KeyError, IndexError) as e:
            _logger.error(f"Unexpected API response format: {str(e)}")
            raise UserError("Received invalid response from AI service")

    @api.model
    def analyze_purchase_carbon(self, purchase_order):
        """
        Analyze carbon footprint of a purchase order.
        
        Args:
            purchase_order: purchase.order record
            
        Returns:
            dict: {'carbon_kg': float, 'recommendations': str}
        """
        # Build context from PO
        products_info = []
        for line in purchase_order.order_line:
            products_info.append({
                'product': line.product_id.name,
                'quantity': line.product_qty,
                'uom': line.product_uom.name,
                'carbon_per_unit': line.product_id.carbon_per_unit or 0,
            })
        
        prompt = f"""
Analyze this purchase order for carbon footprint:

Supplier: {purchase_order.partner_id.name}
Products:
{json.dumps(products_info, indent=2)}

Tasks:
1. Estimate total carbon emissions in kg CO2e
2. Identify highest impact items
3. Suggest 2-3 ways to reduce emissions
4. Rate supplier sustainability (1-10)

Return as JSON:
{{
    "total_carbon_kg": <number>,
    "top_emitters": [<product names>],
    "recommendations": "<actionable suggestions>",
    "supplier_rating": <1-10>
}}
"""
        
        response = self._call_gemini(prompt, temperature=0.3)
        
        # Parse JSON from response
        try:
            # Extract JSON from markdown code blocks if present
            if '```json' in response:
                json_str = response.split('```json')[1].split('```')[0].strip()
            elif '```' in response:
                json_str = response.split('```')[1].split('```')[0].strip()
            else:
                json_str = response.strip()
            
            data = json.loads(json_str)
            return data
        except json.JSONDecodeError:
            _logger.warning(f"Could not parse JSON from Gemini: {response}")
            return {
                'total_carbon_kg': 0,
                'recommendations': response,
                'supplier_rating': 5
            }

    @api.model
    def analyze_emission_trends(self, emission_records):
        """
        Analyze emission trends and detect anomalies.
        
        Args:
            emission_records: carbon.emission recordset
            
        Returns:
            str: Analysis text with insights
        """
        # Prepare data summary
        total = sum(emission_records.mapped('amount'))
        by_type = {}
        for rec in emission_records:
            by_type[rec.emission_type] = by_type.get(rec.emission_type, 0) + rec.amount
        
        prompt = f"""
Analyze these carbon emission trends:

Total emissions: {total:.2f} kg CO2e
Period: {len(emission_records)} records

Breakdown by type:
{json.dumps(by_type, indent=2)}

Tasks:
1. Identify unusual patterns or spikes
2. Compare to typical industry benchmarks
3. Suggest 3 priority actions to reduce emissions
4. Estimate potential reduction percentage

Provide a clear, actionable analysis (max 300 words).
"""
        
        return self._call_gemini(prompt, temperature=0.5)

    @api.model
    def generate_esg_report(self, period_start, period_end, data_summary):
        """
        Generate narrative ESG report section.
        
        Args:
            period_start (date): Report start date
            period_end (date): Report end date
            data_summary (dict): Key metrics
            
        Returns:
            str: Formatted report text
        """
        prompt = f"""
Write a professional ESG report section on carbon emissions:

Period: {period_start} to {period_end}
Total Emissions: {data_summary.get('total', 0):.2f} kg CO2e
Change from previous: {data_summary.get('change_pct', 0):.1f}%
Scope 1: {data_summary.get('scope1', 0):.2f} kg
Scope 2: {data_summary.get('scope2', 0):.2f} kg
Scope 3: {data_summary.get('scope3', 0):.2f} kg

Write a 2-paragraph executive summary highlighting:
1. Key achievements or concerns
2. Strategic initiatives and future outlook

Use formal, professional tone suitable for stakeholder reporting.
"""
        
        return self._call_gemini(prompt, temperature=0.4)

    @api.model
    def answer_query(self, question, context_data=None):
        """
        Answer natural language questions about carbon data.
        
        Args:
            question (str): User's question
            context_data (dict): Relevant data to help answer
            
        Returns:
            str: Answer
        """
        context = ""
        if context_data:
            context = f"\nContext:\n{json.dumps(context_data, indent=2)}"
        
        prompt = f"""
Answer this question about carbon emissions and sustainability:

Question: {question}
{context}

Provide a clear, concise answer based on the context data.
If the data doesn't contain enough information, say so and explain what data would be needed.
"""
        
        return self._call_gemini(prompt, temperature=0.6)