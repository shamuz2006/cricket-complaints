"""Cheap filter before the LLM: drops spam and happy reviews with no sign of a problem.

It does not decide whether a text is about cricket. relevance.py does that with an LLM.
"""
import re

SPAM = re.compile(r"\b(betting|satta|bet365|1xbet|dream11|telegram|whatsapp me|promo code|"
                  r"guaranteed (win|tips))\b", re.I)
FRICTION = re.compile(
    r"\b(but|however|unfortunately|wish|hate|annoy\w*|problem|issue|too (small|big|heavy|tight|"
    r"loose|hard|soft|expensive|hot|short|long|narrow)|can'?t|cannot|couldn'?t|doesn'?t|didn'?t|"
    r"won'?t|broke\w*|break\w*|crack\w*|tore|torn|tear\w*|rip\w*|split|slip\w*|slid\w*|fell|"
    r"falls?|loose|uncomfortable|blister\w*|sweat\w*|fog\w*|hurt\w*|pain\w*|sore|bruis\w*|"
    r"injur\w*|fractur\w*|smell\w*|stink\w*|sunburn|heat|expensive|worn?|wore|returned|"
    r"disappoint\w*|poor|bad|tape[ds]?|had to|instead)\b", re.I)


def is_candidate(text: str, rating: float | None = None) -> bool:
    if len(text) < 15 or SPAM.search(text):
        return False
    # Only happy reviews need a friction word. Everything else goes to the LLM.
    return rating is None or rating <= 3 or bool(FRICTION.search(text))
