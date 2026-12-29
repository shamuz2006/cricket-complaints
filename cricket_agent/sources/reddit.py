"""Reddit through the official API. Needs credentials that Reddit has approved."""
import os
import time

from ..models import Record, hash_author

SUBREDDITS = ["Cricket", "ClubCricket", "MLC", "CricketAus", "EnglandCricket", "IndiaCricket"]
QUERIES = ["gloves OR pads OR helmet", "bat broke OR bat crack", "kit bag", "spikes OR shoes",
           "injury OR pain OR sore", "nets OR training", "umpire OR scoring", "heat OR sweat"]


def fetch(limit: int = 100, **_):
    needed = ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT")
    if missing := [k for k in needed if not os.getenv(k)]:
        raise RuntimeError(f"Reddit is off: set {', '.join(missing)} once Reddit approves access")
    import praw
    reddit = praw.Reddit(client_id=os.environ[needed[0]], client_secret=os.environ[needed[1]],
                         user_agent=os.environ[needed[2]])
    for sub in SUBREDDITS:
        for query in QUERIES:
            for post in reddit.subreddit(sub).search(query, sort="new", limit=limit):
                post.comments.replace_more(limit=0)
                items = [(post.id, post.author, f"{post.title}. {post.selftext}", post.created_utc)]
                items += [(c.id, c.author, c.body, c.created_utc) for c in post.comments]
                for id_, author, text, created in items:
                    yield Record(id=f"reddit:{id_}", source="reddit",
                                 author_hash=hash_author("reddit", str(author or id_)), text=text,
                                 context=f"r/{sub}: {post.title}",
                                 url=f"https://www.reddit.com{post.permalink}",
                                 created=time.strftime("%Y-%m-%d", time.gmtime(created)))
