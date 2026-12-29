"""Generalise complaints into distinct problems, count them, and rank them by frequency.

1. Embeddings group near-identical complaints.
2. The LLM turns those groups into a list of distinct problems.
3. The LLM assigns every complaint to one problem on the list, or to none.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from pydantic import BaseModel
from sklearn.cluster import AgglomerativeClustering

from .llm import ask

MODEL = "BAAI/bge-small-en-v1.5"
MIN_INSTANCES = 3
TIERS = [(41, "More than 40"), (30, "30 to 40"), (20, "20 to 29"), (0, "Fewer than 20")]


class Problem(BaseModel):
    label: str
    covers: str


class Problems(BaseModel):
    problems: list[Problem]


class Assignment(BaseModel):
    item: int
    problem: int


class Assignments(BaseModel):
    assignments: list[Assignment]


GENERALISE = """You receive groups of similar cricket complaints, each with its size and samples.
Write the list of key, distinct problems behind them, about 40 to 70 in total.

- One problem = one thing going wrong for one reason. "Bat breaks or cracks early" and "Bat is
  heavier than wanted" are two problems. Never write a catch-all such as
  "bat problems" or "poor quality, no specific failure". Leave vague complaints out.
- Generalise over wording, brand, age group and small variations.
- Keep different gear apart when the failure is specific to that gear (bat breaking, ball
  splitting). Combine gear when the problem is really the same one (wrong size sent, clothing and
  protective gear running small).
- Problems must not overlap: each complaint should clearly fit one.
- Include non-gear problems too: rules, umpiring, watching, injury, facilities, clubs, cost.
label: at most 10 words, brand-free. covers: one sentence on what belongs and what does not."""

ASSIGN = """You receive a numbered list of problems, then numbered cricket complaints. Assign each
complaint to the one problem it is an instance of. Use 0 if none truly fits, or if the complaint is
too vague to tell what went wrong (such as "poor quality"). Do not force a fit. Return exactly one
assignment per complaint."""


def tier(instances: int) -> str:
    return next(name for floor, name in TIERS if instances >= floor)


def embed(con) -> None:
    rows = con.execute("SELECT id, item, core_problem FROM complaints WHERE embedding IS NULL").fetchall()
    if rows:
        from sentence_transformers import SentenceTransformer
        vecs = SentenceTransformer(MODEL).encode([_text(r) for r in rows], normalize_embeddings=True)
        con.executemany("UPDATE complaints SET embedding = ? WHERE id = ?",
                        [(v.astype("float32").tobytes(), r["id"]) for v, r in zip(vecs, rows)])
        con.commit()


def group(vectors: np.ndarray, distance: float) -> np.ndarray:
    return AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average",
                                   distance_threshold=distance).fit_predict(vectors)


def _text(r) -> str:
    return f"{r['item']}: {r['core_problem']}"


def find_problems(rows, distance: float) -> list[Problem]:
    groups = {}
    for r, g in zip(rows, group(np.stack([np.frombuffer(r["embedding"], "float32") for r in rows]),
                                distance)):
        groups.setdefault(int(g), []).append(_text(r))
    lines = [f"({len(g)}) " + " | ".join(list(dict.fromkeys(g))[:4])
             for g in sorted(groups.values(), key=len, reverse=True) if len(g) >= 2]
    return ask(GENERALISE, "\n".join(lines), Problems, strong=True).problems


def assign(rows, problems: list[Problem], size: int = 75, workers: int = 10) -> dict[int, int]:
    """Problem number (from 1) per complaint id. 0 means no problem on the list fits."""
    listing = "\n".join(f"{i}. {p.label}: {p.covers}" for i, p in enumerate(problems, 1))

    def call(batch):
        text = "\n".join(f"[{i}] {_text(r)}" for i, r in enumerate(batch))
        found = ask(ASSIGN, f"PROBLEMS\n{listing}\n\nCOMPLAINTS\n{text}", Assignments).assignments
        return {batch[a.item]["id"]: a.problem for a in found
                if 0 <= a.item < len(batch) and 0 <= a.problem <= len(problems)}

    result, todo = {}, list(rows)
    for _ in range(3):  # ask again for any complaint the model skipped
        with ThreadPoolExecutor(workers) as pool:
            for part in pool.map(call, [todo[i:i + size] for i in range(0, len(todo), size)]):
                result |= part
        todo = [r for r in todo if r["id"] not in result]
        if not todo:
            return result
    raise RuntimeError(f"{len(todo)} complaints could not be assigned")


def run(con, distance: float = 0.12) -> None:
    embed(con)
    rows = con.execute("SELECT * FROM complaints").fetchall()
    problems = find_problems(rows, distance)
    assigned = assign(rows, problems)  # both LLM steps finish before the old ranking is replaced
    con.execute("DELETE FROM clusters")
    con.executemany("INSERT INTO clusters (id, label, covers) VALUES (?,?,?)",
                    [(i, p.label, p.covers) for i, p in enumerate(problems, 1)])
    con.executemany("UPDATE complaints SET cluster_id = ? WHERE id = ?",
                    [(p or None, c) for c, p in assigned.items()])
    con.commit()
    print(f"{len(rows)} complaints, {len(problems)} distinct problems, "
          f"{sum(p == 0 for p in assigned.values())} complaints too vague or one-off")
