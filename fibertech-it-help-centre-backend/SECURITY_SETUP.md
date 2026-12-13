# FIBERTECH IT Help Centre — RBAC, ticket ownership, rate limits, SMTP

## Roles and access
- **Customer:** verified by a one-time code sent to their email. `GET /api/my-tickets` only returns records matching the verified email claim.
- **Admin:** configured through `ADMIN_EMAIL` and `ADMIN_PASSWORD`. Admin bearer token protects ticket queue and ticket updates.
- Unauthenticated access: may submit a ticket and view public knowledge-base content, but cannot read ticket lists, private ticket details, or modify ticket status.

## Abuse protections
- Ticket submissions: max 5/hour per source IP and 5/hour per normalized email.
- Verification code requests: max 5/10 minutes per IP and 3/10 minutes per email.
- Codes expire in 10 minutes; maximum 5 verification attempts per code.
- Admin sign-in: max 5 attempts per IP per 10 minutes.
- These limits are in-process and are appropriate only for a single process/demo. For multi-worker or multi-instance production, move rate limiting to Redis or another shared store.

## Setup
1. Copy `.env.example` to `.env` and set real secrets. Do not commit `.env`.
2. Set `AUTH_SECRET` to a random value (32+ characters), `ADMIN_EMAIL`, and a strong `ADMIN_PASSWORD`.
3. SMTP for Gmail: use an App Password, not your normal account password. Configure `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USERNAME`, `SMTP_PASSWORD`, and `SMTP_FROM`.
4. Install requirements and run database migrations: `flask --app app db upgrade` (from backend project root, in your virtual environment).
5. Run the Flask API. In development, set `FLASK_DEBUG=0` for security testing.
6. Frontend routes: `/my-tickets` customer email verification portal; `/admin` admin ticket console. `/check-ticket` and `/ticket-status` now route to the authenticated ticket portal.

## Important
- SMTP and admin credentials are intentionally not included in this archive.
- Ticket IDs alone no longer grant ticket details. Customer must verify ownership by email.
- JWT bearer tokens expire in one hour. Keep them in page memory/session and never log them.
- Before public deployment: use HTTPS, secure secret management, shared rate-limit storage, and review proxy/IP trust settings. Do not blindly trust `X-Forwarded-For` unless proxy configuration is validated.
