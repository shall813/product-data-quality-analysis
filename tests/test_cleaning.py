import pandas as pd

from src.cleaning import clean_products, parse_price


def sample():
    return pd.DataFrame([
        {"product_id": "P1", "product_name": "【热卖】Apple 无线耳机！！", "brand": "苹果",
         "category": "数码", "price": "¥1,299.00", "stock": 10, "sales": 100, "rating": 4.8,
         "updated_at": "2026-12-01"},
        {"product_id": "P2", "product_name": "Apple 无线耳机", "brand": "Apple",
         "category": "手机数码", "price": 1299, "stock": 8, "sales": 90, "rating": 4.7,
         "updated_at": "2026-12-02"},
        {"product_id": "P3", "product_name": "小米平板电脑", "brand": "",
         "category": "", "price": -10, "stock": -2, "sales": 20, "rating": 4.5,
         "updated_at": "2026-12-01"},
    ])


def test_parse_price():
    assert parse_price("¥1,299.00") == 1299
    assert parse_price("89元") == 89


def test_clean_products_deduplicates_and_infers():
    result = clean_products(sample())
    assert len(result.cleaned) == 2
    assert len(result.removed_duplicates) == 1
    xiaomi = result.cleaned.loc[result.cleaned["product_id"] == "P3"].iloc[0]
    assert xiaomi["brand"] == "小米"
    assert xiaomi["category"] == "手机数码"
    assert bool(xiaomi["price_imputed"]) is True
    assert xiaomi["stock"] == 0
    assert not result.issues.empty
