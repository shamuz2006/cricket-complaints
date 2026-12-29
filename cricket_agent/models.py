"""Record formats shared by every stage."""
import hashlib
from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["player_amateur", "player_youth_parent", "wicketkeeper", "batter", "bowler",
               "umpire", "coach_organiser", "spectator", "unknown"]
Moment = Literal["before_game", "during_game", "after_game", "off_season", "unknown"]
Region = Literal["India", "Australia", "UK", "US", "Pakistan", "New Zealand", "South Africa",
                 "Other", "unknown"]
Category = Literal["equipment_fit_comfort", "equipment_durability", "equipment_performance",
                   "injury_prevention", "maintenance_hygiene", "venue_logistics", "training",
                   "umpiring_scoring", "rules", "cost", "team_club", "professional_game",
                   "spectating", "buying_delivery", "other"]


class Record(BaseModel):
    """One post, comment or review, from any source."""
    id: str
    source: str
    author_hash: str
    text: str
    context: str = ""  # page data: product details, thread or video title
    url: str = ""
    created: str = ""
    rating: float | None = None


class Complaint(BaseModel):
    """What the LLM extracts. One record can hold several complaints."""
    record: int = Field(description="Number of the input item this came from")
    user_role: Role
    moment_in_journey: Moment
    region: Region
    category: Category
    item: str = Field(description="Thing concerned, 1-3 words, e.g. 'batting gloves', 'umpiring'")
    core_problem: str = Field(description="The problem in one short, generic, brand-free sentence")
    existing_workaround: str = Field(description="What they do about it now, or empty")
    severity_score: int = Field(ge=1, le=5)
    workaround_effort: int = Field(ge=1, le=5)
    product_solvable: bool
    exact_quote: str = Field(description="Verbatim excerpt of the item, at most 200 characters")


class ComplaintBatch(BaseModel):
    complaints: list[Complaint]


def hash_author(source: str, author: str) -> str:
    return hashlib.sha256(f"{source}:{author}".encode()).hexdigest()[:16]
