# Cricket Pain-Point Discovery Agent

Goal: find a common, serious, product-solvable problem for people playing cricket, backed by real evidence, before designing a product.

## Decision logs (standing instruction from the user)

Keep important decisions in two separate files, updated in the same change that makes the decision:

- `docs/SYSTEM_DESIGN_DECISIONS.md`: how it is built (architecture, storage, libraries, data access, models).
- `docs/FUNCTIONALITY_DECISIONS.md`: what it does (which complaints count, scoring, filters, outputs).

Add new entries at the end with the next number. When a decision changes, mark the old entry "Superseded by ..." instead of deleting it.

## Rules

- Never commit raw user content (`data/` is gitignored) or usernames.
- Only collect from sources whose terms allow it. Do not scrape Reddit, Instagram or Facebook directly.
- Never present synthetic or test data as market evidence.

## Running

Use uv for everything: `uv sync`, `uv run python -m cricket_agent ...`, `uv run pytest`. Never call pip or the system Python.
