# FIBERTECH IT Help Centre — Security/RBAC Update

## What's included
- Flask backend: email verification-code authentication for customers, signed role tokens, admin login, ticket ownership checks, admin-only ticket queue and updates.
- Next.js frontend: `/my-tickets` email verification and owner-only ticket list; `/admin` minimal admin console.
- `/check-ticket` and `/ticket-status` now route to the email-verified ticket portal.
- Database migration adds the email OTP table.
- SMTP configuration template and security setup notes are included.

## Backend setup (Windows PowerShell)
1. Open terminal in `fibertech-it-help-centre-backend`.
2. Create/activate virtual environment: `python -m venv .venv` then `.venv\\Scripts\\Activate.ps1`.
3. Install packages: `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and fill in secrets/SMTP values.
5. Generate `AUTH_SECRET` privately with: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
6. Apply migrations: `flask --app app db upgrade`.
7. Run API: `flask --app app run --host 127.0.0.1 --port 5000`.

## Frontend setup
1. Open terminal in `fibertech-it-help-centre/frontend`.
2. `npm ci`.
3. Create `.env.local` with `NEXT_PUBLIC_USE_LOCAL_API=true` for local proxy/API setup, or set `NEXT_PUBLIC_API_URL` to the backend URL.
4. `npm run dev`.


## SMTP
Gmail SMTP template uses `smtp.gmail.com:587` with STARTTLS. For Gmail, generate and use an App Password. Do not use your regular account password. Keep `.env` private and do not commit it.


## Role endpoints
- Customer OTP request: `POST /api/auth/request-code`
- Customer OTP verify/token: `POST /api/auth/verify-code`
- Customer own tickets: `GET /api/my-tickets` (Bearer customer token)
- Admin login: `POST /api/admin/login`
- Admin queue: `GET /api/admin/tickets` (Bearer admin token)
- Admin status update: `PATCH /api/help-requests/<numeric-id>` (Bearer admin token)

## Security notes
- Ticket details are not granted by ticket ID alone.
- Ticket reads are scoped to verified email.
- Ticket status edits are role-protected and server-side transitions are retained.
- Process-local rate limiting is suitable only for single-process demo use; production needs a shared rate-limit store such as Redis.
- Runtime verification caveats are documented in the backend `SECURITY_IMPLEMENTATION_NOTES.md`.
