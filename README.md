# Cricket Pain-Point Discovery Agent

Collects what people say about cricket, keeps only text about the sport, extracts every problem mentioned, and ranks the recurring ones. The aim is to find a real problem worth building a product for.

## How it works

1. **Collect** posts, comments and reviews into a local SQLite database. Authors are stored only as hashes.
2. **Filter** out spam and happy reviews that mention no problem.
3. **Check relevance.** An LLM decides whether "cricket" means the sport, using the passage or, if the word is not there, the page details.
4. **Extract** every problem as structured data. Quotes that are not in the source are dropped.
5. **Generalise and rank.** Complaints become distinct problems, ranked by how many people report them.
6. **Validate** the top problems with follow-up searches and interview questions.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and a logged-in [Claude Code](https://claude.com/claude-code), or a Gemini key.

```sh
uv sync
uv run python -m cricket_agent collect stackexchange amazon   # amazon streams 13 GB once
uv run python -m cricket_agent relevance
uv run python -m cricket_agent extract --limit 1000
uv run python -m cricket_agent cluster
uv run python -m cricket_agent report --quotes
uv run python -m cricket_agent validate
uv run streamlit run dashboard.py
uv run pytest
```

`uv run python -m cricket_agent schedule` repeats the pipeline every Monday while it is running.

## Sources

| Source | Status |
| :--- | :--- |
| Sports Stack Exchange | Works, no key needed |
| Amazon Reviews 2023 | Works, no key needed. No license is stated, so use it for internal research only |
| YouTube comments | Needs a `YOUTUBE_API_KEY`. Not yet tested against the live API |
| Reddit | Needs Reddit's approval and credentials. Not yet tested against the live API |
| CSV or JSONL import | For interviews, surveys and exports you are allowed to use |

Copy `.env.example` to `.env` to add keys. Collected data stays in `data/`, which is not committed.

## Results and decisions

- [Findings](docs/FINDINGS.md) and [validation plan](docs/VALIDATION_PLAN.md)

- [System design decisions](docs/SYSTEM_DESIGN_DECISIONS.md)
- [Functionality decisions](docs/FUNCTIONALITY_DECISIONS.md)
