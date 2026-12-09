r"""Build data/gift_concierge.db from the Data team's files.

Run from the repo root (Windows: py backend\scripts\load_data.py, Mac: python3 backend/scripts/load_data.py).
Expects in data/raw/:  walmart_products_master_data.xlsx, walmart_variant_options.xlsx, walmart_product_trend_scores.csv
Safe to rerun: it deletes and rebuilds the database each time.
"""
import argparse
import json
from datetime import date, datetime
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "backend" / "schema.sql"
KEY = ["product_id", "product_category"]


def clean_availability(value) -> str:
    v = str(value).strip().lower().replace("-", " ").replace("_", " ")
    return {"in stock": "in_stock", "out of stock": "out_of_stock", "buy in store": "buy_in_store"}.get(v, "unknown")


def split_tags(value) -> list:
    if pd.isna(value):
        return []
    seen, out = set(), []
    for t in str(value).split(","):
        t = t.strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out


def clean_option_value(value) -> str:
    """Excel turns sizes like 4-5 into dates (2026-04-05). Turn them back into '4-5'."""
    if isinstance(value, (datetime, date)):
        return f"{value.month}-{value.day}"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def to_bool_int(series: pd.Series) -> pd.Series:
    return series.map(lambda x: 0 if str(x).strip().lower() in ("false", "0", "no") else 1)


def nullable(df: pd.DataFrame) -> pd.DataFrame:
    return df.astype(object).where(df.notna(), None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--db", default=str(ROOT / "data" / "gift_concierge.db"))
    ap.add_argument("--show", type=int, default=5, help="rows to print at the end")
    args = ap.parse_args()
    raw, db = Path(args.raw), Path(args.db)

    files = {
        "master": raw / "walmart_products_master_data.xlsx",
        "variants": raw / "walmart_variant_options.xlsx",
        "trend": raw / "walmart_product_trend_scores.csv",
    }
    missing = [str(p) for p in files.values() if not p.exists()]
    if missing:
        print("Missing files:\n  " + "\n  ".join(missing) + "\nPut the Data team's files in data/raw/ and rerun.")
        return 1

    # ---- products ----
    m = pd.read_excel(files["master"])
    m["product_id"] = m["product_id"].astype("int64")
    m["availability"] = m["availability"].map(clean_availability)
    m["delivery_zip_code"] = m["delivery_zip_code"].astype(str).str.strip().str[:5]
    m["estimated_delivery_days"] = pd.to_numeric(m["estimated_delivery_days"], errors="coerce").astype("Int64")
    zero = (m["customer_rating"].fillna(0) == 0) & (m["review_count"].fillna(0) == 0)
    m.loc[zero, "customer_rating"] = None
    if "is_giftable" in m.columns:
        m["is_giftable"] = to_bool_int(m["is_giftable"])
    else:
        print("WARNING: is_giftable column not found; defaulting every product to giftable (1).")
        m["is_giftable"] = 1
    tags_list = m["interest_tags"].map(split_tags)
    m["interest_tags"] = tags_list.map(json.dumps)
    dup = int(m.duplicated(KEY).sum())
    if dup:
        print(f"WARNING: {dup} duplicate (product_id, product_category) rows; keeping the first.")
        m = m.drop_duplicates(KEY)

    cols = ["product_id", "product_category", "product_name", "price", "url", "availability", "customer_rating",
            "review_count", "interest_tags", "trend_topic", "delivery_zip_code", "estimated_delivery_days",
            "retrieved_at", "is_giftable"]

    # ---- variants and trend scores ----
    v = pd.read_excel(files["variants"])
    fixed = int(v["option_value"].map(lambda x: isinstance(x, (datetime, date))).sum())
    if fixed:
        print(f"NOTE: {fixed} option_value cells were dates (Excel auto-format of sizes like 4-5); converted back to M-D text.")
    v["option_value"] = v["option_value"].map(clean_option_value)
    v["linked_item_id"] = pd.to_numeric(v["linked_item_id"], errors="coerce").round().astype("Int64")
    t = pd.read_csv(files["trend"])
    t["product_id"] = t["product_id"].round().astype("int64")
    t = t.drop_duplicates(KEY)
    # Attach the 28-day Google Trends search-interest change (% ) per trend topic, if the file is present.
    gtrends_path = raw / "walmart_google_trends_56d_us.csv"
    if gtrends_path.exists():
        g = pd.read_csv(gtrends_path)
        g["growth_pct"] = pd.to_numeric(g["growth_pct"], errors="coerce")
        growth_by_topic = {str(k).strip().lower(): v
                           for k, v in zip(g["trend_topic"], g["growth_pct"]) if pd.notna(v)}
        t["growth_pct"] = t["trend_topic"].map(
            lambda x: growth_by_topic.get(str(x).strip().lower()) if pd.notna(x) else None)
        print(f"  trend growth: matched {int(t['growth_pct'].notna().sum())} / {len(t)} products")
    else:
        t["growth_pct"] = None
        print("NOTE: walmart_google_trends_56d_us.csv not in data/raw; trend growth % left NULL.")

    db.parent.mkdir(parents=True, exist_ok=True)
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))

    con.executemany(f"INSERT INTO products ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                    nullable(m[cols]).values.tolist())
    tag_rows = [(int(pid), cat, tag) for pid, cat, tl in zip(m["product_id"], m["product_category"], tags_list) for tag in tl]
    con.executemany("INSERT OR IGNORE INTO product_interest_tags VALUES (?,?,?)", tag_rows)

    v = v.merge(m[KEY], on=KEY, how="inner")   # drop options whose product is missing
    vcols = ["product_id", "product_category", "option_type", "option_value", "linked_item_id", "linked_item_url"]
    con.executemany(f"INSERT INTO product_variant_options ({','.join(vcols)}) VALUES (?,?,?,?,?,?)",
                    nullable(v[vcols]).values.tolist())

    t = t.merge(m[KEY], on=KEY, how="inner")
    tcols = ["product_id", "product_category", "period_start", "period_end", "S_score", "trend_rank", "growth_pct"]
    con.executemany("INSERT INTO trend_scores VALUES (?,?,?,?,?,?,?)", nullable(t[tcols]).values.tolist())
    con.commit()

    # ---- report ----
    q = lambda sql: con.execute(sql).fetchall()
    print("Loaded into", db)
    for table in ["products", "product_interest_tags", "product_variant_options", "trend_scores"]:
        print(f"  {table:26s} {q(f'SELECT COUNT(*) FROM {table}')[0][0]} rows")
    print("  availability:", dict(q("SELECT availability, COUNT(*) FROM products GROUP BY 1")))
    print("  giftable:", dict(q("SELECT is_giftable, COUNT(*) FROM products GROUP BY 1")))
    print("  unknown delivery days:", q("SELECT COUNT(*) FROM products WHERE estimated_delivery_days IS NULL")[0][0])
    print(f"\nFirst {args.show} products:")
    for row in q(f"SELECT product_id, substr(product_name,1,45), product_category, price, availability, customer_rating, "
                 f"review_count, trend_topic, delivery_zip_code, estimated_delivery_days, is_giftable FROM products LIMIT {args.show}"):
        print(" ", row)
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
