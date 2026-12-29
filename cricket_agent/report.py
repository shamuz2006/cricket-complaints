"""Problems ranked by how often they occur, in tiers. Quotes stay out unless asked for."""
from .cluster import MIN_INSTANCES, tier


def ranked(con, top: int | None = None):
    """An instance is one person reporting the problem, however often they repeat it."""
    return con.execute(
        """SELECT k.id, k.label, COUNT(DISTINCT r.author_hash) instances,
             AVG(c.severity_score) severity, AVG(c.workaround_effort) effort,
             AVG(c.product_solvable) solvable
           FROM clusters k JOIN complaints c ON c.cluster_id = k.id
           JOIN records r ON r.id = c.record_id
           GROUP BY k.id HAVING instances >= ? ORDER BY instances DESC, severity DESC LIMIT ?""",
        (MIN_INSTANCES, top or -1)).fetchall()


def quotes(con, cluster_id: int, limit: int = 5):
    return con.execute(
        """SELECT c.*, r.source, r.url, r.context FROM complaints c JOIN records r ON r.id = c.record_id
           WHERE c.cluster_id = ? GROUP BY r.author_hash
           ORDER BY c.severity_score + c.workaround_effort DESC, c.id LIMIT ?""",
        (cluster_id, limit)).fetchall()


def markdown(con, top: int | None = None, with_quotes: bool = False) -> str:
    out, current = [], None
    rows = ranked(con, top)
    for i, c in enumerate(rows, 1):
        if tier(c["instances"]) != current:
            current = tier(c["instances"])
            out += ["", f"## {current} instances", "",
                    "| Rank | Problem | Instances | Severity (1-5) | Solvable by a product |",
                    "| ---: | :--- | ---: | ---: | ---: |"]
        out.append(f"| {i} | {c['label']} | {c['instances']} | {c['severity']:.1f} | {c['solvable']:.0%} |")
    if with_quotes:
        for i, c in enumerate(rows, 1):
            out += ["", f"### {i}. {c['label']}"]
            out += [f"- \"{q['exact_quote']}\" (severity {q['severity_score']}, {q['source']})"
                    for q in quotes(con, c["id"])]
    return "\n".join(out).strip()
