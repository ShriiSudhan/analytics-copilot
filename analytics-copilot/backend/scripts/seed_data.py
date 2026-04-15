"""
Seeds the PostgreSQL database with realistic business data.
Run once: python scripts/seed_data.py

Data characteristics:
- 3 years of daily sales data (2022-2024)
- Seasonal patterns (Q4 peaks, summer dips)
- Regional variation
- Intentional anomalies for detection testing
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

import random
import numpy as np
from datetime import date, timedelta
from faker import Faker
from sqlalchemy.orm import Session

from app.models.database import init_db, get_session_factory, Sale, QueryMemory

fake = Faker()
random.seed(42)
np.random.seed(42)

# Product catalog with realistic pricing and margins
PRODUCTS = {
    'Laptop Pro':      {'category': 'Computers',   'base_price': 1299, 'cost_ratio': 0.62, 'weight': 20},
    'Tablet Air':      {'category': 'Computers',   'base_price': 699,  'cost_ratio': 0.58, 'weight': 15},
    'Phone Max':       {'category': 'Mobile',      'base_price': 999,  'cost_ratio': 0.55, 'weight': 25},
    'Smart Watch':     {'category': 'Mobile',      'base_price': 399,  'cost_ratio': 0.50, 'weight': 12},
    'Wireless Buds':   {'category': 'Audio',       'base_price': 199,  'cost_ratio': 0.45, 'weight': 18},
    'Monitor 4K':      {'category': 'Peripherals', 'base_price': 549,  'cost_ratio': 0.60, 'weight': 10},
    'Keyboard Elite':  {'category': 'Peripherals', 'base_price': 149,  'cost_ratio': 0.40, 'weight': 8},
    'Mouse Pro':       {'category': 'Accessories', 'base_price': 79,   'cost_ratio': 0.38, 'weight': 14},
    'Webcam HD':       {'category': 'Accessories', 'base_price': 129,  'cost_ratio': 0.52, 'weight': 6},
    'Speaker Boom':    {'category': 'Audio',       'base_price': 249,  'cost_ratio': 0.48, 'weight': 9},
}

REGIONS = {
    'North America': {
        'countries': ['USA', 'Canada', 'Mexico'],
        'weight': 35,
        'growth_rate': 0.12,
    },
    'Europe': {
        'countries': ['Germany', 'UK', 'France', 'Netherlands', 'Spain'],
        'weight': 30,
        'growth_rate': 0.08,
    },
    'Asia Pacific': {
        'countries': ['Japan', 'Australia', 'Singapore', 'India', 'South Korea'],
        'weight': 25,
        'growth_rate': 0.20,
    },
    'Latin America': {
        'countries': ['Brazil', 'Argentina', 'Colombia', 'Chile'],
        'weight': 6,
        'growth_rate': 0.15,
    },
    'Middle East': {
        'countries': ['UAE', 'Saudi Arabia', 'Israel'],
        'weight': 4,
        'growth_rate': 0.18,
    },
}

CHANNELS = ['Online', 'Retail', 'Enterprise']
CHANNEL_WEIGHTS = [0.45, 0.35, 0.20]

# Sales reps per region
SALES_REPS = {
    'North America': ['Alex Johnson', 'Sarah Mitchell', 'David Chen', 'Emma Rodriguez', 'Michael Torres'],
    'Europe': ['Klaus Weber', 'Sophie Laurent', 'James Harris', 'Anna Kowalski', 'Marco Rossi'],
    'Asia Pacific': ['Yuki Tanaka', 'Priya Sharma', 'Wei Liu', 'Min-jun Kim', 'Hannah Park'],
    'Latin America': ['Carlos Mendez', 'Isabella Santos', 'Diego Vargas', 'Valentina Cruz'],
    'Middle East': ['Omar Al-Rashid', 'Fatima Hassan', 'Ravi Nair'],
}


def seasonal_multiplier(d: date) -> float:
    """Apply realistic seasonal patterns to revenue."""
    month = d.month
    # Q4 surge (holiday shopping)
    if month == 11: return 1.35
    if month == 12: return 1.55
    # Back to school August/September
    if month in [8, 9]: return 1.15
    # Summer dip
    if month in [6, 7]: return 0.85
    # Post-holiday dip
    if month == 1: return 0.80
    return 1.0


def year_growth_multiplier(d: date, growth_rate: float) -> float:
    """Apply year-over-year growth."""
    base_year = 2022
    years_elapsed = (d.year - base_year) + (d.month - 1) / 12
    return (1 + growth_rate) ** years_elapsed


def generate_sales_records(num_records: int = 15000) -> list[Sale]:
    """Generate realistic sales records with patterns and anomalies."""
    records = []
    
    start_date = date(2022, 1, 1)
    end_date = date(2024, 12, 31)
    total_days = (end_date - start_date).days
    
    product_names = list(PRODUCTS.keys())
    product_weights = [PRODUCTS[p]['weight'] for p in product_names]
    region_names = list(REGIONS.keys())
    region_weights = [REGIONS[r]['weight'] for r in region_names]
    
    anomaly_months = [
        (date(2023, 3, 1), date(2023, 3, 31), 'Phone Max', 0.4),   # March 2023 Phone Max slump
        (date(2024, 7, 1), date(2024, 7, 31), None, 1.6),            # July 2024 general spike
        (date(2022, 11, 1), date(2022, 11, 30), 'Laptop Pro', 1.8), # Nov 2022 Laptop Pro boom
    ]
    
    for _ in range(num_records):
        # Random date weighted towards recent
        day_offset = int(np.random.beta(2, 1.5) * total_days)
        d = start_date + timedelta(days=day_offset)
        
        # Select product and region
        product_name = random.choices(product_names, weights=product_weights)[0]
        region_name = random.choices(region_names, weights=region_weights)[0]
        
        product = PRODUCTS[product_name]
        region = REGIONS[region_name]
        country = random.choice(region['countries'])
        sales_rep = random.choice(SALES_REPS[region_name])
        channel = random.choices(CHANNELS, weights=CHANNEL_WEIGHTS)[0]
        
        # Base quantity
        quantity = max(1, int(np.random.lognormal(1.2, 0.8)))
        if channel == 'Enterprise':
            quantity = max(5, quantity * random.randint(3, 15))
        
        # Price with small variation
        unit_price = product['base_price'] * random.uniform(0.95, 1.08)
        
        # Discount based on channel and quantity
        if channel == 'Enterprise' or quantity > 20:
            discount_pct = random.uniform(0.10, 0.25)
        elif channel == 'Retail':
            discount_pct = random.uniform(0.0, 0.15)
        else:
            discount_pct = random.uniform(0.0, 0.10)
        
        # Apply seasonal and growth factors
        seasonal = seasonal_multiplier(d)
        growth = year_growth_multiplier(d, region['growth_rate'])
        
        # Check anomaly windows
        anomaly_factor = 1.0
        for start, end, affected_product, factor in anomaly_months:
            if start <= d <= end:
                if affected_product is None or affected_product == product_name:
                    anomaly_factor = factor
        
        # Calculate revenue
        effective_price = unit_price * (1 - discount_pct)
        base_revenue = effective_price * quantity
        revenue = base_revenue * seasonal * growth * anomaly_factor * random.uniform(0.92, 1.08)
        
        cost = revenue * product['cost_ratio'] * random.uniform(0.95, 1.05)
        profit = revenue - cost
        
        records.append(Sale(
            date=d,
            product=product_name,
            category=product['category'],
            region=region_name,
            country=country,
            sales_rep=sales_rep,
            revenue=round(revenue, 2),
            quantity=quantity,
            unit_price=round(unit_price, 2),
            discount_pct=round(discount_pct, 3),
            cost=round(cost, 2),
            profit=round(profit, 2),
            channel=channel,
        ))
    
    return records


def seed():
    print("🌱 Initializing database schema...")
    engine = init_db()
    
    SessionLocal = get_session_factory()
    db: Session = SessionLocal()
    
    try:
        existing = db.query(Sale).count()
        if existing > 0:
            print(f"✅ Database already has {existing:,} records. Skipping seed.")
            return
        
        print("📊 Generating 15,000 realistic sales records...")
        records = generate_sales_records(15000)
        
        print("💾 Inserting records in batches...")
        batch_size = 1000
        for i in range(0, len(records), batch_size):
            db.bulk_save_objects(records[i:i+batch_size])
            db.commit()
            print(f"   ✓ Inserted {min(i+batch_size, len(records)):,}/{len(records):,}")
        
        # Verify
        count = db.query(Sale).count()
        total_revenue = db.execute(
            __import__('sqlalchemy').text("SELECT SUM(revenue) FROM sales")
        ).scalar()
        
        print(f"\n✅ Seeding complete!")
        print(f"   Records: {count:,}")
        print(f"   Total Revenue: ${total_revenue:,.0f}")
        
    finally:
        db.close()


if __name__ == "__main__":
    seed()
