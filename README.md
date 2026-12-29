# 商品数据清洗与质量分析

一个面向电商运营数据支持场景的个人项目：上传商品 Excel/CSV 后，自动识别并处理商品名称不规范、品牌缺失、分类混乱、重复记录和异常价格，生成清洗后数据、问题日志、SQLite 数据库、SQL 分析结果和数据质量报告。

> 本项目使用可复现的模拟数据，不包含任何真实企业数据。项目重点是展示数据清洗规则、质量评估、可追溯性和业务分析能力。本项目质量评分为基于所选字段和规则构建的示例性指标，并非通用的数据质量标准。

![Dashboard 质量总览](docs/images/dashboard-overview.png)

## 业务问题

商品数据进入运营分析前，常见问题包括品牌和分类缺失、别名不统一、重复导入、价格格式混乱以及异常价格。本项目要回答三个问题：

1. 哪些数据问题最常见，应该优先治理？
2. 清洗规则如何做到可解释、可追溯，而不是直接删掉异常记录？
3. 清洗后的数据如何支持分类、品牌、价格带和销量分析？

## 关键结果

- 原始数据 3180 条，清洗后保留 3000 条，合并业务重复记录 180 条。
- 品牌缺失 945 条、分类缺失 745 条，说明源头录入需要品牌与分类字典约束。
- 整行完全重复为 0，但业务重复为 180，说明只检查完全重复会漏掉同一商品的重复记录。
- 异常或无效价格 200 条被标记并生成分析价，没有直接删除，保留了复核路径。
- 共生成 7610 条问题日志，记录原始值、清洗值和处理动作。

完整分析见 [数据质量报告](reports/data_quality_report.md)，字段说明见 [数据字典](docs/data_dictionary.md)。

### 可追溯的问题日志

每一次数据修复都会记录商品编号、字段、问题类型、原始值、清洗值和处理动作。例如库存缺失时，系统不会静默填 0，而是保留 `missing_value` 日志，方便人工复核。

![Dashboard 问题日志](docs/images/dashboard-issue-log.png)

## 功能

- 读取 CSV、XLSX、XLS，支持中英文字段名映射
- 统一商品名称中的全半角、空格和促销符号
- 用别名字典统一品牌和分类，缺失时尝试从商品名推断
- 识别缺失、无效、负数和 IQR 统计异常价格
- 异常价格保留原始值，用同分类中位数生成分析价并标记
- 按“商品名 + 品牌 + 分类”进行业务去重
- 输出逐条问题日志，记录原始值、清洗值和处理动作
- 写入 SQLite，使用 SQL 分析分类占比、品牌分布、价格带和质量问题
- Streamlit Dashboard 支持上传、预览、筛选和下载

## 技术栈

Python · Pandas · NumPy · SQL · SQLite · Streamlit · Plotly · OpenPyXL

## 快速开始

Windows PowerShell：

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py run_pipeline.py
py -m streamlit run app.py
```

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_pipeline.py
streamlit run app.py
```

运行测试：

```bash
python -m pytest -q
```

## 项目结构

```text
product-data-quality-analysis/
├── app.py                         # Streamlit Dashboard
├── run_pipeline.py                # 一键清洗、入库、分析、生成报告
├── requirements.txt
├── README.md
├── LICENSE
├── data/
│   ├── raw/                       # 模拟原始数据
│   │   └── products_raw.csv
│   └── processed/                 # 清洗结果、问题日志、SQLite、SQL 结果
│       └── .gitkeep
├── docs/
│   ├── data_dictionary.md         # 字段与质量标记说明
│   └── images/                    # Dashboard 截图
│       ├── dashboard-overview.png
│       └── dashboard-issue-log.png
├── reports/
│   ├── data_quality_report.md     # 数据质量报告
│   └── summary.json
├── sql/
│   └── queries.sql                # 核心 SQL
├── src/
│   ├── __init__.py
│   ├── cleaning.py                # 清洗与质量评分
│   ├── database.py                # SQLite 入库与查询
│   ├── generate_data.py           # 模拟脏数据生成
│   └── report.py                  # 报告生成
└── tests/
    └── test_cleaning.py
```

## 模拟数据结果

当前固定随机种子生成的模拟数据结果：

- 原始记录：3180 条
- 清洗后记录：3000 条
- 合并业务重复记录：180 条
- 问题日志：7610 条
- 价格填充记录：200 条
- 综合质量评分：98.3 / 100

这些数字只对应本仓库的模拟数据。更换数据后，应以程序重新运行的结果为准。

## 核心设计取舍

### 为什么异常价格不直接删除？

删除会让商品记录消失，运营人员无法追溯。系统保留原始价格，另外生成 `price_clean` 分析价，并用 `price_imputed` 和问题日志标记，方便人工复核。

### 为什么不用机器学习自动分类？

当前阶段更适合可解释的字典和关键词规则。真实业务中，品牌与分类属于主数据，应先建立标准字典；规则覆盖不了的记录进入人工复核队列，再逐步扩展字典。

### 为什么要输出问题日志？

只给清洗后文件无法证明改了什么。问题日志记录每条修复的原始值、清洗值和动作，符合数据治理中的可追溯要求。

## 后续优化

- 接入真实商品主数据和条码/SKU 规则
- 增加导入批次、来源渠道和质量趋势监控
- 为未知品牌、未分类和异常价格建立人工复核界面
- 增加数据量、字段类型和文件格式的自动校验
- 部署 Streamlit 并增加示例数据一键体验

## 局限性

- 数据为模拟数据，品牌和分类范围有限，真实业务需要维护更大的主数据字典。
- IQR 只能识别统计异常，不能判断促销价或清仓价是否真实。
- 中位数分析价适合整体分析，不应直接作为商品售价对外展示。
- 当前去重规则未处理同款不同规格，真实场景应加入规格、条码或 SKU 主键。

## License

本项目采用 [MIT License](LICENSE)。
