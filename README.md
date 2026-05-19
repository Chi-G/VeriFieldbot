# CleanOps WhatsApp Bot

A WhatsApp bot for cleaning agencies in Nigeria. Built for YLCS (Yaz Laundry & Cleaning Services) but works for any cleaning agency operating across multiple sites.

## What it does

- **Staff clock-in/out** via WhatsApp location sharing
- **Job checklists** sent automatically to cleaners per service type
- **Photo submission** for before/after job verification
- **Client satisfaction pings** sent 24 hours after job completion
- **Google Sheets dashboard** — all records written in real time

---

## Project structure

```
cleanops/
├── app.py              # Flask app — webhook entry point
├── scheduler.py        # Satisfaction ping scheduler (run separately)
├── requirements.txt
├── Procfile            # For Railway deployment
├── .env.example        # Copy to .env and fill in
└── bot/
    ├── __init__.py
    ├── whatsapp.py     # Meta Cloud API client
    ├── flows.py        # Conversation logic / state machine
    ├── session.py      # Per-user session state
    ├── sheets.py       # Google Sheets read/write
    └── checklists.py   # Job task definitions
```

---

## Setup guide

### 1. Meta / WhatsApp setup

1. Go to [developers.facebook.com](https://developers.facebook.com) and create an App (type: Business)
2. Add **WhatsApp** as a product
3. Under **API Setup**, note your:
   - **Phone Number ID**
   - **WhatsApp Business Account ID**
4. Generate a **permanent access token** (temporary tokens expire in 24h)
5. Under **Webhooks**, add your public URL: `https://yourapp.railway.app/webhook`
6. Set your Verify Token (must match `VERIFY_TOKEN` in your `.env`)
7. Subscribe to the **messages** webhook field

### 2. Google Sheets setup

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a project → Enable **Google Sheets API** and **Google Drive API**
3. Create a **Service Account** → download the JSON credentials file
4. Save the JSON file as `credentials.json` in the project root
5. Create a Google Sheet with these tabs:
   - **Staff** — columns: `phone | name | role | site | active`
   - **ClockIns** — columns: `timestamp | phone | name | site | lat | lng | address`
   - **Jobs** — columns: `job_id | phone | site | service_type | status | assigned_at | completed_at | client_phone | feedback_sent`
   - **Feedback** — columns: `timestamp | job_id | client_phone | score | comment`
6. Share the Sheet with your service account email (give Editor access)
7. Copy the Sheet ID from the URL into your `.env`

### 3. Environment variables

```bash
cp .env.example .env
# Edit .env with your real values
```

### 4. Run locally (for testing)

```bash
pip install -r requirements.txt

# You need a public URL for Meta webhooks — use ngrok for local testing
ngrok http 5000

# In a separate terminal, start the bot
python app.py

# In another terminal, start the satisfaction scheduler
python scheduler.py
```

Set your ngrok URL as the webhook in Meta dashboard while testing.

### 5. Deploy to Railway

1. Push this project to a GitHub repo
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Add all your environment variables in Railway's Variables tab
4. Upload `credentials.json` as a file (or paste its contents as an env var)
5. Railway will auto-detect the Procfile and deploy

---

## Google Sheet — Staff tab example

| phone        | name          | role       | site              | active |
|--------------|---------------|------------|-------------------|--------|
| 2348012345678| Aminu Hassan  | Cleaner    | Maitama Office    | yes    |
| 2348087654321| Fatima Bello  | Supervisor | Wuse 2 Estate     | yes    |

> Phone numbers must be in international format without the + sign (e.g. `2348012345678`)

## Google Sheet — Jobs tab example

| job_id | phone        | site           | service_type    | status   | assigned_at         | completed_at        | client_phone | feedback_sent |
|--------|--------------|----------------|-----------------|----------|---------------------|---------------------|--------------|---------------|
| J001   | 2348012345678| Maitama Office | deep_clean      | assigned | 2024-01-15 08:00:00 |                     | 2348099999999|               |

Valid `service_type` values: `deep_clean`, `fumigation`, `post_construction`, `carpet_cleaning`, `janitorial`

---

## Staff commands

| Command    | Action                              |
|------------|-------------------------------------|
| `HI`       | Show welcome menu with buttons      |
| `CLOCKIN`  | Start shift — triggers location share|
| `CLOCKOUT` | End shift                           |
| `JOB`      | Get today's job checklist           |
| `DONE`     | Mark job complete                   |
| `HELP`     | Show command list                   |

---

## Adding new service types

Edit `bot/checklists.py` — add a new entry to `CHECKLISTS` and `SERVICE_LABELS`. The bot will automatically send the right checklist when a job of that type is assigned.

---

## Production checklist

- [ ] Use Redis instead of in-memory `_store` in `session.py`
- [ ] Add a real database (PostgreSQL) instead of Google Sheets for speed
- [ ] Set up proper error alerting (e.g. Sentry)
- [ ] Add supervisor notification when a job is marked complete
- [ ] Add a manager WhatsApp number that receives daily summary reports
- [ ] Register your WhatsApp templates with Meta before going live
