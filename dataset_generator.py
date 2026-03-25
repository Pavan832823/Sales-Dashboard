"""
Sales Dataset Generator
Generates 8,000 rows of synthetic sales data
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

# ── Configuration ────────────────────────────────────────────────────────────
N_ROWS = 8000
START_DATE = datetime(2022, 1, 1)
END_DATE   = datetime(2024, 12, 31)

PRODUCTS = {
    "Electronics": [
        ("Laptop Pro X1",        1299.99),
        ("Wireless Headphones",   199.99),
        ("Smart Monitor 27\"",    449.99),
        ("Mechanical Keyboard",    89.99),
        ("USB-C Hub 7-in-1",       49.99),
        ("Webcam 4K",              129.99),
    ],
    "Software": [
        ("CRM Suite Annual",      599.99),
        ("Analytics Platform",    899.99),
        ("Security Suite",        299.99),
        ("Project Manager Pro",   199.99),
        ("Cloud Storage 1TB",      99.99),
    ],
    "Office Supplies": [
        ("Ergonomic Chair",       399.99),
        ("Standing Desk",         699.99),
        ("Whiteboard 48x36",       79.99),
        ("Printer Ink Bundle",     34.99),
        ("Cable Management Kit",   24.99),
    ],
    "Services": [
        ("IT Consulting (hr)",    150.00),
        ("Data Migration Pkg",    1200.00),
        ("Training Workshop",     500.00),
        ("Support Contract",      299.99),
        ("Setup & Installation",  199.99),
    ],
    "Networking": [
        ("Enterprise Router",     799.99),
        ("Managed Switch 24pt",   499.99),
        ("Access Point Wi-Fi 6",  249.99),
        ("Network Cable 500ft",    89.99),
        ("Firewall Appliance",   1199.99),
    ],
}

REGIONS = {
    "North": 0.22,
    "South": 0.20,
    "East":  0.25,
    "West":  0.21,
    "Central": 0.12,
}

SALESPERSONS = [
    ("Alice Johnson",   "North"),
    ("Bob Martinez",    "North"),
    ("Carol Davis",     "South"),
    ("David Wilson",    "South"),
    ("Emma Thompson",   "East"),
    ("Frank Lee",       "East"),
    ("Grace Kim",       "West"),
    ("Henry Brown",     "West"),
    ("Isabella Chen",   "Central"),
    ("James Taylor",    "Central"),
    ("Karen Anderson",  "East"),
    ("Leo Garcia",      "South"),
    ("Mia Robinson",    "North"),
    ("Noah Harris",     "West"),
    ("Olivia White",    "Central"),
]

DEAL_STATUS_WEIGHTS = [0.68, 0.32]   # Won / Lost


# ── Helpers ──────────────────────────────────────────────────────────────────

def random_date(start: datetime, end: datetime) -> datetime:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


def seasonal_multiplier(dt: datetime) -> float:
    """Higher sales in Q4 and mid-year."""
    month = dt.month
    if month in (11, 12):   return 1.40
    if month in (6, 7):     return 1.15
    if month in (1, 2):     return 0.80
    return 1.00


def growth_multiplier(dt: datetime) -> float:
    """Simulate year-over-year growth ~15 %."""
    year_delta = dt.year - 2022
    return 1.0 + (year_delta * 0.15)


# ── Generator ────────────────────────────────────────────────────────────────

def generate_dataset(n: int = N_ROWS) -> pd.DataFrame:
    records = []
    category_list = list(PRODUCTS.keys())

    for i in range(1, n + 1):
        order_date = random_date(START_DATE, END_DATE)

        # Category weighted toward Electronics & Software
        category = random.choices(
            category_list,
            weights=[0.30, 0.25, 0.15, 0.15, 0.15],
        )[0]

        product_name, base_price = random.choice(PRODUCTS[category])

        # Salesperson & region
        sp_name, sp_region = random.choice(SALESPERSONS)

        # Quantity
        if category == "Services":
            quantity = random.randint(1, 5)
        elif base_price > 500:
            quantity = random.randint(1, 3)
        else:
            quantity = random.randint(1, 10)

        # Price with small random fluctuation
        unit_price = round(base_price * random.uniform(0.92, 1.08), 2)

        # Revenue with seasonal + growth adjustments
        multiplier = seasonal_multiplier(order_date) * growth_multiplier(order_date)
        revenue = round(unit_price * quantity * multiplier, 2)

        # Deal status
        deal_status = random.choices(["Won", "Lost"], weights=DEAL_STATUS_WEIGHTS)[0]
        if deal_status == "Lost":
            revenue = 0.0

        # Sales target (±20 % of actual revenue benchmark)
        base_target = unit_price * quantity * 1.1
        sales_target = round(base_target * random.uniform(0.85, 1.20), 2)

        records.append({
            "Order_ID":       f"ORD-{i:06d}",
            "Order_Date":     order_date.strftime("%Y-%m-%d"),
            "Product_Name":   product_name,
            "Product_Category": category,
            "Region":         sp_region,
            "Salesperson":    sp_name,
            "Quantity":       quantity,
            "Unit_Price":     unit_price,
            "Total_Revenue":  revenue,
            "Deal_Status":    deal_status,
            "Sales_Target":   sales_target,
        })

    df = pd.DataFrame(records)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    return df


# ── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    print(f"Generating {N_ROWS} rows …")
    df = generate_dataset(N_ROWS)
    out_path = "data/sales_data.csv"
    df.to_csv(out_path, index=False)
    print(f"✅  Saved → {out_path}")
    print(f"   Shape : {df.shape}")
    print(f"   Date range : {df['Order_Date'].min().date()} → {df['Order_Date'].max().date()}")
    print(df.describe(include="all").T[["count", "unique", "top", "freq"]].dropna(how="all").to_string())
