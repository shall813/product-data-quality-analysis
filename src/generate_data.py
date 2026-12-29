"""生成可复现的模拟商品数据。

注意：这是为了练习而构造的模拟数据，不代表任何真实企业。
脚本会故意注入缺失、别名、重复、异常价格和格式问题。
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd


CATALOG = {
    "手机数码": [
        ("Apple", "iPhone 无线耳机", 1299), ("华为", "华为 Mate 手机", 5499),
        ("小米", "小米平板电脑", 2299), ("索尼", "索尼降噪耳机", 1899),
        ("三星", "三星智能手表", 1599),
    ],
    "家用电器": [
        ("美的", "美的空气炸锅", 399), ("海尔", "海尔双门冰箱", 2899),
        ("戴森", "戴森吹风机", 2990), ("飞利浦", "飞利浦电饭煲", 699),
    ],
    "服饰鞋包": [
        ("Nike", "Nike 运动鞋", 799), ("adidas", "adidas 卫衣", 499),
        ("优衣库", "优衣库衬衫", 199),
    ],
    "美妆个护": [
        ("兰蔻", "兰蔻精华", 780), ("欧莱雅", "欧莱雅面霜", 289),
    ],
    "食品饮料": [
        ("雀巢", "雀巢咖啡", 89), ("三只松鼠", "三只松鼠坚果", 59),
        ("伊利", "伊利牛奶", 69),
    ],
    "家居生活": [
        ("无印良品", "无印良品收纳盒", 49), ("宜家", "宜家台灯", 129),
    ],
    "母婴用品": [
        ("贝亲", "贝亲奶瓶", 119), ("帮宝适", "帮宝适纸尿裤", 159),
    ],
    "运动户外": [
        ("迪卡侬", "迪卡侬瑜伽垫", 99), ("李宁", "李宁跳绳", 79),
    ],
}

BRAND_VARIANTS = {
    "Apple": ["Apple", "apple", "苹果", "APPLE", ""],
    "华为": ["华为", "Huawei", "HUAWEI", ""],
    "小米": ["小米", "Xiaomi", "MI", ""],
    "Nike": ["Nike", "nike", "耐克", ""],
    "adidas": ["adidas", "Adidas", "阿迪达斯", ""],
    "优衣库": ["优衣库", "UNIQLO", "uniqlo", ""],
    "戴森": ["戴森", "Dyson", ""],
    "飞利浦": ["飞利浦", "Philips", ""],
    "美的": ["美的", "Midea", ""],
    "海尔": ["海尔", "Haier", ""],
    "兰蔻": ["兰蔻", "Lancome", ""],
    "欧莱雅": ["欧莱雅", "L'Oreal", ""],
}

CATEGORY_VARIANTS = {
    "手机数码": ["手机数码", "数码", "3C", "电子产品", ""],
    "家用电器": ["家用电器", "家电", "小家电", ""],
    "服饰鞋包": ["服饰鞋包", "服饰", "服装", "鞋包", ""],
    "美妆个护": ["美妆个护", "美妆", "个护", "化妆品", ""],
    "食品饮料": ["食品饮料", "食品", "零食", "饮料", ""],
    "家居生活": ["家居生活", "家居", "日用品", ""],
    "母婴用品": ["母婴用品", "母婴", ""],
    "运动户外": ["运动户外", "运动", "户外", ""],
}


def messy_name(name: str, rng: random.Random) -> str:
    variants = [
        name,
        f"  {name}  ",
        f"【热卖】{name}！！",
        name.replace(" ", "   "),
        f"{name} ★★★",
        name.upper() if rng.random() < 0.5 else name,
    ]
    return rng.choice(variants)


def generate(n: int = 3000, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    flat = [(cat, brand, name, price) for cat, items in CATALOG.items() for brand, name, price in items]
    rows = []
    start = datetime(2026, 1, 1)

    for i in range(1, n + 1):
        category, brand, base_name, base_price = rng.choice(flat)
        model = rng.choice(["Pro", "Plus", "2026款", "经典款", "升级版", "青春版"])
        color = rng.choice(["曜石黑", "珍珠白", "雾霾蓝", "奶油粉", "橄榄绿", "星空灰", "焦糖棕", "薄荷绿"])
        spec = rng.choice(["标准版", "大容量", "便携装", "礼盒装", "双支装", "家庭装", "旅行装", "限定款"])
        series = f"{rng.choice('ABCDEFGH')}{rng.randint(100, 999)}"
        name = f"{base_name} {model} {series} {color} {spec}"
        price = round(base_price * rng.uniform(0.75, 1.3), 2)

        # 注入价格问题：缺失、0、负数、极端高价、带货币符号
        r = rng.random()
        if r < 0.015:
            price_value = ""
        elif r < 0.025:
            price_value = 0
        elif r < 0.032:
            price_value = -abs(price)
        elif r < 0.045:
            price_value = price * rng.choice([50, 100, 500])
        elif r < 0.12:
            price_value = f"¥{price:,.2f}"
        else:
            price_value = price

        created = start + timedelta(days=rng.randint(0, 330), hours=rng.randint(0, 23))
        updated = created + timedelta(days=rng.randint(0, 30))
        rows.append({
            "product_id": f"P{i:05d}",
            "product_name": messy_name(name, rng),
            "brand": rng.choice(BRAND_VARIANTS.get(brand, [brand, brand, ""])),
            "category": rng.choice(CATEGORY_VARIANTS[category]),
            "price": price_value,
            "stock": rng.choice([rng.randint(0, 500), rng.randint(0, 500), "", -rng.randint(1, 20)]),
            "sales": rng.randint(0, 5000),
            "rating": rng.choice([round(rng.uniform(3.2, 5.0), 1), round(rng.uniform(3.2, 5.0), 1), ""]),
            "created_at": created.strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": updated.strftime("%Y-%m-%d %H:%M:%S"),
            "source": rng.choice(["天猫", "京东", "抖音", "线下门店", "供应商导入"]),
        })

    df = pd.DataFrame(rows)
    # 注入约 6% 业务重复：复制已有行，只换 product_id/source/更新时间
    dup_count = int(n * 0.06)
    duplicates = df.sample(dup_count, random_state=seed).copy()
    duplicates["product_id"] = [f"D{i:05d}" for i in range(1, dup_count + 1)]
    duplicates["source"] = "重复导入"
    return pd.concat([df, duplicates], ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    data = generate()
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    data.to_csv(raw_dir / "products_raw.csv", index=False, encoding="utf-8-sig")
    data.to_excel(raw_dir / "products_raw.xlsx", index=False)
    print(f"已生成 {len(data)} 条模拟商品数据")
