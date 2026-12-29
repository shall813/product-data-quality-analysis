"""Streamlit Dashboard：上传商品数据，查看清洗结果和质量报告。"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.cleaning import clean_products, load_data
from src.database import QUERIES, run_queries, save_to_sqlite
from src.generate_data import generate
from src.report import build_report


ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="商品数据清洗与质量分析", page_icon="🧹", layout="wide")

st.title("🧹 商品数据清洗与质量分析")
st.caption("模拟电商场景：上传 Excel/CSV，自动识别缺失、重复、品牌/分类混乱和异常价格，并生成可追溯的问题日志。")

with st.sidebar:
    st.header("数据来源")
    uploaded = st.file_uploader("上传商品数据", type=["csv", "xlsx", "xls"])
    use_sample = st.button("使用模拟数据", type="primary")
    st.markdown("""
    **必需字段**：商品ID、商品名称、品牌、分类、价格  
    中文或英文字段名都可以。
    """)

raw = None
if uploaded is not None:
    try:
        raw = load_data(io.BytesIO(uploaded.getvalue()), filename=uploaded.name)
    except Exception as exc:
        st.error(f"文件读取失败：{exc}")
elif use_sample or "sample_raw" in st.session_state:
    if "sample_raw" not in st.session_state:
        st.session_state["sample_raw"] = generate()
    raw = st.session_state["sample_raw"]

if raw is None:
    st.info("先上传一份商品 Excel/CSV，或者点击左侧按钮使用模拟数据。")
    st.stop()

result = clean_products(raw)
cleaned, issues, summary = result.cleaned, result.issues, result.summary
before, after, score = summary["before"], summary["after"], summary["quality_score"]

# 写入临时 SQLite，Dashboard 中的分析表来自真实 SQL 查询。
db_path = ROOT / "data" / "processed" / "dashboard.db"
save_to_sqlite(cleaned, issues, db_path)
query_results = run_queries(db_path)

cols = st.columns(5)
cols[0].metric("原始记录", f"{before['rows']:,}")
cols[1].metric("清洗后记录", f"{after['rows']:,}", delta=f"-{after['removed_duplicates']:,} 重复")
cols[2].metric("问题日志", f"{after['issue_records']:,}")
cols[3].metric("价格填充", f"{after['price_imputed']:,}")
cols[4].metric("综合质量分", f"{score['overall']} / 100")

tab_overview, tab_compare, tab_issues, tab_sql, tab_download = st.tabs(
    ["质量总览", "清洗前后对比", "问题日志", "SQL 分析", "下载结果"]
)

with tab_overview:
    score_df = pd.DataFrame({
        "维度": ["完整性", "唯一性", "有效性", "一致性"],
        "分数": [score["completeness"], score["uniqueness"], score["validity"], score["consistency"]],
    })
    left, right = st.columns(2)
    left.plotly_chart(px.bar(score_df, x="维度", y="分数", range_y=[0, 100], text="分数"), use_container_width=True)
    category_df = query_results["category_share"]
    right.plotly_chart(px.pie(category_df, names="category", values="product_count", title="分类占比"), use_container_width=True)

    left, right = st.columns(2)
    brand_df = query_results["brand_distribution"].head(10)
    left.plotly_chart(px.bar(brand_df, x="brand", y="product_count", title="品牌商品数 TOP 10"), use_container_width=True)
    price_df = query_results["price_band"]
    right.plotly_chart(px.bar(price_df, x="price_band", y="product_count", title="价格带分布"), use_container_width=True)

with tab_compare:
    compare = pd.DataFrame([
        ["记录数", before["rows"], after["rows"]],
        ["品牌缺失/未知", before["missing_brand"], after["unknown_brand"]],
        ["分类缺失/未分类", before["missing_category"], after["unknown_category"]],
        ["无效价格", before["invalid_prices"], 0],
        ["重复记录", before["exact_duplicates"], after["removed_duplicates"]],
    ], columns=["指标", "清洗前", "清洗后/处理数"])
    st.dataframe(compare, use_container_width=True, hide_index=True)
    st.subheader("原始数据预览")
    st.dataframe(raw.head(20), use_container_width=True)
    st.subheader("清洗后数据预览")
    st.dataframe(cleaned.head(20), use_container_width=True)

with tab_issues:
    issue_types = ["全部"] + sorted(issues["issue_type"].unique().tolist()) if not issues.empty else ["全部"]
    selected = st.selectbox("按问题类型筛选", issue_types)
    shown = issues if selected == "全部" else issues[issues["issue_type"] == selected]
    st.dataframe(shown.head(500), use_container_width=True, hide_index=True)
    st.caption("最多预览 500 条；完整问题日志可在“下载结果”中导出。")

with tab_sql:
    for name, sql in QUERIES.items():
        st.subheader(name)
        st.code(sql.strip(), language="sql")
        st.dataframe(query_results[name], use_container_width=True, hide_index=True)

with tab_download:
    st.download_button(
        "下载清洗后 CSV",
        cleaned.to_csv(index=False, encoding="utf-8-sig"),
        "products_clean.csv",
        "text/csv",
    )
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        cleaned.to_excel(writer, sheet_name="products_clean", index=False)
        issues.to_excel(writer, sheet_name="quality_issues", index=False)
        result.removed_duplicates.to_excel(writer, sheet_name="removed_duplicates", index=False)
    st.download_button(
        "下载清洗结果 Excel（含问题日志）",
        excel_buffer.getvalue(),
        "products_clean.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    st.download_button(
        "下载数据质量报告 Markdown",
        build_report(summary, query_results),
        "data_quality_report.md",
        "text/markdown",
    )
