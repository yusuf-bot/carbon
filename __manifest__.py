# -*- coding: utf-8 -*-
{
    'name': 'Carbon Footprint Management',
    'version': '19.0.1.0.0',  # Updated for Odoo v19
    'category': 'Sustainability',
    'summary': 'Track and manage carbon emissions with AI-powered insights',
    'description': """
        Carbon Footprint Management Platform
        =====================================
        * Track carbon emissions across scopes 1, 2, 3
        * AI-powered analysis using Gemini API
        * Integration with Purchase, Inventory, Accounting
        * Supplier sustainability ratings
        * Real-time dashboards and reporting
        * Automated ESG report generation
        
        Configuration Required:
        -----------------------
        1. Set Gemini API key in System Parameters:
           Settings > Technical > Parameters > System Parameters
           Key: 'gemini.api.key'
           Value: Your Gemini API key
        
        2. Install dependencies: purchase, stock, account, product, project, hr, crm
    """,
    'author': 'Your Name',
    'website': 'https://yourwebsite.com',
    'license': 'LGPL-3',
    
    # Dependencies - Odoo apps this module needs
    'depends': [
        'base',       
        'mail',    # Core Odoo
        'purchase',
        'website',  # For public dashboard       # Purchase orders
        'stock',          # Inventory
        'account',        # Accounting/Invoicing
        'product',        # Products
        'project',        # Projects (for CSR initiatives)
        'hr',             # Human Resources
        'crm',            # CRM (optional but useful)
    ],
    
    # Always loaded
    'data': [
        # Security (load first)
        'security/carbon_security.xml',
        'security/ir.model.access.csv',
        
        # Data files
        'data/carbon_emission_factors.xml',
        #'data/scheduled_actions.xml',
        'wizards/ai_query_wizard_views.xml',
        # Views
        'views/account_move_views.xml',
        'views/hr_employee_views.xml',
        'views/carbon_emission_views.xml',
        'views/carbon_target_views.xml',
        'views/supplier_rating_views.xml',
        'views/carbon_report_views.xml',
        'views/purchase_order_views.xml',
        'views/product_views.xml',
        'views/dashboard_views.xml',
        'views/menus.xml',
        # Wizards
        
        
        # Reports
        'reports/carbon_report_template.xml',
    ],
    
    # Demo data (optional - we'll use dynamic data instead)
    'demo': [],
    
    # Assets (JS/CSS) - Odoo v19 format
    'assets': {
    'web.assets_backend': [
        'carbon_footprint/static/src/css/dashboard.css',
        'carbon_footprint/static/src/js/dashboard.js',
        'carbon_footprint/static/src/xml/dashboard.xml',  # ADD THIS
    ],
},
    
    'images': ['static/description/icon.png'],
    'installable': True,
    'application': True,  # Shows as main app
    'auto_install': False,
    'price': 0.00,
    'currency': 'USD',
}