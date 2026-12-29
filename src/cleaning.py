"""商品数据清洗与质量评估核心逻辑。"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = ["product_id", "product_name", "brand", "category", "price"]

COLUMN_ALIASES = {
    "商品id": "product_id", "商品编号": "product_id", "sku": "product_id",
    "商品名称": "product_name", "商品名": "product_name",
    "品牌": "brand", "品牌名称": "brand",
    "分类": "category", "商品分类": "category", "类目": "category",
    "价格": "price", "售价": "price", "库存": "stock", "销量": "sales",
    "评分": "rating", "创建时间": "created_at", "更新时间": "updated_at", "来源": "source",
}

BRAND_ALIASES = {
    "apple": "Apple", "苹果": "Apple", "iphone": "Apple",
    "huawei": "华为", "华为": "华为", "xiaomi": "小米", "小米": "小米", "mi": "小米",
    "samsung": "三星", "三星": "三星", "sony": "索尼", "索尼": "索尼",
    "nike": "Nike", "耐克": "Nike", "adidas": "adidas", "阿迪达斯": "adidas",
    "uniqlo": "优衣库", "优衣库": "优衣库", "dyson": "戴森", "戴森": "戴森",
    "philips": "飞利浦", "飞利浦": "飞利浦", "midea": "美的", "美的": "美的",
    "haier": "海尔", "海尔": "海尔", "lancome": "兰蔻", "兰蔻": "兰蔻",
    "l'oreal": "欧莱雅", "欧莱雅": "欧莱雅",
    "雀巢": "雀巢", "三只松鼠": "三只松鼠", "伊利": "伊利",
    "无印良品": "无印良品", "宜家": "宜家", "贝亲": "贝亲",
    "帮宝适": "帮宝适", "迪卡侬": "迪卡侬", "李宁": "李宁",
}

CATEGORY_ALIASES = {
    "手机": "手机数码", "数码": "手机数码", "电子产品": "手机数码", "3c": "手机数码",
    "家电": "家用电器", "小家电": "家用电器", "大家电": "家用电器",
    "服饰": "服饰鞋包", "服装": "服饰鞋包", "鞋包": "服饰鞋包",
    "美妆": "美妆个护", "个护": "美妆个护", "化妆品": "美妆个护",
    "食品": "食品饮料", "零食": "食品饮料", "饮料": "食品饮料",
    "家居": "家居生活", "日用品": "家居生活", "母婴": "母婴用品",
    "运动": "运动户外", "户外": "运动户外",
}

CATEGORY_KEYWORDS = {
    "手机数码": ["手机", "耳机", "平板", "电脑", "键盘", "鼠标", "充电器", "相机", "手表"],
    "家用电器": ["冰箱", "洗衣机", "空调", "电视", "吹风机", "吸尘器", "电饭煲", "空气炸锅"],
    "服饰鞋包": ["外套", "卫衣", "衬衫", "长裤", "运动鞋", "背包", "连衣裙", "羽绒服"],
    "美妆个护": ["口红", "粉底", "精华", "面霜", "洗发水", "防晒", "香水", "面膜"],
    "食品饮料": ["咖啡", "坚果", "饼干", "牛奶", "茶包", "巧克力", "燕麦", "果汁"],
    "家居生活": ["台灯", "收纳盒", "床单", "水杯", "香薰", "椅子", "毛巾", "拖鞋"],
    "母婴用品": ["奶瓶", "纸尿裤", "婴儿", "儿童水杯", "辅食", "湿巾"],
    "运动户外": ["瑜伽垫", "哑铃", "帐篷", "登山杖", "骑行", "跳绳", "泳镜"],
}

MISSING_TOKENS = {"", "nan", "none", "null", "n/a", "na", "-", "--", "未知", "暂无", "无"}


@dataclass
class CleaningResult:
    cleaned: pd.DataFrame
    issues: pd.DataFrame
    removed_duplicates: pd.DataFrame
    summary: dict


def normalize_text(value: object) -> str:
    if pd.isna(value):
        return ""
    text = unicodedata.normalize("NFKC", str(value)).strip()
    text = re.sub(r"[\[\]【】★☆♥♡!！~～]+", " ", text)
    text = re.sub(r"(热卖|爆款|推荐|新品|限时|特价|包邮|官方正品)", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" -_/|")


def is_missing(value: object) -> bool:
    return normalize_text(value).lower() in MISSING_TOKENS


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    renamed = {}
    for col in result.columns:
        key = normalize_text(col).lower().replace(" ", "")
        renamed[col] = COLUMN_ALIASES.get(key, normalize_text(col).lower().replace(" ", "_"))
    result = result.rename(columns=renamed)
    missing = [c for c in REQUIRED_COLUMNS if c not in result.columns]
    if missing:
        raise ValueError(f"缺少必需字段：{', '.join(missing)}。必需字段为 {REQUIRED_COLUMNS}")
    return result


def load_data(path_or_file: str | Path | BinaryIO, filename: str | None = None) -> pd.DataFrame:
    name = filename or str(path_or_file)
    suffix = Path(name).suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(path_or_file, dtype=object, keep_default_na=False)
    elif suffix in {".xlsx", ".xls"}:
        df = pd.read_excel(path_or_file, dtype=object).fillna("")
    else:
        raise ValueError("仅支持 CSV、XLSX、XLS 文件")
    return standardize_columns(df)


def parse_price(value: object) -> float:
    if pd.isna(value):
        return np.nan
    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)
    text = unicodedata.normalize("NFKC", str(value))
    text = text.replace(",", "").replace("¥", "").replace("￥", "").replace("元", "").strip()
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(match.group()) if match else np.nan


def infer_brand(name: str, brand: str) -> tuple[str, str]:
    brand_norm = normalize_text(brand)
    key = brand_norm.lower()
    if not is_missing(brand_norm):
        return BRAND_ALIASES.get(key, brand_norm), "brand_alias" if key in BRAND_ALIASES else "original"
    lower_name = name.lower()
    for alias, canonical in BRAND_ALIASES.items():
        if alias.lower() in lower_name:
            return canonical, "inferred_from_name"
    return "未知品牌", "unknown"


def infer_category(name: str, category: str) -> tuple[str, str]:
    category_norm = normalize_text(category)
    key = category_norm.lower()
    if not is_missing(category_norm):
        return CATEGORY_ALIASES.get(key, category_norm), "category_alias" if key in CATEGORY_ALIASES else "original"
    for canonical, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in name for keyword in keywords):
            return canonical, "inferred_from_name"
    return "未分类", "unknown"


def _issue(issues, row_id, field, issue_type, original, cleaned, action):
    issues.append({
        "product_id": row_id,
        "field": field,
        "issue_type": issue_type,
        "original_value": "" if pd.isna(original) else str(original),
        "cleaned_value": "" if pd.isna(cleaned) else str(cleaned),
        "action": action,
    })


def profile_data(df: pd.DataFrame) -> dict:
    prices = df["price"].map(parse_price)
    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "missing_cells": int(df.replace(r"^\s*$", np.nan, regex=True).isna().sum().sum()),
        "missing_brand": int(df["brand"].map(is_missing).sum()),
        "missing_category": int(df["category"].map(is_missing).sum()),
        "exact_duplicates": int(df.duplicated().sum()),
        "duplicate_product_ids": int(df.duplicated(subset=["product_id"], keep=False).sum()),
        "invalid_prices": int((prices.isna() | (prices <= 0)).sum()),
        "extreme_prices": int((prices > 100_000).sum()),
    }


def clean_products(raw: pd.DataFrame) -> CleaningResult:
    df = standardize_columns(raw)
    before = profile_data(df)
    issues: list[dict] = []
    work = df.copy()
    work["_source_row"] = np.arange(1, len(work) + 1)
    work["product_id"] = work["product_id"].map(normalize_text)
    work["product_name_raw"] = work["product_name"]
    work["product_name"] = work["product_name"].map(normalize_text)

    for _, row in work.iterrows():
        if normalize_text(row["product_name_raw"]) != row["product_name"]:
            _issue(issues, row["product_id"], "product_name", "name_normalized",
                   row["product_name_raw"], row["product_name"], "统一空白、全半角与促销符号")
        if not row["product_name"]:
            _issue(issues, row["product_id"], "product_name", "missing_name",
                   row["product_name_raw"], "", "保留记录并标记，需人工补充")

    brand_results = [infer_brand(n, b) for n, b in zip(work["product_name"], work["brand"])]
    work["brand_raw"] = work["brand"]
    work["brand"] = [x[0] for x in brand_results]
    work["brand_source"] = [x[1] for x in brand_results]
    for _, row in work.iterrows():
        if row["brand_source"] != "original":
            _issue(issues, row["product_id"], "brand", row["brand_source"],
                   row["brand_raw"], row["brand"], "按品牌字典统一或从商品名推断")

    category_results = [infer_category(n, c) for n, c in zip(work["product_name"], work["category"])]
    work["category_raw"] = work["category"]
    work["category"] = [x[0] for x in category_results]
    work["category_source"] = [x[1] for x in category_results]
    for _, row in work.iterrows():
        if row["category_source"] != "original":
            _issue(issues, row["product_id"], "category", row["category_source"],
                   row["category_raw"], row["category"], "按分类字典统一或从商品名推断")

    work["price_raw"] = work["price"]
    work["price"] = work["price"].map(parse_price)
    work["price_issue"] = ""
    invalid = work["price"].isna() | (work["price"] <= 0)
    work.loc[invalid, "price_issue"] = "invalid_price"

    valid = work.loc[~invalid]
    for category, group in valid.groupby("category"):
        if len(group) < 8:
            continue
        q1, q3 = group["price"].quantile([0.25, 0.75])
        upper = q3 + 3 * (q3 - q1)
        lower = max(0, q1 - 3 * (q3 - q1))
        mask = (work["category"] == category) & ~invalid & ((work["price"] > upper) | (work["price"] < lower))
        work.loc[mask, "price_issue"] = "price_outlier_iqr"

    category_median = work.loc[work["price_issue"] == ""].groupby("category")["price"].median()
    global_median = work.loc[work["price_issue"] == "", "price"].median()
    work["price_clean"] = work["price"]
    abnormal = work["price_issue"] != ""
    work.loc[abnormal, "price_clean"] = work.loc[abnormal, "category"].map(category_median).fillna(global_median)
    work["price_imputed"] = abnormal
    for _, row in work.loc[abnormal].iterrows():
        _issue(issues, row["product_id"], "price", row["price_issue"], row["price_raw"],
               round(float(row["price_clean"]), 2), "保留原始价；分析价用同分类中位数填充并标记")

    for col, default in [("stock", 0), ("sales", 0), ("rating", np.nan)]:
        if col not in work.columns:
            work[col] = default
        original = work[col].copy()
        work[col] = pd.to_numeric(work[col].astype(str).str.replace(",", "", regex=False), errors="coerce")
        bad = original.map(lambda x: not is_missing(x)) & work[col].isna()
        for index, row in work.loc[bad].iterrows():
            cleaned_value = 0 if col in {"stock", "sales"} else ""
            action = "无法解析的数值暂填 0，等待人工核对" if col in {"stock", "sales"} else "转为缺失值，等待人工核对"
            _issue(issues, row["product_id"], col, "invalid_number", original.loc[index], cleaned_value, action)
        if col in {"stock", "sales"}:
            negative = work[col] < 0
            for _, row in work.loc[negative].iterrows():
                _issue(issues, row["product_id"], col, "negative_number", row[col], 0, "负数修正为 0 并标记")
            work.loc[negative, col] = 0
            missing = original.map(is_missing)
            for _, row in work.loc[missing].iterrows():
                _issue(issues, row["product_id"], col, "missing_value", "", 0,
                       "缺失值暂填 0 并标记，等待人工核对")
            work[col] = work[col].fillna(0).astype(int)
    invalid_rating = (work["rating"] < 0) | (work["rating"] > 5)
    for _, row in work.loc[invalid_rating].iterrows():
        _issue(issues, row["product_id"], "rating", "rating_out_of_range", row["rating"], "",
               "评分超出 0~5，转为缺失值并标记")
    work.loc[invalid_rating, "rating"] = np.nan

    for col in ["created_at", "updated_at"]:
        if col not in work.columns:
            work[col] = pd.NaT
        original_dates = work[col].copy()
        work[col] = pd.to_datetime(work[col], errors="coerce")
        invalid_dates = original_dates.map(lambda x: not is_missing(x)) & work[col].isna()
        for index, row in work.loc[invalid_dates].iterrows():
            _issue(issues, row["product_id"], col, "invalid_date", original_dates.loc[index], "",
                   "日期无法解析，转为缺失值并标记")
        missing_dates = original_dates.map(is_missing)
        for _, row in work.loc[missing_dates].iterrows():
            _issue(issues, row["product_id"], col, "missing_date", "", "",
                   "日期缺失，保留缺失并标记")

    if "source" not in work.columns:
        work["source"] = "unknown"
    work["source"] = work["source"].map(normalize_text)
    missing_source = work["source"] == ""
    for _, row in work.loc[missing_source].iterrows():
        _issue(issues, row["product_id"], "source", "missing_value", "", "unknown",
               "来源缺失，暂记为 unknown 并标记")
    work.loc[missing_source, "source"] = "unknown"

    work["_completeness"] = work[
        ["product_name", "brand", "category", "price", "stock", "sales", "rating"]
    ].notna().sum(axis=1)
    work["_business_key"] = (
        work["product_name"].str.lower() + "|" + work["brand"].str.lower() + "|" + work["category"].str.lower()
    )
    work = work.sort_values(
        ["_business_key", "_completeness", "updated_at", "_source_row"],
        ascending=[True, False, False, True],
    )
    duplicate_mask = work.duplicated(subset=["_business_key"], keep="first") & (work["product_name"] != "")
    removed = work.loc[duplicate_mask].copy()
    cleaned = work.loc[~duplicate_mask].copy()
    for _, row in removed.iterrows():
        _issue(issues, row["product_id"], "record", "business_duplicate", row["product_name"], "",
               "与同名同品牌同分类记录合并，保留更完整/更新的一条")

    id_counts = cleaned.groupby("product_id").cumcount()
    duplicate_ids = cleaned["product_id"].duplicated(keep=False) & (cleaned["product_id"] != "")
    dup_rows = duplicate_ids & (id_counts > 0)
    for index, row in cleaned.loc[dup_rows].iterrows():
        new_id = row["product_id"] + "-DUP" + str(id_counts.loc[index])
        _issue(issues, row["product_id"], "product_id", "duplicate_product_id",
               row["product_id"], new_id, "重复商品编号追加后缀，避免记录被覆盖")
    cleaned.loc[dup_rows, "product_id"] = (
        cleaned.loc[dup_rows, "product_id"] + "-DUP" + id_counts[dup_rows].astype(str)
    )

    cleaned["quality_flags"] = ""
    flag_rules = [
        (cleaned["brand"] == "未知品牌", "未知品牌"),
        (cleaned["category"] == "未分类", "未分类"),
        (cleaned["price_imputed"], "价格已填充"),
        (cleaned["product_name"] == "", "商品名缺失"),
    ]
    for mask, label in flag_rules:
        cleaned.loc[mask, "quality_flags"] = cleaned.loc[mask, "quality_flags"].map(
            lambda x: label if not x else f"{x};{label}"
        )

    output_columns = [
        "product_id", "product_name", "brand", "category", "price", "price_clean",
        "stock", "sales", "rating", "created_at", "updated_at", "source",
        "brand_source", "category_source", "price_issue", "price_imputed", "quality_flags",
    ]
    cleaned = cleaned[output_columns].sort_values("product_id").reset_index(drop=True)
    removed = removed[[c for c in output_columns if c in removed.columns]].reset_index(drop=True)
    issues_df = pd.DataFrame(issues, columns=[
        "product_id", "field", "issue_type", "original_value", "cleaned_value", "action"
    ])
    after = {
        "rows": int(len(cleaned)),
        "removed_duplicates": int(len(removed)),
        "unknown_brand": int((cleaned["brand"] == "未知品牌").sum()),
        "unknown_category": int((cleaned["category"] == "未分类").sum()),
        "price_imputed": int(cleaned["price_imputed"].sum()),
        "issue_records": int(len(issues_df)),
    }
    summary = {"before": before, "after": after, "quality_score": quality_score(cleaned)}
    return CleaningResult(cleaned=cleaned, issues=issues_df, removed_duplicates=removed, summary=summary)


def quality_score(cleaned: pd.DataFrame) -> dict:
    n = max(len(cleaned), 1)
    completeness = 100 * (1 - ((cleaned["brand"] == "未知品牌").sum() +
                               (cleaned["category"] == "未分类").sum() +
                               (cleaned["product_name"] == "").sum()) / (3 * n))
    uniqueness = 100 * cleaned["product_id"].nunique() / n
    validity = 100 * (1 - cleaned["price_imputed"].sum() / n)
    consistency = 100 * (1 - ((cleaned["brand_source"] == "unknown").sum() +
                              (cleaned["category_source"] == "unknown").sum()) / (2 * n))
    scores = {
        "completeness": round(float(max(completeness, 0)), 1),
        "uniqueness": round(float(max(uniqueness, 0)), 1),
        "validity": round(float(max(validity, 0)), 1),
        "consistency": round(float(max(consistency, 0)), 1),
    }
    scores["overall"] = round(float(np.mean(list(scores.values()))), 1)
    return scores
