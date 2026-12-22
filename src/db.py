"""Baza qoşulması və ortaq köməkçi funksiyalar."""
import os
import re
from pathlib import Path

import pandas as pd
import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)
load_dotenv(ROOT / ".env")


def connect():
    """Parametrlər .env faylından (və ya mühit dəyişənlərindən) oxunur."""
    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "shop_db"),
        user=os.getenv("PGUSER", "shop"),
        password=os.getenv("PGPASSWORD", "shop"),
    )
    conn.autocommit = True
    return conn


def run_file(conn, name):
    with conn.cursor() as cur:
        cur.execute((SQL_DIR / name).read_text(encoding="utf-8"))


def read_df(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def load_queries():
    """queries.sql faylını {ad: (başlıq, sql)} lüğətinə çevirir."""
    text = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
    found = re.findall(r"-- name: (\w+) \| ([^\n]+)\n(.*?);", text, flags=re.S)
    return {name: (title.strip(), sql.strip()) for name, title, sql in found}
