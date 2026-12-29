"""Follow-up searches for the top problems: does a product exist, and do people still complain?"""
from pydantic import BaseModel

from .llm import ask
from .report import quotes, ranked


class Plan(BaseModel):
    problem: str
    existing_product_searches: list[str]
    complaints_about_those_products_searches: list[str]
    interview_questions: list[str]


class Plans(BaseModel):
    plans: list[Plan]


SYSTEM = """For each cricket problem, write what is needed to test whether it is a real product gap:
three web searches for products that already solve it, three for complaints about those products,
and four open, non-leading interview questions about what players did last time it happened."""


def run(con, top: int = 3, ranks: list[int] | None = None) -> str:
    rows = ranked(con)
    chosen = [rows[i - 1] for i in ranks] if ranks else rows[:top]
    text = "\n\n".join(f"{c['label']}\n" + "\n".join(f"- {q['core_problem']}" for q in quotes(con, c["id"]))
                       for c in chosen)
    out = []
    for p in ask(SYSTEM, text, Plans).plans:
        out += [f"## {p.problem}", "**Existing products**", *[f"- {s}" for s in p.existing_product_searches],
                "**Complaints about them**", *[f"- {s}" for s in p.complaints_about_those_products_searches],
                "**Interview questions**", *[f"- {s}" for s in p.interview_questions], ""]
    return "\n".join(out)
