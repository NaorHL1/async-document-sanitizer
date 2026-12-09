# Async Document Sanitizer

FastAPI accepts a document, a Celery worker masks PII with Microsoft Presidio, and PostgreSQL keeps the result. `main.py` is the API, `tasks.py` the worker.

## Verify

- API tests, no containers or NLP model: `uv run --no-project --with-requirements requirements-test.txt python -m pytest -q tests`
- Full stack: `docker compose up -d --build` (needs a local `.env` with `DB_PASSWORD` and `JWT_SECRET`)

## Gotchas

- The container installs from `requirements.txt`, which is UTF-16 encoded. `pyproject.toml` does not list all runtime dependencies.
- Tests replace the `tasks` module with a stub (`tests/conftest.py`), so they do not check redaction quality. There is no redaction eval yet.
- Never put real personal data in tests, fixtures or logs.
- Never read or print `.env`.

## How we work here

- The repo owner writes the core logic: redaction rules, authentication, the task pipeline and failure handling. The agent guides in small steps and reviews.
- The agent writes tests, boilerplate, CI, configuration and docs.
- Every real design choice: give 2 or 3 options with trade-offs, recommend one, wait for the owner's pick, then record it as an ADR in `docs/adr/` (start from `docs/adr/TEMPLATE.md`).
- Core files are write-protected for the agent in `.claude/settings.json`; only the owner lifts that.
- Do not merge pull requests or push to `main`.
- If the `fde-mentor` skill is available, load it before design or implementation work.
