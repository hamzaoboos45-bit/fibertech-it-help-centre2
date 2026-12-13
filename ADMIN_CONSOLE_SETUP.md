# Admin Console — Setup & Operations

## What's included

- Live admin overview backed by the database: ticket totals, status totals, seven-day ticket activity, staff counts, recent tickets, and API/database health.
- Ticket management: search, status filtering, detail view, status timeline, and protected status changes.
- Staff management: list, create, edit, activate/deactivate, role changes, password reset, and delete.
- Roles: `admin`, `analyst`, and `support`. Admins manage staff accounts; all staff roles can access the overview and ticket workflow.
- Environment administrator: the `ADMIN_EMAIL` / `ADMIN_PASSWORD` account remains available as a bootstrap administrator and is displayed as a protected system account in the staff list.
- Staff passwords are stored using Werkzeug password hashing. Plain-text passwords are never returned by the API.

## Backend configuration

Set these variables in the backend environment (do not commit the real `.env` file):

```env
AUTH_SECRET=generate-a-random-secret-at-least-32-characters-long
ADMIN_EMAIL=admin@your-company.example
ADMIN_PASSWORD=use-a-strong-unique-password
```

The SMTP values belong only in the private backend `.env` file. Never put them in the frontend environment or source control.

## Apply the database migration

From the backend directory, with the virtual environment activated:

```powershell
flask db upgrade
```

This creates the `users` table. Existing ticket and knowledge-base tables are not dropped or recreated.

## Start the backend

```powershell
python -m app.app
```

## Start the frontend

From the frontend directory:

```powershell
npm install
npm run dev
```

Open `/admin`.

## API access

- `POST /api/admin/login`
- `GET /api/admin/dashboard` — staff roles
- `GET /api/admin/tickets` — staff roles
- `PATCH /api/help-requests/<id>` — staff roles
- `DELETE /api/admin/tickets/<id>` — administrators only
- `GET /api/admin/users` — administrators only
- `POST /api/admin/users` — administrators only
- `PATCH /api/admin/users/<id>` — administrators only
- `DELETE /api/admin/users/<id>` — administrators only

The raw internal ticket list and internal numeric ticket lookup remain protected because they contain requester contact information. Public tracking should use the public Ticket ID endpoint.

## Important security note

The environment administrator is intentionally protected from editing/deletion in the UI. Create a database-backed administrator from User Management if you need an additional administrator account. The API also prevents deleting, deactivating, or demoting the last active database administrator.
