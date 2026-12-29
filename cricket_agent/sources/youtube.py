"""Comments on cricket gear and coaching videos, through the YouTube Data API v3."""
import os

import requests

from ..models import Record, hash_author

API = "https://www.googleapis.com/youtube/v3"
QUERIES = ["cricket gloves review", "cricket helmet review", "cricket pads review",
           "cricket shoes review", "cricket kit bag review", "cricket bat repair",
           "club cricket injury", "wicket keeping gloves review", "cricket net practice at home"]


def fetch(limit: int = 20, **_):
    key = os.getenv("YOUTUBE_API_KEY")
    if not key:
        raise RuntimeError("YouTube is off: set YOUTUBE_API_KEY")
    for query in QUERIES:
        r = requests.get(f"{API}/search", timeout=30, params={
            "key": key, "q": query, "part": "snippet", "type": "video", "maxResults": min(limit, 50)})
        r.raise_for_status()
        for video in r.json()["items"]:
            vid = video["id"]["videoId"]
            c = requests.get(f"{API}/commentThreads", timeout=30, params={
                "key": key, "videoId": vid, "part": "snippet", "maxResults": 100,
                "order": "relevance", "textFormat": "plainText"})
            if c.status_code in (403, 404) and "quota" not in c.text.lower():
                continue  # comments are turned off
            c.raise_for_status()
            for t in c.json()["items"]:
                s = t["snippet"]["topLevelComment"]["snippet"]
                yield Record(id=f"youtube:{t['id']}", source="youtube",
                             author_hash=hash_author("youtube", s["authorDisplayName"]),
                             text=s["textDisplay"], context=video["snippet"]["title"],
                             url=f"https://www.youtube.com/watch?v={vid}&lc={t['id']}",
                             created=s["publishedAt"][:10])
