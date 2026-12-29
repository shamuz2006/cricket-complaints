# Functionality decisions

What the agent does. How it is built is in [SYSTEM_DESIGN_DECISIONS.md](SYSTEM_DESIGN_DECISIONS.md).

## FD-1: Focus on people playing cricket
- **Date:** 2026-12-29
- **Status:** Superseded by FD-6
- **Decision:** Players, wicketkeepers, youth players and their parents, and umpires are in scope. Spectator complaints are tagged but do not count towards the ranking.
- **Why:** The stated business goal is a product for people playing cricket.

## FD-2: Only product-solvable complaints count
- **Date:** 2026-12-29
- **Status:** Superseded by FD-6
- **Decision:** Exclude venting about results, selection or teams, and seller or delivery problems such as late or wrong items.
- **Why:** They are common but do not point to a product to design.

## FD-3: An LLM decides whether "cricket" means the sport
- **Date:** 2026-12-29
- **Status:** Accepted (requested by the user)
- **Context:** Keyword matches included dartboards (Cricket is a darts game), fishing lures, feeder insects and phone brands.
- **Decision:** If the keyword is in the passage, the LLM judges the passage. If not, it judges the page data: product details, thread title or video title. Unclear items are rejected. Only items judged to be the sport reach complaint extraction.
- **Consequence:** Replaces the earlier keyword blocklist. Costs one extra LLM pass, reduced by judging each page once.

## FD-4: Quotes must exist in the source
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** A complaint is dropped if its quote cannot be found in the original text (ignoring case and punctuation).
- **Why:** Prevents invented evidence.

## FD-5: Opportunity score
- **Date:** 2026-12-29
- **Status:** Superseded by FD-7
- **Decision:** Score = unique people x average severity x average workaround effort. Each person counts once per problem. Workaround effort runs from 1 (none mentioned) to 5 (major cost, or gives up playing), so it never zeroes a score.
- **Consequence:** The score favours problems that are well represented in the sources, so it is a shortlist, not proof of demand.

## FD-6: Any problem related to the sport counts
- **Date:** 2026-12-29
- **Status:** Accepted (requested by the user). Supersedes FD-1 and FD-2.
- **Decision:** Extract every problem connected to cricket, whoever has it and whether or not it looks solvable: gear, injury, facilities, umpiring, rules, cost, clubs, selection, the professional game, watching, and buying gear. `product_solvable` is a label for filtering and never removes a problem or changes its score.
- **Consequence:** The ranking mixes product problems with others. Use the category and solvable filters to narrow it.

## FD-7: Rank distinct problems by how often they occur
- **Date:** 2026-12-29
- **Status:** Accepted (requested by the user). Supersedes FD-5.
- **Decision:** Complaints are generalised into key, distinct problems and ranked by frequency in tiers: more than 40 instances, 30 to 40, 20 to 29, fewer than 20. One instance is one person reporting the problem, so repeats by the same person count once. Exactly 30 goes in the 30 to 40 tier. Problems with fewer than 3 instances are not shown.
- **Details:** Severity breaks ties and is shown for information. Complaints too vague to identify a problem ("poor quality") are left out and their number is reported.
- **Consequence:** Counts depend on what the sources contain. A problem that is rare in gear reviews, such as injury, can still be common among players.
