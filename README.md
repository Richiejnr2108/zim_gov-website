# Zim.gov — Expired Passport Renewal Portal (Django)

A modern Django website where Zimbabwean citizens can create an account, apply to renew an
**expired** passport online, pay the fee, and track their application. The design takes cues
from European passport portals (GOV.UK, Ireland's Passport Online): a clear start page,
an eligibility checker, step-by-step forms, an account dashboard, a cookie banner and strong security.

## Features

**Look and feel**
- Zimbabwe flag in the header, footer, sign-in pages and favicon (`static/img/zim-flag.svg`);
  flag-stripe accents throughout
- Sticky navigation with a dropdown menu, an account menu and a mobile hamburger menu
- Home page **carousel**: auto-plays, pauses on hover/focus, has a pause button, supports swipe and arrow keys,
  and respects "reduced motion"
- Light/dark mode, breadcrumbs, an independent-project notice, a rich footer, and 403/404/500 pages

**Content staff can edit in `/admin/` (no code changes)**
- Carousel slides with **uploadable pictures** (built-in illustrations are used until you upload photos)
- News & notices (with optional images), information pages (About, Privacy, Accessibility, Terms) and FAQs

**Authentication** (`accounts` app)
- Sign up with email, name, phone and national ID; sign in by email
- "Keep me signed in": the session ends after 30 minutes of inactivity, or after 14 days if ticked
- Sign-in is blocked for 15 minutes after 5 failed attempts; sign-out only works by POST
- Password reset by email (in development the link prints in the terminal), password change, profile page

**Authorization**
- Each application belongs to the account that submitted it. Other users get a 404, so they
  can't even tell whether an application exists
- Uploaded ID documents are **never public**. They are served only through an access-checked view
- **Passport Officers** role (created automatically): an officer portal at `/officer/` with a queue,
  search, status filters and status updates, plus permission checks on every action
- Audit trail: every status change records who made it and when, and the applicant sees it as a timeline

**Cookies** (EU-style consent)
- Banner with *Accept all* / *Essential only* / *Manage*, and a cookie settings page with toggles
- Optional cookies (e.g. the dark-mode preference) are only set after consent
- Session and CSRF cookies are HttpOnly and SameSite=Lax, and Secure in production

**Payments** (`payments` app), ready for CBZ
- "Pay now" on the dashboard, the success page and the application page. The amount always
  comes from the server-side fee table
- A gateway interface (`payments/gateways/base.py`) with:
  - `mock`: a development simulator covering the full flow (redirect → pay/decline → signed webhook → return page)
  - `cbz`: an adapter skeleton for CBZ Bank (`payments/gateways/cbz.py`)
- Webhooks are verified with HMAC signatures, are idempotent, and fail the payment if the amount doesn't match.
  Payments are read-only in the admin

**Security headers**: a strict Content-Security-Policy (no inline scripts), X-Frame-Options DENY,
nosniff, a referrer policy and a permissions policy. HSTS and the SSL redirect switch on automatically when `DJANGO_DEBUG=0`.

**Chatbot**: the Passport Assistant from before, now with updated payment answers.

## Quick start

```bash
python -m venv venv
# Windows: venv\Scripts\activate    macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate          # creates offices, site content and the Passport Officers role
python manage.py createsuperuser  # admin login (/admin/)
python manage.py runserver
```

Open http://127.0.0.1:8000/, create an account, apply, then click **Pay now** to try the simulator.

**To make someone a passport officer:** in `/admin/` → Users → choose the user → add them to the
**Passport Officers** group. They then see "Officer portal" in their account menu.

Run the tests: `python manage.py test` (53 tests covering auth, authorization, cookies, payments, forms).

## Connecting CBZ (later stage)

1. Get a CBZ merchant account, the merchant/e-commerce integration documentation and sandbox credentials.
2. Fill in the `TODO(CBZ)` sections of `payments/gateways/cbz.py` (endpoint paths, field names,
   signature scheme, status codes). Nothing else in the site needs to change.
3. Set the environment variables:
   ```
   PAYMENT_GATEWAY=cbz
   CBZ_BASE_URL=...  CBZ_MERCHANT_ID=...  CBZ_API_KEY=...  CBZ_WEBHOOK_SECRET=...
   ```
4. Give CBZ the callback URL: `https://<your-domain>/payments/notify/cbz/`

## Project layout

```
zimgov/        settings (security, cookies, payments config) and root URLs
core/          home page, carousel/notices/pages/FAQ models, cookie consent, security headers
accounts/      sign up, sign in (email backend, lockout), profile, password reset, officer role
passports/     applications, protected documents, tracking, officer portal, audit trail
payments/      Payment model, gateway interface, mock simulator, CBZ adapter, webhook
chatbot/       Passport Assistant (knowledge.py holds the fees, which feed the whole site)
templates/     page templates          static/  css, js, flag and slide illustrations
```

## Before deploying

- Set `DJANGO_SECRET_KEY` (long and random), `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`
- Configure SMTP email (`DJANGO_EMAIL_BACKEND` plus Django's `EMAIL_*` settings) for password resets
- Use PostgreSQL and a shared cache (e.g. Redis), so the sign-in lockout works across processes
- Run `python manage.py collectstatic`. Have the web server serve **only** `media/public/`, never the rest of `media/`
- Serve over HTTPS only. Running `python manage.py check --deploy` with production settings should report no issues
- This is a prototype and not an official government service. Real use needs authorisation from the
  Registrar General's office. Fees and processing times are placeholders (`chatbot/knowledge.py`).

## Ideas for next steps

- Email/SMS notifications when the status changes
- Booking calendar for biometrics appointments
- Shona and Ndebele translations (Django i18n is already enabled)
- Two-factor authentication for officer accounts

## Hosting on Render

The repo includes `render.yaml` and `build.sh`, so Render can deploy it as a Blueprint
(**New → Blueprint** → choose this repo). Pushing to `main` redeploys automatically.

- Add `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL` and `DJANGO_SUPERUSER_PASSWORD`
  in the service's Environment tab to create the admin login on the next deploy.
- Demo defaults: payments use the built-in simulator, and password-reset emails are written
  to the Render logs instead of being sent.
- On the free plan, the SQLite database and uploads are wiped on each deploy. Add a Render
  PostgreSQL database and set `DATABASE_URL` to keep data.
