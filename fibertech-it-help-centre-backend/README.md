

# FIBERTECH IT Help Centre — Backend

Backend API for the FIBERTECH IT Help Centre project.

## Technology Stack

- Python
- Flask
- SQLite
- SQLAlchemy
- Pydantic
- pytest

## Current Phase

Phase 6 — Python & Flask

The current implementation provides a Flask API with article data stored temporarily in Python data structures.

## Project Structure

```text
app/
├── __init__.py
├── config.py
├── routes.py
└── data/
    ├── __init__.py
    └── articles.py



## Phase 9 — Frontend Taxonomy

The backend now supports the frontend hierarchy:

```text
Category
  ↓
Subcategory
  ↓
Issue
  ↓
Article
  ↓
Tags
```

The existing 90 articles, 134 tags, article IDs, article slugs, and Help Request schema are preserved. The frontend taxonomy contains 27 visible subcategories and 156 visible issues. Existing articles that do not yet have a safe frontend mapping are retained under hidden `Legacy Knowledge Base` taxonomy nodes.

After applying migrations, run the seed command so the hierarchy and article-to-issue assignments are populated:

```powershell
flask db upgrade
flask seed
```

New hierarchy endpoints are available under `/api/categories/<category_slug>/subcategories/...`. Existing Phase 8 article, category, tag, and help-request endpoints keep their response contracts.

## Ticket Tracking Architecture

Help requests now use a unique public Ticket ID in the format `FT-YYYY-000001`.

### Ticket lifecycle

`OPEN → REVIEWING → IN_PROGRESS → RESOLVED → CLOSED`

Each status transition is recorded in `ticket_status_history`, providing a chronological tracking timeline.

### Ticket endpoints

- `POST /api/help-requests` — create a ticket and receive its Ticket ID.
- `GET /api/help-requests/ticket/<ticket_id>` — exact Ticket ID lookup for public status tracking.
- `GET /api/help-requests/<request_id>` — internal numeric-ID lookup.
- `PATCH /api/help-requests/<request_id>` — update ticket data/status with validated lifecycle transitions.

The `help_requests.ticket_id` column has a database-level unique constraint/index, while the numeric primary key is used as the deterministic source for generating non-repeating public Ticket IDs.

