"""Command line: python -m cricket_agent <command>"""
import argparse
import os
from pathlib import Path

from . import cluster, db, extract, relevance, report, validate
from .sources import SOURCES


def load_env(path=Path(".env")):
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and value.strip() and not line.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


def collect(con, names, **options):
    for name in names:
        try:
            print(f"{name}: {db.add_records(con, SOURCES[name](**options))} new records")
        except RuntimeError as e:
            print(f"{name}: skipped. {e}")


def weekly(limit):
    con = db.connect()
    collect(con, ["stackexchange", "reddit", "youtube"])
    print(extract.select(con), "records selected")
    relevance.run(con)
    extract.run(con, limit)
    cluster.run(con)
    print(report.markdown(con))


def main():
    load_env()
    p = argparse.ArgumentParser(prog="cricket_agent")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect", help="fetch from sources")
    c.add_argument("sources", nargs="+", choices=SOURCES)
    c.add_argument("--path", help="file for the import source")
    sub.add_parser("relevance", help="ask the LLM which records are about the sport")
    c = sub.add_parser("extract", help="extract complaints from records about the sport")
    c.add_argument("--limit", type=int, default=1000)
    c = sub.add_parser("cluster", help="generalise into distinct problems and rank by frequency")
    c.add_argument("--distance", type=float, default=0.12)
    c = sub.add_parser("report", help="print the ranking")
    c.add_argument("--top", type=int, help="default: all")
    c.add_argument("--quotes", action="store_true")
    c = sub.add_parser("validate", help="searches and interview questions for the top problems")
    c.add_argument("--top", type=int, default=3)
    c.add_argument("--ranks", type=int, nargs="+", help="pick problems by their rank instead")
    c = sub.add_parser("schedule", help="run the whole pipeline every Monday at 06:00")
    c.add_argument("--limit", type=int, default=1000)
    a = p.parse_args()

    if a.cmd == "schedule":
        from apscheduler.schedulers.blocking import BlockingScheduler
        s = BlockingScheduler()
        s.add_job(weekly, "cron", day_of_week="mon", hour=6, args=[a.limit])
        print("Scheduled for Mondays at 06:00. Keep this running.")
        return s.start()

    con = db.connect()
    if a.cmd == "collect":
        collect(con, a.sources, **({"path": a.path} if a.path else {}))
    elif a.cmd == "relevance":
        print(extract.select(con), "records selected")
        relevance.run(con)
    elif a.cmd == "extract":
        extract.run(con, a.limit)
    elif a.cmd == "cluster":
        cluster.run(con, a.distance)
        print(report.markdown(con))
    elif a.cmd == "report":
        print(report.markdown(con, a.top, a.quotes))
    elif a.cmd == "validate":
        print(validate.run(con, a.top, a.ranks))


if __name__ == "__main__":
    main()
