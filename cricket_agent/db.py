"""SQLite storage. Embeddings are kept as float32 blobs."""
import sqlite3
from pathlib import Path

from .models import Complaint, Record

DB_PATH = Path("data/cricket.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
  id TEXT PRIMARY KEY, source TEXT, author_hash TEXT, text TEXT, context TEXT,
  url TEXT, created TEXT, rating REAL, selected INTEGER DEFAULT 0, processed INTEGER DEFAULT 0,
  is_cricket INTEGER);
CREATE TABLE IF NOT EXISTS pages (context TEXT PRIMARY KEY, is_cricket INTEGER);
CREATE TABLE IF NOT EXISTS complaints (
  id INTEGER PRIMARY KEY, record_id TEXT REFERENCES records(id), user_role TEXT,
  moment_in_journey TEXT, region TEXT, category TEXT, item TEXT, core_problem TEXT,
  existing_workaround TEXT, severity_score INTEGER, workaround_effort INTEGER,
  product_solvable INTEGER, exact_quote TEXT, embedding BLOB, cluster_id INTEGER);
CREATE TABLE IF NOT EXISTS clusters (id INTEGER PRIMARY KEY, label TEXT, covers TEXT);
"""


def connect(path: Path | str = DB_PATH) -> sqlite3.Connection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def add_records(con, records) -> int:
    before = con.total_changes
    con.executemany(
        "INSERT OR IGNORE INTO records (id,source,author_hash,text,context,url,created,rating) "
        "VALUES (:id,:source,:author_hash,:text,:context,:url,:created,:rating)",
        (r.model_dump() for r in records))
    con.commit()
    return con.total_changes - before


def add_complaint(con, record_id: str, c: Complaint) -> None:
    row = c.model_dump(exclude={"record"}) | {"record_id": record_id}
    cols = ",".join(row)
    con.execute(f"INSERT INTO complaints ({cols}) VALUES ({','.join(':' + k for k in row)})", row)
