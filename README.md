# Carbon Footprint Management Platform

A comprehensive Odoo module for tracking, analyzing, and managing carbon emissions with AI-powered insights using Google Gemini API.

## Features

### 🌱 Core Functionality
- **Multi-Scope Tracking**: Track Scope 1, 2, and 3 emissions
- **Manual & Automatic Entry**: Manual emission records + automatic calculation from purchases
- **Emission Factors Library**: Pre-loaded conversion factors for common sources
- **Multiple Source Types**: Electricity, fuel, transport, waste, water, materials

### 🤖 AI-Powered Analysis (Gemini API)
- **Invoice Analysis**: Extract carbon data from supplier bills
- **Purchase Order Analysis**: Estimate emissions from purchases
- **Trend Analysis**: Detect anomalies and patterns
- **Natural Language Queries**: Ask questions about your carbon data
- **Report Generation**: Auto-generate narrative ESG reports
- **Supplier Analysis**: Evaluate supplier sustainability

### 🎯 Goals & Targets
- Set reduction targets with deadlines
- Track progress towards goals
- Automatic achievement detection
- Link targets to projects

### 📊 Dashboard & Reporting
- Real-time metrics dashboard
- Interactive charts (bar, line, pivot)
- Emissions by type, scope, department
- Monthly/Quarterly/Annual reports
- AI-generated executive summaries
- PDF export

### 🏢 Supplier Management
- Rate supplier sustainability (0-100 score)
- Track certifications
- Carbon per order metrics
- AI-powered improvement suggestions

### 🔗 Odoo Integration
- **Purchase**: Carbon impact on POs, line items
- **Products**: Carbon per unit, recyclability, certifications
- **Invoices**: AI analysis of utility bills
- **HR**: Employee commute tracking
- **Projects**: CSR initiative tracking

## Installation

### Prerequisites
1. Odoo v19 (compatible with v18 syntax)
2. Python 3.10+
3. Google Gemini API key ([Get one here](https://ai.google.dev/))
4. Required Odoo apps: purchase, stock, account, product, project, hr, crm

### Steps

1. **Copy module to addons folder**
   ```bash
   cp -r carbon_footprint /mnt/vol150/please-download-this/odoo/addons/
   ```

2. **Restart Odoo**
   ```bash
   docker restart odoo_container_name
   ```

3. **Update Apps List**
   - Go to: Settings → Apps → Update Apps List

4. **Install the module**
   - Search for "Carbon Footprint Management"
   - Click Install

5. **Configure Gemini API Key**
   - Go to: Settings → Technical → Parameters → System Parameters
   - Create new parameter:
     - Key: `gemini.api.key`
     - Value: `your-gemini-api-key-here`

## Quick Start

### 1. Set Up Emission Factors
The module comes pre-loaded with common emission factors, but you can add more:
- Go to: Carbon Management → Emissions → Emission Factors
- Add factors for your region/industry

### 2. Create Your First Emission Record
- Go to: Carbon Management → Emissions → All Emissions
- Click "Create"
- Fill in details (date, type, scope, amount)
- Save

### 3. Add Carbon Data to Products
- Go to any Product
- Open "Sustainability" tab
- Enter carbon per unit
- Save

### 4. Analyze a Purchase Order
- Create or open a Purchase Order
- Click "Analyze Carbon Impact" button
- AI will calculate emissions and provide recommendations

### 5. Set a Reduction Target
- Go to: Carbon Management → Reduction Targets
- Create new target
- Set baseline and target emissions
- Track progress

### 6. Generate a Report
- Go to: Carbon Management → Reports
- Create new report
- Select period
- Click "Generate Report"
- AI will create executive summary

### 7. Ask AI Questions
- Go to: Carbon Management → AI Assistant
- Type your question (e.g., "What are my top emission sources?")
- Click "Ask AI"

## Module Structure

```
carbon_footprint/
├── __init__.py
├── __manifest__.py
├── README.md
│
├── models/
│   ├── __init__.py
│   ├── carbon_emission.py          # Main emission records
│   ├── carbon_target.py             # Reduction targets
│   ├── supplier_rating.py           # Supplier sustainability
│   ├── carbon_report.py             # Generated reports
│   ├── gemini_api.py                # AI integration
│   ├── purchase_order.py            # PO extensions
│   ├── product_template.py          # Product extensions
│   ├── account_move.py              # Invoice extensions
│   └── hr_employee.py               # Employee commute
│
├── views/
│   ├── menus.xml                    # Menu structure
│   ├── carbon_emission_views.xml    # Emission views
│   ├── carbon_target_views.xml      # Target views
│   ├── supplier_rating_views.xml    # Supplier views
│   ├── carbon_report_views.xml      # Report views
│   ├── purchase_order_views.xml     # PO extensions
│   ├── product_views.xml            # Product extensions
│   └── dashboard_views.xml          # Dashboard
│
├── wizards/
│   ├── __init__.py
│   ├── ai_query_wizard.py           # AI chat interface
│   └── ai_query_wizard_views.xml
│
├── data/
│   ├── carbon_emission_factors.xml  # Pre-loaded factors
│   └── scheduled_actions.xml        # Cron jobs
│
├── security/
│   ├── carbon_security.xml          # Security groups
│   └── ir.model.access.csv          # Access rights
│
├── reports/
│   └── carbon_report_template.xml   # PDF report template
│
└── static/
    ├── description/
    │   └── icon.png
    └── src/
        ├── css/
        │   └── dashboard.css
        └── js/
            └── dashboard.js
```

## Key Models

### carbon.emission
Main model for tracking emissions. Each record = one emission event.

**Fields:**
- `date`: Emission date
- `emission_type`: electricity, fuel, transport, etc.
- `scope`: 1, 2, or 3
- `amount`: kg CO2e
- `source`: manual, purchase, invoice, API
- Links to PO, product, invoice, project

### carbon.target
Reduction goals and targets.

**Fields:**
- `baseline_emissions`: Starting point
- `target_emissions`: Goal
- `target_date`: Deadline
- `progress_percentage`: Auto-calculated

### sustainability.supplier.rating
Supplier sustainability scores.

**Fields:**
- `overall_score`: 0-100
- `carbon_score`, `social_score`, `governance_score`
- `certification_ids`: Many2many to certifications

### carbon.report
Generated reports with AI summaries.

**Fields:**
- `total_emissions`: Period total
- `scope1/2/3_emissions`: Breakdown
- `ai_summary`: AI-generated text
- `report_file`: PDF binary

## AI Integration

### Gemini API Methods

All AI methods are in `carbon.gemini.api` (AbstractModel):

```python
# Analyze purchase order
gemini.analyze_purchase_carbon(purchase_order)

# Analyze emission trends
gemini.analyze_emission_trends(emission_records)

# Generate ESG report
gemini.generate_esg_report(start_date, end_date, data_summary)

# Answer questions
gemini.answer_query(question, context_data)
```

### API Configuration
- Model: `gemini-pro`
- Temperature: 0.3-0.7 (depending on task)
- Max tokens: 2048
- Timeout: 30 seconds

## Security

### User Groups
- **All Internal Users**: Read emissions, factors
- **System Administrators**: Full access

### Access Control
- Defined in `security/ir.model.access.csv`
- Record rules in `security/carbon_security.xml`

## Scheduled Actions

### Check Target Achievement (Daily)
- Checks active targets
- Updates status to 'achieved' or 'failed'
- Enabled by default

### Generate Monthly Report (Monthly, 1st of month)
- Auto-creates report for previous month
- Disabled by default (enable in Settings → Technical → Automation)

## Customization

### Adding New Emission Types
Edit `models/carbon_emission.py`:
```python
emission_type = fields.Selection([
    ...
    ('your_type', 'Your Type'),
], ...)
```

### Adding New Emission Factors
- Go to Carbon Management → Emissions → Emission Factors
- Click Create
- Or add via XML in `data/carbon_emission_factors.xml`

### Customizing AI Prompts
Edit methods in `models/gemini_api.py` to adjust prompts.

## Troubleshooting

### API Key Error
**Problem**: "Gemini API key not configured!"

**Solution**: 
```
Settings → Technical → Parameters → System Parameters
Add: gemini.api.key = your_api_key
```

### No Emissions Showing
**Problem**: Dashboard is empty

**Solution**: Create emission records first. Go to All Emissions → Create.

### Carbon Not Calculating on PO
**Problem**: Purchase order shows 0 carbon

**Solution**: 
1. Add `carbon_per_unit` to products
2. Click "Analyze Carbon Impact" button on PO

### Module Won't Install
**Problem**: Dependency errors

**Solution**: Install required apps first:
```bash
# In Odoo Apps, search and install:
- Purchase Management
- Inventory
- Accounting
- Projects
- Employees
- CRM
```

## Best Practices

1. **Start Small**: Begin with manual entries to understand the system
2. **Use AI Wisely**: AI responses cost API calls - use for important decisions
3. **Set Realistic Targets**: Base targets on historical data
4. **Regular Reports**: Generate monthly reports to track trends
5. **Product Carbon Data**: Add carbon to products for automatic calculations
6. **Supplier Ratings**: Rate suppliers to make informed purchasing decisions

## Support & Contribution

- **Issues**: Report bugs or request features
- **Documentation**: Full documentation in project spec document
- **Updates**: Check for module updates regularly

## License

LGPL-3

## Credits

- **Developer**: Your Name
- **AI Integration**: Google Gemini API
- **Framework**: Odoo v19

---

**Happy Carbon Tracking! 🌍💚**