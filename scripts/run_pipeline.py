"""End-to-end pipeline: raw CSV -> quality report -> clean -> SQL -> features -> stats -> insights.
Usage:  python scripts/run_pipeline.py [--raw-dir data/raw] [--db-url sqlite:///demo.db] [--no-db]
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd
from src import cleaning, data_loader, features, insights, stats_tests
from src.config import CLEAN_DIR, RAW_DIR, REPORT_DIR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default=str(RAW_DIR))
    ap.add_argument("--db-url", default=None, help="override DATABASE_URL / .env")
    ap.add_argument("--no-db", action="store_true", help="skip the SQL steps (pandas only)")
    a = ap.parse_args()
    REPORT_DIR.mkdir(exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/7] Loading raw data")
    raw = data_loader.load_raw(a.raw_dir)
    print(data_loader.overview(raw))

    print("[2/7] Data-quality analysis")
    q = data_loader.quality_report(raw)
    q.to_csv(REPORT_DIR / "data_quality_report.csv")
    data_loader.invalid_value_report(raw).to_csv(REPORT_DIR / "invalid_values_report.csv")
    print(q)

    print("[3/7] Cleaning")
    clean = cleaning.clean_all(raw)
    for name, df in clean.items():
        df.to_csv(CLEAN_DIR / f"{name}.csv", index=False)
    print({k: len(v) for k, v in clean.items()})

    print("[4/7] Feature engineering")
    feats = features.build_all_features(clean)
    for name, df in feats.items():
        df.to_csv(CLEAN_DIR / f"{name}.csv", index=False)

    if not a.no_db:
        from src import db
        print("[5/7] Loading into SQL database")
        engine = db.get_engine(a.db_url)
        db.create_schema(engine)
        db.load_tables(engine, clean)
        db.save_feature_tables(engine, feats)
        chk = db.verify_load(engine, clean)
        print(chk)
        assert chk["match"].all(), "Row counts differ between DataFrames and database!"
    else:
        print("[5/7] SQL step skipped (--no-db)")

    print("[6/7] Statistical analysis")
    results = stats_tests.run_all(feats["order_features"])
    (REPORT_DIR / "statistical_results.md").write_text(stats_tests.to_markdown(results), encoding="utf-8")
    for r in results:
        print(f"  {r['title']}: p={r['p_value']:.4g} -> {r['decision']}")

    print("[7/7] Business insights")
    items = clean["order_items"].merge(clean["products"][["product_id", "product_category_name_english"]], on="product_id")
    md = insights.generate(feats["order_features"], feats["customer_features"], feats["seller_features"], items)
    (REPORT_DIR / "business_insights.md").write_text(md, encoding="utf-8")
    print("Done. Reports in", REPORT_DIR)


if __name__ == "__main__":
    main()
