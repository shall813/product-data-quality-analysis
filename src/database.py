"""把清洗结果写入 SQLite，并执行可复用的 SQL 分析。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


QUERIES = {
    "category_share": """
        SELECT category,
               COUNT(*) AS product_count,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
               ROUND(AVG(price_clean), 2) AS avg_price,
               SUM(sales) AS total_sales
        FROM products_clean
        GROUP BY category
        ORDER BY product_count DESC
    """,
    "brand_distribution": """
        SELECT brand,
               COUNT(*) AS product_count,
               ROUND(AVG(price_clean), 2) AS avg_price,
               ROUND(AVG(rating), 2) AS avg_rating,
               SUM(sales) AS total_sales
        FROM products_clean
        GROUP BY brand
        ORDER BY product_count DESC
        LIMIT 15
    """,
    "price_band": """
        SELECT CASE
                   WHEN price_clean < 100 THEN '0-99'
                   WHEN price_clean < 300 THEN '100-299'
                   WHEN price_clean < 1000 THEN '300-999'
                   WHEN price_clean < 3000 THEN '1000-2999'
                   ELSE '3000+'
               END AS price_band,
               COUNT(*) AS product_count,
               SUM(sales) AS total_sales
        FROM products_clean
        GROUP BY price_band
        ORDER BY MIN(price_clean)
    """,
    "quality_issues": """
        SELECT field, issue_type, COUNT(*) AS issue_count
        FROM quality_issues
        GROUP BY field, issue_type
        ORDER BY issue_count DESC
    """,
    "top_products": """
        SELECT product_id, product_name, brand, category, price_clean, sales, rating
        FROM products_clean
        ORDER BY sales DESC
        LIMIT 20
    """,
}


def save_to_sqlite(cleaned: pd.DataFrame, issues: pd.DataFrame, db_path: str | Path) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cleaned.to_sql("products_clean", conn, if_exists="replace", index=False)
        issues.to_sql("quality_issues", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_products_category ON products_clean(category)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_products_brand ON products_clean(brand)")


def run_queries(db_path: str | Path) -> dict[str, pd.DataFrame]:
    with sqlite3.connect(db_path) as conn:
        return {name: pd.read_sql_query(sql, conn) for name, sql in QUERIES.items()}
