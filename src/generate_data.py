"""Addım 1: cədvəlləri yaradır və 500 000 sintetik sifariş yükləyir."""
import io

import numpy as np
import pandas as pd

from db import connect, run_file

N_CUSTOMERS, N_PRODUCTS, N_ORDERS = 50_000, 1_000, 500_000
SEED = 42  # eyni seed -> hər dəfə eyni məlumat

CITIES = ["Bakı", "Gəncə", "Sumqayıt", "Mingəçevir", "Şəki", "Lənkəran", "Naxçıvan"]
FIRST = ["Əli", "Leyla", "Murad", "Aysel", "Rəşad", "Nigar", "Elvin", "Günel", "Tural", "Səbinə"]
LAST = ["Məmmədli", "Əliyeva", "Hüseynov", "Quliyeva", "Həsənov", "Kərimli", "Abbasov"]
# kateqoriya -> orta qiymət (AZN)
CATEGORIES = {"Elektronika": 400, "Geyim": 60, "Ev və bağ": 90, "Kitab": 15, "İdman": 70}


def copy_df(conn, df, table):
    """COPY əmri: sətir-sətir INSERT-dən qat-qat sürətlidir."""
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False)
    buf.seek(0)
    with conn.cursor() as cur:
        cur.copy_expert(f"COPY {table} ({','.join(df.columns)}) FROM STDIN WITH (FORMAT csv)", buf)


def build():
    rng = np.random.default_rng(SEED)
    cid = np.arange(1, N_CUSTOMERS + 1)
    customers = pd.DataFrame({
        "customer_id": cid,
        "full_name": [f"{a} {b}" for a, b in zip(rng.choice(FIRST, cid.size), rng.choice(LAST, cid.size))],
        "email": [f"User{i}@example.com" for i in cid],
        "city": rng.choice(CITIES, cid.size, p=[.45, .15, .15, .08, .06, .06, .05]),
        "created_at": pd.Timestamp("2020-01-01") + pd.to_timedelta(rng.integers(0, 1095, cid.size), unit="D"),
    })

    pid = np.arange(1, N_PRODUCTS + 1)
    category = rng.choice(list(CATEGORIES), pid.size)
    base = np.array([CATEGORIES[c] for c in category])
    price = np.round(base * rng.lognormal(0, 0.5, pid.size), 2)
    products = pd.DataFrame({"product_id": pid, "name": [f"{c} #{i}" for c, i in zip(category, pid)],
                             "category": category, "price": price})

    seconds = np.sort(rng.integers(0, 1096 * 86400, N_ORDERS))  # 2023-01-01 ... 2025-12-31
    product_id = rng.integers(1, N_PRODUCTS + 1, N_ORDERS)
    quantity = rng.choice([1, 2, 3, 4, 5], N_ORDERS, p=[.55, .22, .12, .07, .04])
    orders = pd.DataFrame({
        "customer_id": rng.integers(1, N_CUSTOMERS + 1, N_ORDERS),
        "product_id": product_id,
        "order_date": pd.Timestamp("2023-01-01") + pd.to_timedelta(seconds, unit="s"),
        "quantity": quantity,
        "total_amount": np.round(price[product_id - 1] * quantity, 2),
        "status": rng.choice(["delivered", "shipped", "pending", "cancelled", "returned"],
                             N_ORDERS, p=[.70, .12, .08, .07, .03]),
        "payment_method": rng.choice(["card", "cash", "online"], N_ORDERS, p=[.55, .25, .20]),
    })

    # Pandas ilə təmizləmək üçün qəsdən "çirkləndirmə"
    orders.loc[rng.random(N_ORDERS) < 0.01, "total_amount"] = np.nan
    dirty = rng.random(N_ORDERS) < 0.03
    orders.loc[dirty, "payment_method"] = " " + orders.loc[dirty, "payment_method"].str.upper()
    orders.loc[rng.random(N_ORDERS) < 0.005, "payment_method"] = None
    copy_of = rng.choice(np.arange(1, N_ORDERS), 1000, replace=False)
    orders.iloc[copy_of] = orders.iloc[copy_of - 1].to_numpy()  # təkrar sifarişlər
    orders.insert(0, "order_id", np.arange(1, N_ORDERS + 1))
    return customers, products, orders


def main():
    customers, products, orders = build()
    conn = connect()
    run_file(conn, "01_schema.sql")
    for table, df in [("customers", customers), ("products", products), ("orders", orders)]:
        copy_df(conn, df, table)
        print(f"  {table:<10} {len(df):>8,} sətir")
    conn.close()


if __name__ == "__main__":
    main()
