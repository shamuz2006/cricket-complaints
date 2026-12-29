import numpy as np

from cricket_agent import cluster, db, extract, relevance, report
from cricket_agent.models import Complaint, ComplaintBatch, Record
from cricket_agent.prefilter import is_candidate


def record(n, author="a", text="The palm of my batting gloves tore after three games."):
    return Record(id=f"t:{n}", source="t", author_hash=author, text=text)


def complaint(n=1, quote="palm of my batting gloves tore", **kw):
    return Complaint(**{"record": n, "user_role": "batter", "moment_in_journey": "during_game",
                        "region": "unknown", "category": "equipment_durability", "item": "gloves",
                        "core_problem": "Glove palms tear", "existing_workaround": "",
                        "severity_score": 4, "workaround_effort": 2, "product_solvable": True, "exact_quote": quote} | kw)


def test_prefilter():
    assert is_candidate("The straps on my pads keep slipping when I run between wickets")
    assert not is_candidate("Lovely set, my son plays with it every single day of the week", rating=5)
    assert is_candidate("Nobody turns up to umpire our Sunday games")
    assert is_candidate("Middle stump leans over every single time you set it up", rating=2)


def test_invented_quotes_are_rejected():
    con = db.connect(":memory:")
    db.add_records(con, [record(1)])
    rows = con.execute("SELECT * FROM records").fetchall()
    batch = ComplaintBatch(complaints=[complaint(), complaint(quote="never said"), complaint(n=9)])
    assert extract.store(con, rows, batch) == (1, 2)


def test_failed_batch_is_retried(monkeypatch):
    con = db.connect(":memory:")
    db.add_records(con, [record(1)])
    extract.select(con)
    con.execute("UPDATE records SET is_cricket = 1")

    def fail(*_):
        raise RuntimeError("limit")
    monkeypatch.setattr(extract, "ask", fail)
    extract.run(con)
    assert con.execute("SELECT processed FROM records").fetchone()[0] == 0


def test_tiers():
    assert [cluster.tier(n) for n in (41, 40, 30, 29, 20, 19)] == [
        "More than 40", "30 to 40", "30 to 40", "20 to 29", "20 to 29", "Fewer than 20"]


def test_ranked_by_people_and_skipped_items_are_asked_again(monkeypatch):
    con = db.connect(":memory:")
    db.add_records(con, [record(i, author=a) for i, a in enumerate("aabcdefg")])
    for i in range(8):
        db.add_complaint(con, f"t:{i}", complaint())
    con.execute("UPDATE complaints SET embedding = ?", (np.array([1, 0], "float32").tobytes(),))
    calls = []

    def fake(system, text, schema, strong=False):
        if schema is cluster.Problems:
            return cluster.Problems(problems=[cluster.Problem(label=x, covers="") for x in "xy"])
        calls.append(text)
        n = text.count("gloves:")
        # First call: skip the last complaint. People a, b, c get problem 2, the rest problem 1.
        found = range(n - 1) if len(calls) == 1 else range(n)
        return cluster.Assignments(assignments=[
            cluster.Assignment(item=i, problem=2 if len(calls) == 1 and i < 4 else 1) for i in found])
    monkeypatch.setattr(cluster, "ask", fake)
    cluster.run(con)
    assert len(calls) == 2
    assert [(r["label"], r["instances"]) for r in report.ranked(con)] == [("x", 4), ("y", 3)]


def test_relevance_uses_passage_then_page(monkeypatch):
    con = db.connect(":memory:")
    texts = {1: ("My cricket pads broke after a week of matches, poor", "Pads"),
             2: ("The live crickets arrived dead, very disappointed with it", "Pet food"),
             3: ("The straps broke after one week, very poor quality item", "Cricket pads"),
             4: ("The numbers wore off after one week, very poor quality", "Cricket dartboard")}
    db.add_records(con, [record(n, str(n), t).model_copy(update={"context": c})
                         for n, (t, c) in texts.items()])
    extract.select(con)
    asked = []

    def fake(items):
        asked.extend(items)
        return {i: "pads" in t for i, t in enumerate(items)}
    monkeypatch.setattr(relevance, "judge", fake)
    relevance.run(con)
    got = {r["id"]: r["is_cricket"] for r in con.execute("SELECT * FROM records")}
    assert got == {"t:1": 1, "t:2": 0, "t:3": 1, "t:4": 0}
    assert {"Cricket pads", "Cricket dartboard"} <= set(asked) and len(asked) == 4


def test_skipped_verdicts_stay_unjudged(monkeypatch):
    con = db.connect(":memory:")
    db.add_records(con, [record(1, text="My cricket pads broke after a week of matches")])
    extract.select(con)
    monkeypatch.setattr(relevance, "judge", lambda items: {})
    relevance.run(con)
    assert con.execute("SELECT is_cricket FROM records").fetchone()[0] is None
