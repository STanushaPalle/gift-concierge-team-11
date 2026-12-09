import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"


@pytest.mark.skipif(not (RAW / "walmart_products_master_data.xlsx").exists(), reason="data files not in data/raw")
def test_loader_builds_database(tmp_path):
    db = tmp_path / "t.db"
    subprocess.run([sys.executable, str(ROOT / "backend" / "scripts" / "load_data.py"), "--db", str(db)], check=True)
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM products").fetchone()[0] > 0
    assert con.execute("SELECT COUNT(*) FROM products WHERE availability NOT IN ('in_stock','out_of_stock','buy_in_store','unknown')").fetchone()[0] == 0
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []
