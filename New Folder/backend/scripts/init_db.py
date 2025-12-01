"""
Initialize SQLite database using migration SQL.
Creates `../data/tasks.db` and applies `migrations/001_init.sql`.
"""
import sqlite3
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT.parent / 'data'
DB_PATH = DATA_DIR / 'tasks.db'
MIGRATION_SQL = ROOT / 'migrations' / '001_init.sql'


def ensure_data_dir():
    if not DATA_DIR.exists():
        print(f"Creating data directory at {DATA_DIR}")
        DATA_DIR.mkdir(parents=True, exist_ok=True)


def init_db():
    ensure_data_dir()

    sql = None
    if MIGRATION_SQL.exists():
        sql = MIGRATION_SQL.read_text(encoding='utf-8')
    else:
        raise FileNotFoundError(f"Migration SQL not found at {MIGRATION_SQL}")

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.executescript(sql)
        conn.commit()
        print(f"Initialized database at {DB_PATH}")
    finally:
        conn.close()


if __name__ == '__main__':
    init_db()
