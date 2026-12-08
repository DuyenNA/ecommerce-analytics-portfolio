"""
Load the cleaned extracts into a local SQLite warehouse and build the
analytics views that every downstream deliverable reads from.

Run after notebook 01 has produced data/processed/*.csv:
    python src/build_warehouse.py
Out:
    data/warehouse/ecommerce.db
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "warehouse" / "ecommerce.db"
VIEWS_SQL = ROOT / "sql" / "00_create_views.sql"

TABLES = {
    "dim_customers": "customers_clean.csv",
    "dim_products": "products_clean.csv",
    "fact_orders": "orders_clean.csv",
    "fact_order_items": "order_items_clean.csv",
    "fact_marketing_spend": "marketing_spend_clean.csv",
    "fact_web_sessions": "web_sessions_clean.csv",
}

INDEXES = [
    "CREATE INDEX IF NOT EXISTS ix_orders_customer ON fact_orders(customer_id)",
    "CREATE INDEX IF NOT EXISTS ix_orders_month    ON fact_orders(order_month)",
    "CREATE INDEX IF NOT EXISTS ix_items_order     ON fact_order_items(order_id)",
    "CREATE INDEX IF NOT EXISTS ix_items_product   ON fact_order_items(product_id)",
    "CREATE INDEX IF NOT EXISTS ix_spend_date      ON fact_marketing_spend(spend_date)",
    "CREATE INDEX IF NOT EXISTS ix_sessions_date   ON fact_web_sessions(session_date)",
]


def load_tables(conn: sqlite3.Connection) -> None:
    missing = [f for f in TABLES.values() if not (PROCESSED / f).exists()]
    if missing:
        sys.exit(
            "Missing cleaned files: " + ", ".join(missing) +
            "\nRun notebooks/01_data_audit_and_cleaning.ipynb first "
            "(or: scripts/run_all.sh)."
        )
    for table, filename in TABLES.items():
        df = pd.read_csv(PROCESSED / filename)
        df.to_sql(table, conn, if_exists="replace", index=False)
        print(f"  loaded {table:<24} {len(df):>8,} rows")
    for stmt in INDEXES:
        conn.execute(stmt)


def build_views(conn: sqlite3.Connection) -> None:
    conn.executescript(VIEWS_SQL.read_text())
    views = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name", conn)
    print("  views:", ", ".join(views["name"]))


def validate(conn: sqlite3.Connection) -> None:
    """Cheap guard rails - a broken join should fail loudly, not silently."""
    checks = {
        "order items without a parent order":
            "SELECT COUNT(*) FROM fact_order_items i "
            "LEFT JOIN fact_orders o ON o.order_id = i.order_id WHERE o.order_id IS NULL",
        "orders without a known customer":
            "SELECT COUNT(*) FROM fact_orders o "
            "LEFT JOIN dim_customers c ON c.customer_id = o.customer_id WHERE c.customer_id IS NULL",
        "order items without a known product":
            "SELECT COUNT(*) FROM fact_order_items i "
            "LEFT JOIN dim_products p ON p.product_id = i.product_id WHERE p.product_id IS NULL",
        "duplicate order ids":
            "SELECT COUNT(*) FROM (SELECT order_id FROM fact_orders GROUP BY order_id HAVING COUNT(*) > 1)",
        "orders with negative revenue":
            "SELECT COUNT(*) FROM v_order_revenue WHERE net_revenue < 0",
        "fully discounted orders (net revenue = 0)":
            "SELECT COUNT(*) FROM v_order_revenue WHERE net_revenue = 0",
    }
    print("\nData quality checks")
    failed = 0
    for label, sql in checks.items():
        n = conn.execute(sql).fetchone()[0]
        flag = "ok  " if n == 0 else "WARN"
        failed += n > 0
        print(f"  [{flag}] {label:<40} {n:>6,}")
    if failed:
        print("  -> warnings are expected only where notebook 01 documented them")


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    print(f"Building warehouse at {DB_PATH.relative_to(ROOT)}")
    with sqlite3.connect(DB_PATH) as conn:
        load_tables(conn)
        build_views(conn)
        validate(conn)
        months = pd.read_sql("SELECT MIN(order_month) a, MAX(order_month) b FROM fact_orders", conn)
        rev = pd.read_sql("SELECT ROUND(SUM(net_revenue),2) r FROM v_order_revenue WHERE order_status='completed'", conn)
    print(f"\nCovering {months.a[0]} .. {months.b[0]} | net revenue ${rev.r[0]:,.0f}")
    print("Warehouse ready.")


if __name__ == "__main__":
    main()
