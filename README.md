# Ticket Triage API

[![CI](https://github.com/Le00m/ticket-triage-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Le00m/ticket-triage-api/actions/workflows/ci.yml)

A small REST API that receives support tickets and classifies them by **area**
(infra, backend, frontend, data) and **priority** (low → critical), so they
reach the right team faster. Built with FastAPI, SQLAlchemy 2.0 and Pydantic v2,
tested with pytest, linted with Ruff, and shipped as a Docker image.

## Why

In L2 support, the first minutes of a ticket go into deciding *who* should look
at it and *how urgent* it is. This service automates that first pass with
transparent rules: every classification returns the keywords that triggered
it, and anything ambiguous is marked `unknown` so a human decides.

## Quick start

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
uvicorn triage_api.main:app --reload
```

Open <http://localhost:8000/docs> for the interactive OpenAPI docs.

With Docker:

```bash
docker build -t ticket-triage-api .
docker run -p 8000:8000 ticket-triage-api
```

Set `DATABASE_URL` to use PostgreSQL instead of the default SQLite file, e.g.
`postgresql+psycopg://user:pass@host/db` (install `psycopg[binary]`).

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Liveness check |
| `POST` | `/classify` | Classify a ticket without storing it |
| `POST` | `/tickets` | Classify and store a ticket |
| `GET` | `/tickets` | List tickets; filter by `area`, `priority`; paginate with `limit`, `offset` |
| `GET` | `/tickets/{id}` | Get one ticket |
| `GET` | `/stats` | Ticket counts by area and priority |

Example:

```bash
curl -s -X POST localhost:8000/tickets \
  -H 'Content-Type: application/json' \
  -d '{"title": "Pod OOM killed", "description": "Production deployment is down"}'
```

```json
{
  "area": "infra",
  "priority": "high",
  "confidence": 1.0,
  "matched_keywords": ["deployment", "oom", "pod"],
  "id": 1,
  "title": "Pod OOM killed",
  "description": "Production deployment is down",
  "created_at": "2026-12-28T15:04:05Z"
}
```

## How classification works

`src/triage_api/classifier.py` holds weighted keywords per area. Keywords match
whole words only, the highest score wins, and a tie or no match returns
`unknown`. Confidence is the winning score divided by the total score. Priority
comes from impact phrases (`site down`, `all users` → critical; `production`,
`blocked` → high; `how do I` → low).

## Development

```bash
pytest          # tests + coverage
ruff check .    # lint
ruff format .   # format
```

## Roadmap

- [ ] Optional LLM classifier behind the same interface, used only when rules return `unknown`
- [ ] PostgreSQL in `docker compose` with Alembic migrations
- [ ] API key authentication
- [ ] Deploy to a free tier and add a live demo link

## License

MIT, see [LICENSE](LICENSE).
