"""Cricket reviews from Amazon Reviews 2023 (McAuley Lab). Internal research use only.

Streams about 13 GB once and keeps only the cricket lines in data/raw.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

from ..models import Record, hash_author

BASE = "https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/resolve/main/raw"
META_URL = f"{BASE}/meta_categories/meta_Sports_and_Outdoors.jsonl"
REVIEWS_URL = f"{BASE}/review_categories/Sports_and_Outdoors.jsonl"
RAW = Path("data/raw")
PARENT = re.compile(rb'"parent_asin": "(\w+)"')
SPORT = re.compile(rb"\bcricket\b", re.I)


def _stream(url: str, keep, out: Path) -> None:
    """Write matching lines to `out`, resuming if the connection drops."""
    tmp, done, total, tail = out.with_suffix(".part"), 0, None, b""
    out.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    with tmp.open("wb") as f:
        while total is None or done < total:
            before = done
            try:
                with requests.get(url, headers={"Range": f"bytes={done}-"}, stream=True,
                                  timeout=60) as r:
                    r.raise_for_status()
                    total = int(r.headers["Content-Range"].split("/")[1])
                    for chunk in r.iter_content(1 << 22):
                        done += len(chunk)
                        *lines, tail = (tail + chunk).split(b"\n")
                        f.writelines(line + b"\n" for line in lines if keep(line))
            except requests.RequestException:
                failures = 0 if done > before else failures + 1
                if failures > 5:
                    raise
        if tail and keep(tail):
            f.write(tail + b"\n")
    tmp.rename(out)


def cricket_products(path: Path) -> dict[str, str]:
    """Page data for products with the keyword in the title or categories. An LLM judges them later."""
    products = {}
    for line in path.open():
        m = json.loads(line)
        title, cats = m.get("title") or "", " ".join(m.get("categories") or [])
        if re.search(r"\bcricket\b", f"{title} {cats}", re.I):
            about = " ".join(m.get("features") or []) + " " + " ".join(m.get("description") or [])
            products[m["parent_asin"]] = f"{title} | {cats} | {about[:300]}".strip(" |")
    return products


def fetch(**_):
    meta, reviews = RAW / "amazon_meta.jsonl", RAW / "amazon_reviews.jsonl"
    if not meta.exists():
        _stream(META_URL, lambda b: SPORT.search(b), meta)
    products = cricket_products(meta)
    if not reviews.exists():
        ids = {p.encode() for p in products}
        _stream(REVIEWS_URL,
                lambda b: ((m := PARENT.search(b)) and m[1] in ids) or SPORT.search(b), reviews)
    for line in reviews.open():
        r = json.loads(line)
        yield Record(
            id=f"amazon:{r['user_id']}:{r['asin']}:{r['timestamp']}"[:120], source="amazon",
            author_hash=hash_author("amazon", r["user_id"]),
            text=f"{r['title']}. {r['text']}", context=products.get(r["parent_asin"], ""),
            url=f"https://www.amazon.com/dp/{r['parent_asin']}", rating=r["rating"],
            created=datetime.fromtimestamp(r["timestamp"] / 1000, timezone.utc).date().isoformat())
