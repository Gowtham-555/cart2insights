"""Smoke-test every dashboard SQL query against a throw-away SQLite DB built from data/cleaned (no extra packages)."""
import sqlite3, sys, types
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "streamlit"))
import queries as Q

conn = sqlite3.connect(":memory:")
for csv in (ROOT / "data" / "cleaned").glob("*.csv"):
    pd.read_csv(csv).to_sql(csv.stem, conn, index=False)

months = pd.read_sql(Q.MONTHS[0], conn)["purchase_month"].tolist()
f = {"m1": months[0], "m2": months[-1], "states": []}
f2 = {**f, "states": ["SP", "RJ"]}
bad = 0
for name in [n for n in dir(Q) if not n.startswith("_") and callable(getattr(Q, n)) and n != "where"]:
    for flt in (f, f2):
        sql, params = getattr(Q, name)(flt)
        try:
            df = pd.read_sql(sql, conn, params=dict(params))
            print(f"OK   {name:28s} rows={len(df)}")
        except Exception as e:
            bad += 1; print(f"FAIL {name}: {e}")
print("ALL PASSED" if not bad else f"{bad} FAILED")
