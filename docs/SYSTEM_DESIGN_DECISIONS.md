# System design decisions

How the agent is built. What it does is in [FUNCTIONALITY_DECISIONS.md](FUNCTIONALITY_DECISIONS.md).

## SD-1: Sources are plug-in connectors, not a Reddit-only pipeline
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** The original plan starts with Reddit through PRAW. Reddit now requires approval before any API access, treats commercial use separately, and disallows all bots in robots.txt.
- **Decision:** Every source produces the same record format. The Reddit connector uses only the official API and stays off until approved credentials exist.
- **Consequence:** The pipeline can run today on open sources, and Reddit can be added without changing later stages.

## SD-2: No scraping around platform restrictions
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** No unofficial Reddit mirrors, and no logged-in browser automation for Facebook or Instagram.
- **Consequence:** Less data at first, but the business does not rest on data it was not allowed to collect.

## SD-3: First sources are Amazon Reviews 2023 and Stack Exchange
- **Date:** 2026-12-29
- **Status:** Accepted for problem discovery only
- **Context:** Both can be reached without credentials. The Amazon set (McAuley Lab) has reviews of cricket gear. Its maintainers say it was released primarily for research and do not assign a license.
- **Decision:** Use it for internal exploration. Do not redistribute the reviews. Get legal advice before any commercial use of the data itself.
- **Consequence:** Skews towards US Amazon buyers and equipment. Data ends in 2023.

## SD-4: uv manages Python, the virtual environment and dependencies
- **Date:** 2026-12-29
- **Status:** Accepted (requested by the user)
- **Decision:** Dependencies live in `pyproject.toml` and `uv.lock`. Run everything with `uv run`, which uses the project's `.venv`.

## SD-5: SQLite instead of a hosted vector database
- **Date:** 2026-12-29
- **Status:** Accepted
- **Decision:** Records, complaints and embeddings live in `data/cricket.db`. Embeddings come from a local model (`BAAI/bge-small-en-v1.5`).
- **Why:** Thousands of rows do not need Supabase or Pinecone. No account, no cost. `fastembed` was the first choice but its runtime has no Python 3.15 build.

## SD-6: LLM through the Claude CLI by default, Gemini as an option
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** No LLM API key was available. The Claude CLI was already logged in.
- **Decision:** Use Haiku through `claude -p` with a JSON schema, and set `LLM_BACKEND=gemini` to switch. The model gets no tools because it reads untrusted text.
- **Consequence:** Runs use the Claude plan's usage limits. Failed batches stay unprocessed and are retried on the next run.

## SD-7: Agglomerative clustering, then an LLM merge
- **Date:** 2026-12-29
- **Status:** Superseded by SD-8
- **Decision:** Group embeddings by cosine distance, then have the LLM merge and name groups.
- **Why:** Needs no preset number of clusters (unlike K-Means) and has one understandable setting. The LLM catches the same problem in different words.

## SD-8: Embeddings draft the problem list, the LLM assigns every complaint
- **Date:** 2026-12-29
- **Status:** Accepted. Supersedes SD-7.
- **Context:** On 2,105 real complaints, no distance setting gave usable counts. At 0.12 more than half were left ungrouped. At 0.20 and above, different bat problems merged.
- **Decision:** Tight clusters (0.12) feed one call to a stronger model that writes the list of distinct problems. A cheaper model then assigns each complaint to one problem or none.
- **Consequence:** Every complaint is considered, so counts are meaningful. The list can vary between runs because an LLM writes it.

## SD-9: No Facebook or Instagram collector
- **Date:** 2026-12-29
- **Status:** Accepted, open to change by the user
- **Context:** The original plan suggested third-party scrapers such as Apify. Direct scraping conflicts with SD-2.
- **Decision:** Offer a YouTube connector (official API) and a CSV/JSONL importer for interviews, surveys and permitted exports.
