"""
Database models - defines the schema for the analytics dataset.
Uses SQLAlchemy ORM for type safety and portability.
"""
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

Base = declarative_base()


class Sale(Base):
    """
    Core sales fact table - records individual sales transactions.
    This is the primary table the AI agent will query against.
    """
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    product = Column(String(100), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    region = Column(String(50), nullable=False, index=True)
    country = Column(String(50), nullable=False)
    sales_rep = Column(String(100), nullable=False)
    revenue = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    discount_pct = Column(Float, default=0.0)
    cost = Column(Float, nullable=False)
    profit = Column(Float, nullable=False)
    channel = Column(String(50), nullable=False)  # online, retail, enterprise


class QueryMemory(Base):
    """
    Stores previous queries and their results for conversation memory.
    Enables the agent to reference past analyses.
    """
    __tablename__ = "query_memory"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), nullable=False, index=True)
    user_question = Column(Text, nullable=False)
    generated_sql = Column(Text)
    intent = Column(String(100))
    insight_summary = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


# Schema documentation exposed to the AI agent
# This is the "contract" the agent uses to generate valid SQL
SCHEMA_DESCRIPTION = """
TABLE: sales
COLUMNS:
  - id: INTEGER (primary key)
  - date: DATE (format: YYYY-MM-DD, range: 2022-01-01 to 2024-12-31)
  - product: VARCHAR (values: 'Laptop Pro', 'Tablet Air', 'Phone Max', 'Smart Watch', 
             'Wireless Buds', 'Monitor 4K', 'Keyboard Elite', 'Mouse Pro', 
             'Webcam HD', 'Speaker Boom')
  - category: VARCHAR (values: 'Computers', 'Mobile', 'Accessories', 'Audio', 'Peripherals')
  - region: VARCHAR (values: 'North America', 'Europe', 'Asia Pacific', 'Latin America', 'Middle East')
  - country: VARCHAR (e.g., 'USA', 'Germany', 'Japan', 'Brazil', 'UAE')
  - sales_rep: VARCHAR (name of the sales representative)
  - revenue: FLOAT (total revenue for this sale in USD)
  - quantity: INTEGER (number of units sold)
  - unit_price: FLOAT (price per unit in USD)
  - discount_pct: FLOAT (discount percentage, 0.0 to 0.4)
  - cost: FLOAT (cost of goods sold in USD)
  - profit: FLOAT (revenue - cost, can be negative)
  - channel: VARCHAR (values: 'Online', 'Retail', 'Enterprise')

USEFUL AGGREGATIONS:
  - profit_margin = (profit / revenue) * 100
  - avg_order_value = revenue / quantity

DATE FUNCTIONS (PostgreSQL):
  - EXTRACT(YEAR FROM date), EXTRACT(MONTH FROM date), EXTRACT(QUARTER FROM date)
  - DATE_TRUNC('month', date), DATE_TRUNC('quarter', date)
  - TO_CHAR(date, 'Month YYYY') for readable month names

ONLY USE THE sales TABLE. Do not reference any other tables.
"""

VALID_COLUMNS = {
    "id", "date", "product", "category", "region", "country",
    "sales_rep", "revenue", "quantity", "unit_price", "discount_pct",
    "cost", "profit", "channel"
}

VALID_PRODUCTS = {
    'Laptop Pro', 'Tablet Air', 'Phone Max', 'Smart Watch',
    'Wireless Buds', 'Monitor 4K', 'Keyboard Elite', 'Mouse Pro',
    'Webcam HD', 'Speaker Boom'
}

VALID_REGIONS = {
    'North America', 'Europe', 'Asia Pacific', 'Latin America', 'Middle East'
}

VALID_CATEGORIES = {'Computers', 'Mobile', 'Accessories', 'Audio', 'Peripherals'}
VALID_CHANNELS = {'Online', 'Retail', 'Enterprise'}


def get_engine():
    database_url = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/analytics_copilot")
    return create_engine(database_url)


def get_session_factory():
    engine = get_engine()
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    return engine
