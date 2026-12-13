# Security changes delivered in this working copy

## Access control (RBAC)
- **Customer role**: email verification via 6-digit code; read only tickets associated with the verified email claim through `GET /api/my-tickets`.
- **Admin role**: environment-configured admin credentials; token-protected ticket queue (`GET /api/admin/tickets`) and ticket status edits (`PATCH /api/help-requests/<id>`).
- Existing ticket status-by-ID lookup is now email-authenticated and checks ticket ownership; the customer UI is redirected to the verified email portal.
- Public listing, internal ticket lookup, and ticket modification endpoints are admin-only.

## Vulnerability mitigations
- **IDOR / Read Access**: no public list or internal-ID ticket read. Customers receive an email OTP-authenticated token and queries are scoped by their verified email. Wrong-owner ticket lookup returns the same not-found response.
- **IDOR / Write Access**: status updates require the admin role. Status-transition validation remains in place and is enforced server-side.
- **Flooding**: ticket creation limit 5/hour per IP and per normalized email; OTP requests 5/10-min per IP and 3/10-min per email; admin sign-in attempts 5/10-min per IP; OTP expires in 10 minutes and allows at most 5 attempts.
- The rate-limit implementation is process-local. For production with multiple workers or instances, replace with shared Redis-backed throttling.

## Email verification
- SMTP sender uses Python's `smtplib`, STARTTLS, and environment variables.
- Customer code is stored as an HMAC digest, not plaintext; it is never returned in API responses.
- Setup template is `.env.example`. Use Gmail App Password if Gmail SMTP is selected. Do not place credentials in Git or send them in chat.

## UI
- `/my-tickets`: email code request, code verification, own-ticket view.
- `/admin`: simple sign-in, queue, status control only.
- `/check-ticket` and `/ticket-status`: point to the authenticated customer ticket portal.

## Verification performed
- Python syntax compilation passed for all 30 Python source files.
- ESLint passed on modified/new frontend files.
- Next production build was attempted but could not finish because the environment lacked the platform SWC binary and outbound access to npm registry was unavailable.
- Flask runtime/API tests were not run here because Flask is not installed in the execution environment. Run migration and API smoke tests locally after installing requirements.
