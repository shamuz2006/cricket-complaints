"""Cricket questions from Sports Stack Exchange (public API, CC BY-SA)."""
import html
import re
import time

import requests

from ..models import Record, hash_author


def fetch(limit: int = 1000, **_):
    page, seen = 1, 0
    while seen < limit:
        r = requests.get("https://api.stackexchange.com/2.3/questions", timeout=30, params={
            "site": "sports", "tagged": "cricket", "pagesize": 100, "page": page,
            "filter": "withbody", "sort": "creation"})
        r.raise_for_status()
        data = r.json()
        for q in data["items"]:
            seen += 1
            body = html.unescape(re.sub(r"<[^>]+>", " ", q["body"]))
            yield Record(
                id=f"stackexchange:{q['question_id']}", source="stackexchange",
                author_hash=hash_author("stackexchange", str(q["owner"].get("user_id", q["question_id"]))),
                text=f"{html.unescape(q['title'])}. {' '.join(body.split())}",
                context="Sports Stack Exchange question tagged cricket", url=q["link"],
                created=time.strftime("%Y-%m-%d", time.gmtime(q["creation_date"])))
        if not data["has_more"]:
            return
        page += 1
        time.sleep(data.get("backoff", 0.2))
