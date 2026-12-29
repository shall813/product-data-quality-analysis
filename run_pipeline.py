"""一键运行：生成/读取数据 -> 清洗 -> 入库 -> SQL 分析 -> 报告。"""

from __future__ import annotations

import json
from pathlib import Path

from src.cleaning import clean_products, load_data
from src.database import run_queries, save_to_sqlite
from src.generate_data import generate
from src.report import build_report


ROOT = Path(__file__).resolve().parent


def main() -> None:
    raw_csv = ROOT / "data" / "raw" / "products_raw.csv"
    if not raw_csv.exists():
        raw_csv.parent.mkdir(parents=True, exist_ok=True)
        data = generate()
        data.to_csv(raw_csv, index=False, encoding="utf-8-sig")
        data.to_excel(ROOT / "data" / "raw" / "products_raw.xlsx", index=False)

    raw = load_data(raw_csv)
    result = clean_products(raw)

    processed = ROOT / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    result.cleaned.to_csv(processed / "products_clean.csv", index=False, encoding="utf-8-sig")
    result.cleaned.to_excel(processed / "products_clean.xlsx", index=False)
    result.issues.to_csv(processed / "quality_issues.csv", index=False, encoding="utf-8-sig")
    result.removed_duplicates.to_csv(processed / "removed_duplicates.csv", index=False, encoding="utf-8-sig")

    db_path = processed / "products.db"
    save_to_sqlite(result.cleaned, result.issues, db_path)
    query_results = run_queries(db_path)
    for name, df in query_results.items():
        df.to_csv(processed / f"sql_{name}.csv", index=False, encoding="utf-8-sig")

    report = build_report(result.summary, query_results)
    reports = ROOT / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "data_quality_report.md").write_text(report, encoding="utf-8")
    (reports / "summary.json").write_text(
        json.dumps(result.summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(json.dumps(result.summary, ensure_ascii=False, indent=2))
    print(f"\n清洗结果：{processed / 'products_clean.csv'}")
    print(f"质量报告：{reports / 'data_quality_report.md'}")
    print(f"SQLite：{db_path}")


if __name__ == "__main__":
    main()
