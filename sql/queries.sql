-- 商品数据清洗与质量管理系统：核心 SQL
-- 数据库：SQLite；表：products_clean、quality_issues

-- 1. 商品总数与分类占比
SELECT
    category,
    COUNT(*) AS product_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(AVG(price_clean), 2) AS avg_price,
    SUM(sales) AS total_sales
FROM products_clean
GROUP BY category
ORDER BY product_count DESC;

-- 2. 品牌分布 TOP 15
SELECT
    brand,
    COUNT(*) AS product_count,
    ROUND(AVG(price_clean), 2) AS avg_price,
    ROUND(AVG(rating), 2) AS avg_rating,
    SUM(sales) AS total_sales
FROM products_clean
GROUP BY brand
ORDER BY product_count DESC
LIMIT 15;

-- 3. 价格带分布
SELECT
    CASE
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
ORDER BY MIN(price_clean);

-- 4. 数据质量问题分布
SELECT field, issue_type, COUNT(*) AS issue_count
FROM quality_issues
GROUP BY field, issue_type
ORDER BY issue_count DESC;

-- 5. 销量 TOP 20 商品
SELECT product_id, product_name, brand, category, price_clean, sales, rating
FROM products_clean
ORDER BY sales DESC
LIMIT 20;

-- 6. 每个分类销量最高的商品（窗口函数）
SELECT *
FROM (
    SELECT
        product_id,
        product_name,
        brand,
        category,
        price_clean,
        sales,
        ROW_NUMBER() OVER (PARTITION BY category ORDER BY sales DESC) AS rn
    FROM products_clean
) ranked
WHERE rn = 1
ORDER BY sales DESC;
