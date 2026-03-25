"""
database/db_setup.py
Creates SQLite database and loads sales_data.csv into it.
Also exposes helper query functions used by app.py.
"""

import sqlite3
import os
import pandas as pd

DB_PATH   = os.path.join(os.path.dirname(__file__), "sales_database.db")
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "sales_data.csv")


# ── Schema ───────────────────────────────────────────────────────────────────

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS sales_data (
    order_id        TEXT PRIMARY KEY,
    order_date      TEXT NOT NULL,
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    region          TEXT NOT NULL,
    salesperson     TEXT NOT NULL,
    quantity        INTEGER NOT NULL,
    unit_price      REAL NOT NULL,
    revenue         REAL NOT NULL,
    deal_status     TEXT NOT NULL,
    sales_target    REAL NOT NULL
);
"""


# ── Init ─────────────────────────────────────────────────────────────────────

def init_db(force: bool = False) -> None:
    """Create database and populate from CSV if not already done."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute(CREATE_TABLE)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM sales_data")
    count = cur.fetchone()[0]

    if count == 0 or force:
        df = pd.read_csv(DATA_PATH, parse_dates=["Order_Date"])
        df.columns = [c.lower().replace(" ", "_") for c in df.columns]
        df = df.rename(columns={
            "total_revenue":     "revenue",
            "product_category":  "category",
        })
        df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")
        df.to_sql("sales_data", conn, if_exists="replace", index=False)
        print(f"✅  Loaded {len(df):,} rows into {DB_PATH}")
    else:
        print(f"ℹ️   Database already has {count:,} rows — skipping import.")

    conn.close()


# ── Query helpers ────────────────────────────────────────────────────────────

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def query_df(sql: str, params: tuple = ()) -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_kpis(filters: dict | None = None) -> dict:
    where, params = _build_where(filters)
    sql = f"""
        SELECT
            SUM(revenue)                                      AS total_revenue,
            COUNT(order_id)                                   AS total_orders,
            SUM(CASE WHEN deal_status='Won' THEN 1 ELSE 0 END) AS won_deals,
            COUNT(order_id)                                   AS total_deals,
            AVG(CASE WHEN deal_status='Won' THEN revenue END) AS avg_deal_value,
            SUM(sales_target)                                 AS total_target
        FROM sales_data {where}
    """
    df = query_df(sql, params)
    row = df.iloc[0]
    total_revenue  = float(row["total_revenue"] or 0)
    won_deals      = int(row["won_deals"]  or 0)
    total_deals    = int(row["total_deals"] or 0)
    avg_deal_value = float(row["avg_deal_value"] or 0)
    total_target   = float(row["total_target"] or 0)
    return {
        "total_revenue":    round(total_revenue, 2),
        "total_orders":     int(row["total_orders"]),
        "won_deals":        won_deals,
        "conversion_rate":  round(won_deals / total_deals * 100, 1) if total_deals else 0,
        "avg_deal_value":   round(avg_deal_value, 2),
        "total_target":     round(total_target, 2),
        "target_achievement": round(total_revenue / total_target * 100, 1) if total_target else 0,
    }


def get_monthly_trend(filters: dict | None = None) -> pd.DataFrame:
    where, params = _build_where(filters)
    sql = f"""
        SELECT
            strftime('%Y-%m', order_date) AS month,
            SUM(revenue)   AS revenue,
            COUNT(order_id) AS orders,
            SUM(CASE WHEN deal_status='Won' THEN 1 ELSE 0 END) AS won
        FROM sales_data {where}
        GROUP BY month ORDER BY month
    """
    return query_df(sql, params)


def get_revenue_by_region(filters: dict | None = None) -> pd.DataFrame:
    where, params = _build_where(filters)
    sql = f"""
        SELECT region, SUM(revenue) AS revenue, COUNT(order_id) AS orders
        FROM sales_data {where}
        GROUP BY region ORDER BY revenue DESC
    """
    return query_df(sql, params)


def get_revenue_by_category(filters: dict | None = None) -> pd.DataFrame:
    where, params = _build_where(filters)
    sql = f"""
        SELECT category, SUM(revenue) AS revenue, COUNT(order_id) AS orders
        FROM sales_data {where}
        GROUP BY category ORDER BY revenue DESC
    """
    return query_df(sql, params)


def get_salesperson_performance(filters: dict | None = None) -> pd.DataFrame:
    where, params = _build_where(filters)
    sql = f"""
        SELECT
            salesperson,
            region,
            SUM(revenue)  AS revenue,
            SUM(sales_target) AS target,
            SUM(CASE WHEN deal_status='Won' THEN 1 ELSE 0 END) AS won,
            COUNT(order_id) AS total_deals
        FROM sales_data {where}
        GROUP BY salesperson, region ORDER BY revenue DESC
    """
    df = query_df(sql, params)
    df["achievement"] = (df["revenue"] / df["target"] * 100).round(1)
    df["win_rate"]    = (df["won"] / df["total_deals"] * 100).round(1)
    return df


def get_top_products(filters: dict | None = None, n: int = 10) -> pd.DataFrame:
    where, params = _build_where(filters)
    sql = f"""
        SELECT product_name, category, SUM(revenue) AS revenue,
               SUM(quantity) AS units_sold
        FROM sales_data {where}
        GROUP BY product_name, category ORDER BY revenue DESC LIMIT {n}
    """
    return query_df(sql, params)


def get_filter_options() -> dict:
    regions    = query_df("SELECT DISTINCT region FROM sales_data ORDER BY region")["region"].tolist()
    categories = query_df("SELECT DISTINCT category FROM sales_data ORDER BY category")["category"].tolist()
    persons    = query_df("SELECT DISTINCT salesperson FROM sales_data ORDER BY salesperson")["salesperson"].tolist()
    years      = query_df("SELECT DISTINCT strftime('%Y', order_date) AS y FROM sales_data ORDER BY y")["y"].tolist()
    return {"regions": regions, "categories": categories, "salespersons": persons, "years": years}


def get_raw_sample(n: int = 200) -> pd.DataFrame:
    return query_df(f"SELECT * FROM sales_data ORDER BY order_date DESC LIMIT {n}")


# ── Internal ─────────────────────────────────────────────────────────────────

def _build_where(filters: dict | None) -> tuple[str, tuple]:
    if not filters:
        return "", ()
    clauses, params = [], []
    if filters.get("region"):
        clauses.append("region = ?");     params.append(filters["region"])
    if filters.get("category"):
        clauses.append("category = ?");   params.append(filters["category"])
    if filters.get("salesperson"):
        clauses.append("salesperson = ?"); params.append(filters["salesperson"])
    if filters.get("year"):
        clauses.append("strftime('%Y', order_date) = ?"); params.append(filters["year"])
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, tuple(params)


# ── CLI ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    init_db(force=True)
    print(get_kpis())
