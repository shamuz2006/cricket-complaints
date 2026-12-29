"""Import a CSV or JSONL file: interview notes, survey answers, or an export you may use.

Needs a `text` column. Optional: source, author, context, url, created, rating.
"""
import csv
import hashlib
import json
from pathlib import Path

from ..models import Record, hash_author


def fetch(path: str | None = None, **_):
    if not path:
        raise RuntimeError("Give a file: collect import --path notes.csv")
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        rows = csv.DictReader(f) if path.endswith(".csv") else map(json.loads, filter(str.strip, f))
        for row in rows:
            source, text = row.get("source") or "import", row["text"]
            digest = hashlib.sha256(f"{source}{row.get('author')}{text}".encode()).hexdigest()[:20]
            yield Record(id=f"{source}:{digest}", source=source,
                         author_hash=hash_author(source, row.get("author") or digest), text=text,
                         context=row.get("context") or "", url=row.get("url") or "",
                         created=row.get("created") or "", rating=row.get("rating") or None)
