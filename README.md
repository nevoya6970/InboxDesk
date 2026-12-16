# InboxDesk

**Help-desk statistics for IT teams whose ticketing system is a shared mailbox.**

Many small IT teams don't run a ticketing tool: people just e-mail `helpdesk@company`. InboxDesk reads
that mailbox (Microsoft 365, read-only) or uploaded `.eml` / `.msg` files, sorts every request into a
category by keywords, works out which technician handled it from their replies, and shows monthly
statistics: how many requests, what about, from whom, and who solved them.

![CI](../../actions/workflows/ci.yml/badge.svg)

## Features

- **Mailbox sync** through Microsoft Graph (app-only, `Mail.Read`), polled every few minutes or on demand.
  Nothing in the mailbox is changed: no mails are marked as read, moved or deleted.
- **Automatic categories** by keyword (diacritics and case are ignored; the first matching category wins).
  Categories and keywords are edited in the UI; anything unmatched can be set by hand.
- **Assignee tracking**: a reply from someone listed in `IT_STAFF` (inbox or Sent Items, matched by
  conversation) marks the request as handled by that person.
- **Dashboard**: totals, top 10 requesters, requests per category and per technician, filtered by month.
- **Reports table** with inline re-categorisation and assignee editing (admin only).
- **PDF export** of the monthly report (`GET /api/export/pdf`).
- **Two roles**: `admin` (edit, configure, sync) and `tehnician` (read-only).
- **Docker Compose** deployment, SQLite storage.

The UI is in Romanian.

## Architecture

```
┌──────────────────┐      ┌──────────────────────┐      ┌──────────┐
│  Next.js UI      │ ───▶ │  FastAPI backend     │ ───▶ │  SQLite  │
│  (port 3002)     │      │  (port 8000)         │      └──────────┘
└──────────────────┘      └──────────────────────┘
                              ▲               ▲
              Microsoft Graph │               │ .eml / .msg upload
              (help-desk mailbox, read-only)  │
```

## Quick start (Docker)

```bash
cp .env.example .env
# edit .env: at least AUTH_SECRET, ADMIN_PASSWORD, TECH_PASSWORD
docker compose up -d --build
```

Open `http://localhost:3002` and log in with the accounts from `.env`.
The browser calls the backend on port 8000 of the same host, so that port must be reachable too.

To connect the mailbox, follow [docs/MAILBOX_SETUP.md](docs/MAILBOX_SETUP.md).
Without it the app still works with uploaded files.

## Local development

Backend (Python 3.12):

```bash
cd backend
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
export ADMIN_PASSWORD=dev TECH_PASSWORD=dev
uvicorn app.main:app --reload --port 8000
```

The database is created in `backend/data/inboxdesk.db` on first start, with default categories.
Companies and locations (optional, matched by their codes in the mail) are added through the API.

Frontend (Node 20):

```bash
cd frontend
npm ci
BACKEND_URL=http://localhost:8000 npm run dev
```

The UI runs on `http://localhost:3002`.

## Configuration

All settings come from environment variables (`.env` when using Docker Compose). See
[.env.example](.env.example) for the full list with comments.

| Variable | Purpose |
|---|---|
| `AUTH_SECRET` | Signs session tokens. If empty, a random one is used and sessions end on restart. |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Admin account. No password = account disabled. |
| `TECH_USERNAME` / `TECH_PASSWORD` | Read-only technician account. |
| `AUTH_TOKEN_DAYS` | Session length in days (default 30). |
| `IT_STAFF` | `email:Name;email:Name`. Replies from these people set the assignee. |
| `IGNORED_SENDERS` | Comma-separated senders that are never counted (postmaster, report robots). |
| `CORS_ORIGINS` | Origins allowed to call the API from a browser (default `*`). |
| `MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET` or `MS_KEY_PATH` + `MS_CERT_PATH` | Microsoft Graph app registration. |
| `MAILBOX_USER`, `MAILBOX_FOLDER` | Mailbox and folder to read. |
| `MAIL_POLL_MINUTES` | Poll interval; `0` = only on demand. |
| `MAIL_INITIAL_DAYS` | How far back the first sync reads. |
| `DATABASE_URL` | SQLAlchemy URL; defaults to `backend/data/inboxdesk.db`. |

## Tests

```bash
cd backend && pytest -q
cd frontend && npx tsc --noEmit && npm run build
```

GitHub Actions runs both, plus a Docker build, on every push and pull request.

## API

All endpoints except `POST /api/auth/login` need `Authorization: Bearer <token>`.
Endpoints marked *admin* also need the admin role.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login` | Log in, returns a token |
| GET | `/api/auth/me` | Current user |
| GET | `/api/months` | Months that have data |
| GET | `/api/last-run` | Last import batch |
| GET | `/api/dashboard/sumar?month=` | Summary (KPIs, top users, by category, by assignee) |
| GET | `/api/dashboard/reports?month=` | List of imported requests |
| PUT | `/api/emails/{id}/category` | Set category (*admin*) |
| PUT | `/api/emails/{id}/assignee` | Set assignee (*admin*) |
| POST | `/api/emails/reclassify` | Re-run keywords on uncategorised mail (*admin*) |
| DELETE | `/api/emails` | Delete all imported mail and reset the mailbox cursor (*admin*) |
| POST | `/api/upload` | Upload `.eml` / `.msg` files (*admin*) |
| GET | `/api/export/pdf?month=` | PDF report |
| GET | `/api/mail/status` | Mailbox sync status |
| POST | `/api/mail/sync` | Sync now (*admin*) |
| GET/POST/PUT/DELETE | `/api/config/categories`, `/companies`, `/locations` | Configuration (writes: *admin*) |

Interactive docs: `http://localhost:8000/docs`.

## Project structure

```
backend/
  app/
    main.py            FastAPI app, startup, mailbox poller
    auth.py            Accounts and signed session tokens
    config.py          Organisation settings from the environment
    models.py          SQLAlchemy models
    routers/           auth, dashboard, config, upload, export, mail
    services/
      email_parser.py  .eml/.msg parsing, keyword classification
      ingest.py        Store one e-mail (dedupe, classify)
      mail_sync.py     Microsoft Graph sync (inbox + sent items)
      aggregator.py    Dashboard statistics
      pdf_export.py    PDF report
  seed.py              Default companies, locations, categories
  tests/
frontend/
  src/app/             Next.js App Router page
  src/components/      UI components
  src/lib/             API client and types
docs/MAILBOX_SETUP.md  Microsoft 365 app registration
```

## Security notes

- Never commit `.env` or the `certs/` folder; both are in `.gitignore`.
- Prefer certificate authentication over a client secret for Microsoft Graph, and restrict the
  app to the help-desk mailbox with an Application Access Policy (see the mailbox guide).
- The app is meant for an internal network. If you expose it, put it behind HTTPS.

## License

[MIT](LICENSE)
