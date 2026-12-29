"""生成 Markdown 数据质量报告。"""

from __future__ import annotations

import pandas as pd


def _table(df: pd.DataFrame, max_rows: int = 10) -> str:
    if df.empty:
        return "暂无数据。"
    shown = df.head(max_rows).fillna("")
    header = "| " + " | ".join(map(str, shown.columns)) + " |"
    divider = "| " + " | ".join(["---"] * len(shown.columns)) + " |"
    rows = ["| " + " | ".join(str(v).replace("|", "/") for v in row) + " |" for row in shown.itertuples(index=False)]
    return "\n".join([header, divider, *rows])


def build_report(summary: dict, query_results: dict[str, pd.DataFrame]) -> str:
    before, after, score = summary["before"], summary["after"], summary["quality_score"]
    return f"""# 商品数据质量分析报告

> 本报告基于模拟电商商品数据，用于展示数据清洗、质量评估与 SQL 分析流程，不代表真实企业经营情况。

## 1. 结论先行

- 原始数据 **{before['rows']:,}** 条，清洗后保留 **{after['rows']:,}** 条，合并业务重复记录 **{after['removed_duplicates']:,}** 条。
- 共记录数据质量问题 **{after['issue_records']:,}** 条，每条问题都保留原始值、清洗值和处理动作，可追溯复核。
- 综合质量评分 **{score['overall']} / 100**。评分由完整性、唯一性、有效性、一致性四部分平均得到。
- 异常或无效价格 **{after['price_imputed']:,}** 条没有被直接删除，而是保留原始价格，并用同分类中位数生成 `price_clean` 分析价，同时打上标记。

## 2. 清洗前画像

| 指标 | 数值 |
|---|---:|
| 原始行数 | {before['rows']:,} |
| 字段数 | {before['columns']} |
| 空单元格 | {before['missing_cells']:,} |
| 品牌缺失 | {before['missing_brand']:,} |
| 分类缺失 | {before['missing_category']:,} |
| 完全重复行 | {before['exact_duplicates']:,} |
| 重复商品 ID 涉及行数 | {before['duplicate_product_ids']:,} |
| 无效价格 | {before['invalid_prices']:,} |
| 极端高价（>100,000） | {before['extreme_prices']:,} |

## 3. 清洗规则

1. **字段统一**：中文列名映射为英文标准字段，如“商品名称”→`product_name`。
2. **名称标准化**：统一全半角、连续空格，去除促销符号和装饰字符。
3. **品牌统一**：用品牌别名字典把 Apple/苹果、Huawei/华为、MI/小米等映射为统一品牌；品牌缺失时尝试从商品名推断。
4. **分类统一**：用分类别名字典把数码/3C/电子产品等映射为“手机数码”；分类缺失时按关键词推断。
5. **价格清洗**：去除 ¥、逗号和“元”；0、负数、缺失视为无效；分类内用 IQR 方法识别统计异常。
6. **异常价格处理**：不删除记录。原始价保留在 `price`，分析价 `price_clean` 用同分类中位数填充，并用 `price_imputed` 标记。
7. **业务去重**：同商品名 + 同品牌 + 同分类视为同一商品，保留信息更完整、更新时间更新的一条；被合并记录单独导出。
8. **问题日志**：所有修复写入 `quality_issues.csv`，包含字段、问题类型、原始值、清洗值和处理动作。

## 4. 清洗后结果

| 指标 | 数值 |
|---|---:|
| 清洗后行数 | {after['rows']:,} |
| 合并重复记录 | {after['removed_duplicates']:,} |
| 未知品牌 | {after['unknown_brand']:,} |
| 未分类 | {after['unknown_category']:,} |
| 价格填充记录 | {after['price_imputed']:,} |
| 问题日志记录 | {after['issue_records']:,} |

## 5. 质量评分

| 维度 | 分数 | 含义 |
|---|---:|---|
| 完整性 | {score['completeness']} | 品牌、分类、商品名是否齐全 |
| 唯一性 | {score['uniqueness']} | 商品 ID 是否唯一 |
| 有效性 | {score['validity']} | 价格是否无需填充即可使用 |
| 一致性 | {score['consistency']} | 品牌和分类是否能被标准化 |
| **综合分** | **{score['overall']}** | 四维平均 |

## 6. SQL 分析结果

### 6.1 分类占比

{_table(query_results['category_share'])}

### 6.2 品牌分布 TOP 10

{_table(query_results['brand_distribution'])}

### 6.3 价格带分布

{_table(query_results['price_band'])}

### 6.4 质量问题分布

{_table(query_results['quality_issues'], max_rows=15)}

## 7. 业务建议

- **源头治理**：商品录入时品牌和分类应使用下拉字典，禁止自由文本；价格字段应限制为正数并设置分类价格上限预警。
- **导入校验**：供应商文件导入前先跑质量检查，重复率、缺失率、异常价比例超阈值时阻止入库并返回问题清单。
- **人工复核队列**：未知品牌、未分类、价格填充记录进入运营复核队列，不要长期依赖中位数填充。
- **主数据管理**：建立品牌、分类主数据表，新别名先审核再加入映射字典。
- **持续监控**：每天记录质量评分和问题类型趋势，评分下降时定位到来源渠道和导入批次。

## 8. 局限性

- 模拟数据中的品牌和分类范围有限，真实业务需要维护更大的映射字典。
- IQR 只能识别统计异常，不能判断促销价、清仓价是否真实；高价值商品仍需人工复核。
- 中位数填充适合做整体分析，不适合直接作为商品售价对外展示。
- 当前去重规则未处理同款不同规格，真实场景应加入规格、条码或 SKU 主键。
"""
