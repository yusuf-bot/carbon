# -*- coding: utf-8 -*-
import random
from datetime import datetime, timedelta
from odoo import api, SUPERUSER_ID

def generate_demo_data(env):
    """Generate random carbon data"""
    
    # 1. Create 10 products with carbon data
    products = []
    for i in range(10):
        product = env['product.product'].create({
            'name': f'Eco Product {i+1}',
            'list_price': random.uniform(10, 500),
            'carbon_per_unit': random.uniform(0.5, 50),
            'recyclability_percentage': random.uniform(20, 95),
            'is_eco_friendly': random.choice([True, False]),
        })
        products.append(product)
    
    # 2. Create 3 suppliers with ratings
    suppliers = []
    for i in range(3):
        supplier = env['res.partner'].create({
            'name': f'Green Supplier {i+1}',
            'supplier_rank': 1,
            'sustainability_rating': random.uniform(60, 95),
        })
        suppliers.append(supplier)
        
        # Create supplier rating
        env['sustainability.supplier.rating'].create({
            'supplier_id': supplier.id,
            'overall_score': random.uniform(60, 95),
            'carbon_score': random.uniform(60, 95),
        })
    
    # 3. Create 100 emissions
    emission_types = ['electricity', 'natural_gas', 'fuel_diesel', 'transport', 'waste']
    scopes = ['1', '2', '3']
    
    for i in range(100):
        date = datetime.today() - timedelta(days=random.randint(0, 365))
        env['carbon.emission'].create({
            'date': date,
            'emission_type': random.choice(emission_types),
            'scope': random.choice(scopes),
            'amount': random.uniform(10, 1000),
            'source': 'manual',
            'product_id': random.choice(products).id if random.random() > 0.5 else False,
        })
    
    # 4. Create 5 purchase orders
    for i in range(5):
        po = env['purchase.order'].create({
            'partner_id': random.choice(suppliers).id,
            'order_line': [(0, 0, {
                'product_id': random.choice(products).id,
                'product_qty': random.randint(1, 100),
                'price_unit': random.uniform(10, 200),
            })],
        })
    
    print("✅ Demo data created successfully!")