# Zim.gov — Expired Passport Renewal Portal (Django)

A Django website where Zimbabwean citizens can apply to renew an **expired** passport online,
track their application, and get step-by-step help from a built-in chatbot.

## Features

- **Home, Requirements, Apply, Track** pages
- **Online renewal form**: personal details, expired passport details, contact info, service type
  (Ordinary / Express / Emergency), collection office, and uploads (photo, passport scan, ID scan)
- **Validation**: Zimbabwe national ID format, passport number format, phone number format,
  rejects passports that haven't expired yet, 5 MB upload limit, declaration required
- **Reference numbers** like `ZP-2026-K7M2QX`
- **Tracking** by reference + national ID (both needed, so people can't look up others' applications)
- **Staff admin** (`/admin/`): search, filter, change status in bulk, add notes and biometrics
  appointments that the applicant sees on the Track page
- **Passport Assistant chatbot** on every page:
  - Guides users through the renewal steps, documents, fees, processing times, photo rules,
    lost/stolen passports, children's passports, diaspora, offices
  - Quick-reply buttons and links straight to the form
  - Multi-turn **status check** inside the chat (asks for reference, then ID number)
  - Logs questions for staff to review (ID numbers are redacted)

## Quick start

```bash
python -m venv venv
# Windows: venv\Scripts\activate    macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate          # also creates 5 passport offices
python manage.py createsuperuser  # staff login for /admin/
python manage.py runserver
```

Open http://127.0.0.1:8000/ and click **“Need help? Ask our assistant”** at the bottom right.

Run the tests: `python manage.py test`

## Project layout

```
zimgov/            settings and root URLs
passports/         models, forms, views, admin for renewal applications
  migrations/0002_seed_offices.py   default passport offices
chatbot/
  knowledge.py     ALL chatbot answers, fees and processing times (edit here)
  engine.py        intent matching + tracking conversation flow
  views.py         JSON API at /chatbot/api/
templates/         base layout and page templates
static/css, js/    styling and the chat widget script
```

## Editing the chatbot

Open `chatbot/knowledge.py`. Each intent has `keywords`, an `answer` and optional
`quick_replies`. Add a new dict entry to teach it a new topic. The fees and processing
times in `FEES` / `PROCESSING_TIMES` also feed the Requirements page.

**The fees and processing times are placeholders.** Replace them with the current official
figures before real use.

## Host it live on Render (free)

1. Sign in at https://render.com with your GitHub account.
2. Click **New → Blueprint**, pick this repository, and click **Apply**. Render reads `render.yaml`.
3. In the service's **Environment** tab, add `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`
   and `DJANGO_SUPERUSER_PASSWORD` to create your admin login, then click **Manual Deploy**.
4. Your site goes live at `https://zim-gov.onrender.com` (or a similar address Render gives you).

On the free plan, SQLite data and uploaded files are wiped on each redeploy, and the site sleeps
when idle (the first visit takes ~1 minute to wake). For lasting data, add a Render PostgreSQL
database and set `DATABASE_URL`; the settings pick it up automatically.

## Before deploying for real

- Set environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`
- Use PostgreSQL instead of SQLite
- Run `python manage.py collectstatic` and serve `/media/` uploads privately (they contain ID documents)
- Serve over HTTPS only
- This is a prototype and not an official government service; real use needs authorisation from
  the Registrar General's office.

## Ideas for next steps

- Email/SMS notifications when status changes
- Online payment (e.g. Paynow / EcoCash)
- Biometrics appointment booking calendar
- Shona and Ndebele translations (Django i18n is already enabled)
- Swap the rule-based chatbot for an AI model, keeping `knowledge.py` as its source of facts
