"""Addım 4-6: sorğuları indekssiz və indeksli ölçür, EXPLAIN ANALYZE planlarını saxlayır."""
import time

import numpy as np
import pandas as pd

from db import RESULTS, connect, load_queries, read_df, run_file

WARMUP, RUNS = 5, 50
INSERT_ROWS, INSERT_RUNS = 10_000, 7


def measure(cur, sql):
    """Sorğunu RUNS dəfə icra edir; ilk WARMUP icra (keşin dolması) sayılmır."""
    times, rows = [], None
    for i in range(WARMUP + RUNS):
        start = time.perf_counter()
        cur.execute(sql)
        rows = cur.fetchall()
        elapsed = (time.perf_counter() - start) * 1000
        if i >= WARMUP:
            times.append(elapsed)
    return times, rows


def scan_nodes(node):
    """JSON plan ağacından cədvəl oxuma üsullarını çıxarır."""
    found = []
    if "Scan" in node["Node Type"]:
        name = ("Parallel " if node.get("Parallel Aware") else "") + node["Node Type"]
        target = node.get("Index Name") or node.get("Relation Name")
        found.append(f"{name} ({target})")
    for child in node.get("Plans", []):
        found += scan_nodes(child)
    return found


def explain(cur, sql):
    cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql)
    root = cur.fetchone()[0][0]
    cur.execute("EXPLAIN (ANALYZE, BUFFERS) " + sql)
    text = "\n".join(r[0] for r in cur.fetchall())
    plan = root["Plan"]
    return text, {
        "scan": "; ".join(scan_nodes(plan)),
        "buffers": plan["Shared Hit Blocks"] + plan["Shared Read Blocks"],
        "planner_cost": plan["Total Cost"],
        "server_ms": root["Execution Time"],
    }


def insert_cost(conn):
    """İndekslərin mənfi tərəfi: yazma sürəti. Hər INSERT geri qaytarılır (ROLLBACK)."""
    sql = f"""INSERT INTO orders
              SELECT order_id + 10000000, customer_id, product_id, order_date, quantity,
                     total_amount, status, payment_method
              FROM orders WHERE order_id <= {INSERT_ROWS}"""
    times = []
    for _ in range(INSERT_RUNS):
        with conn.cursor() as cur:
            cur.execute("BEGIN")
            start = time.perf_counter()
            cur.execute(sql)
            times.append((time.perf_counter() - start) * 1000)
            cur.execute("ROLLBACK")
    return times


def run_phase(conn, phase, queries):
    timings, plans, answers = [], [], {}
    with conn.cursor() as cur:
        # Hər iki mərhələ eyni şərtlərlə başlayır: təzə statistika və visibility map
        cur.execute("VACUUM ANALYZE")
        for name, (title, sql) in queries.items():
            times, answers[name] = measure(cur, sql)
            timings += [{"phase": phase, "query": name, "title": title, "run": i, "ms": t}
                        for i, t in enumerate(times, 1)]
            text, info = explain(cur, sql)
            plans.append({"phase": phase, "query": name, **info})
            path = RESULTS / "plans" / f"{name}_{phase}.txt"
            path.write_text(f"-- {title}\n{sql};\n\n{text}\n", encoding="utf-8")
            print(f"  {phase:<6} {name}: median {np.median(times):9.3f} ms   {info['scan']}")
    inserts = [{"phase": phase, "run": i, "ms": t} for i, t in enumerate(insert_cost(conn), 1)]
    return timings, plans, answers, inserts


def main():
    (RESULTS / "plans").mkdir(exist_ok=True)
    queries, conn = load_queries(), connect()

    run_file(conn, "03_drop_indexes.sql")
    before = run_phase(conn, "before", queries)
    run_file(conn, "02_indexes.sql")
    after = run_phase(conn, "after", queries)

    # İndeks nəticəni yox, yalnız sürəti dəyişməlidir
    for name in queries:
        assert before[2][name] == after[2][name], f"{name}: nəticələr fərqlidir!"
    print("  Bütün sorğuların nəticəsi indeksdən əvvəl və sonra eynidir.")

    pd.DataFrame(before[0] + after[0]).to_csv(RESULTS / "timings.csv", index=False)
    pd.DataFrame(before[1] + after[1]).to_csv(RESULTS / "plans.csv", index=False)
    pd.DataFrame(before[3] + after[3]).to_csv(RESULTS / "insert_timings.csv", index=False)
    sizes = read_df(conn, """
        SELECT indexrelname AS index, round(pg_relation_size(indexrelid) / 1048576.0, 1)::float8 AS mb
        FROM pg_stat_user_indexes WHERE indexrelname LIKE 'idx_%' ORDER BY mb DESC""")
    sizes.to_csv(RESULTS / "index_sizes.csv", index=False)
    with conn.cursor() as cur:
        cur.execute("VACUUM ANALYZE orders")  # ROLLBACK-dan qalan ölü sətirləri təmizləyir
    conn.close()


if __name__ == "__main__":
    main()
