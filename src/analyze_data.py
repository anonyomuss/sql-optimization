"""Addım 2-3: məlumatı Pandas ilə təmizləyir, NumPy ilə statistikanı hesablayır."""
import numpy as np
import pandas as pd

from db import RESULTS, connect, read_df

SQL = """
SELECT o.order_id, o.customer_id, o.product_id, o.order_date, o.quantity,
       o.total_amount::float8 AS total_amount, p.price::float8 AS price,
       o.status, o.payment_method, p.category, c.city
FROM orders o JOIN products p USING (product_id) JOIN customers c USING (customer_id)
ORDER BY o.order_id
"""


def clean(df):
    log = {"Oxunan sətirlər": len(df)}

    keys = ["customer_id", "product_id", "order_date", "quantity"]
    duplicated = df.duplicated(subset=keys, keep="first")
    df = df[~duplicated].copy()
    log["Silinən təkrarlar"] = int(duplicated.sum())

    missing = df["total_amount"].isna()
    df.loc[missing, "total_amount"] = (df["price"] * df["quantity"])[missing].round(2)
    log["Bərpa edilən məbləğ (qiymət × say)"] = int(missing.sum())

    before = df["payment_method"]
    normalized = before.str.strip().str.lower()
    log["Düzəldilən ödəniş üsulu yazılışı"] = int((before.notna() & (before != normalized)).sum())
    log["Naməlum ödəniş üsulu ('unknown')"] = int(before.isna().sum())
    df["payment_method"] = normalized.fillna("unknown")

    df["month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    log["Təmiz sətirlər"] = len(df)
    return df, pd.Series(log, name="say")


def numpy_stats(x):
    x = np.asarray(x, dtype=float)
    q1, median, q3 = np.percentile(x, [25, 50, 75])
    mean, std = np.mean(x), np.std(x, ddof=1)
    iqr = q3 - q1
    return {
        "say": x.size, "orta": mean, "median": median, "standart kənarlaşma": std,
        "minimum": np.min(x), "maksimum": np.max(x), "Q1": q1, "Q3": q3, "IQR": iqr,
        "95-ci persentil": np.percentile(x, 95),
        "asimmetriya": np.mean(((x - mean) / std) ** 3),
        "kənar qiymətlər (1.5·IQR), %": np.mean((x < q1 - 1.5 * iqr) | (x > q3 + 1.5 * iqr)) * 100,
    }


def main():
    conn = connect()
    raw = read_df(conn, SQL)
    conn.close()
    df, log = clean(raw)
    log.to_csv(RESULTS / "cleaning_log.csv", index_label="addım")
    print(log.to_string())

    stats = pd.DataFrame({"məbləğ (AZN)": numpy_stats(df["total_amount"]),
                          "say (ədəd)": numpy_stats(df["quantity"])}).round(2)
    stats.to_csv(RESULTS / "statistics.csv", index_label="göstərici")
    print("\n" + stats.to_string())

    by_category = (df.groupby("category")["total_amount"].agg(["count", "mean", "sum"])
                   .sort_values("sum", ascending=False).round(2))
    by_category.to_csv(RESULTS / "by_category.csv")
    df.groupby("month")["total_amount"].sum().round(2).to_csv(RESULTS / "by_month.csv")
    counts, edges = np.histogram(df["total_amount"], bins=np.arange(0, 1050, 50))
    pd.DataFrame({"from": edges[:-1], "to": edges[1:], "count": counts}).to_csv(
        RESULTS / "amount_histogram.csv", index=False)
    print("\n" + by_category.to_string())


if __name__ == "__main__":
    main()
