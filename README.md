# SmartDesk – Customer Support Ticket Prioritization System

[![CI](https://github.com/Karanreddy033/smartdesk/actions/workflows/ci.yml/badge.svg)](https://github.com/Karanreddy033/smartdesk/actions/workflows/ci.yml)

SmartDesk is a full-stack customer support ticket prioritization system that processes CSV uploads,
validates ticket records, automatically assigns support priorities, and provides an interactive dashboard
with workload analytics and import history.

**[Open the live demo](https://smartdesk-dthk.onrender.com)** ·
[API documentation](https://smartdesk-api-dthk.onrender.com/docs)

The demo runs on free hosting that sleeps when idle, so the first visit can take about a minute. Please use
made-up ticket data only.

![SmartDesk dashboard with summary cards, prioritized tickets and priority distribution](docs/screenshots/dashboard.jpg)

**Contents**

- [Objectives](#objectives) · [Features](#features) · [Technology stack](#technology-stack) · [Screenshots](#screenshots)
- [Installation and local development](#installation-and-local-development) · [Running the tests](#running-the-tests)
- [Ticket prioritization algorithm](#ticket-prioritization-algorithm) · [CSV input format](#csv-input-format) · [Validation and error handling](#validation-and-error-handling)
- [Architecture](#architecture) · [Database design](#database-design) · [API endpoints](#api-endpoints)
- [Environment variables](#environment-variables) · [Transfer SQLite history](#copying-an-existing-sqlite-history-to-postgresql) · [Live checks](#test-the-live-site)
- [Deploying SmartDesk to GitHub and Render](#deploying-smartdesk-to-github-and-render) · [Deployment checklist](#deployment-checklist)
- [Security](#security) · [Known limitations](#known-limitations)

## Objectives

Support teams receive more requests than they can answer at once. SmartDesk helps them to:

- see immediately which open tickets need attention first, using rules that anyone can read and check;
- understand the current workload from a few reliable totals;
- trust the result, because every record that was left out is listed with the reason.

## Features

- **CSV import** by file picker or drag and drop, with a downloadable sample file.
- **Automatic prioritization** of Open tickets, longest-pending first within each priority.
- **Dashboard** with six summary cards, a priority distribution chart and a paginated ticket table
  with Ticket ID search and priority filters.
- **Validation report** giving the row number, Ticket ID and reason for every rejected row. One bad row
  never blocks the valid ones.
- **Import history** from which any earlier result can be reopened.
- **CSV export** of the prioritized list.
- **Responsive and accessible:** works on phones, supports the keyboard, and shows priorities by icon and
  text as well as color.
- **Continuous deployment:** a push to `main` is tested by GitHub Actions, then deployed by Render.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, Lucide React |
| Backend | Python, FastAPI, SQLAlchemy 2, Pydantic, Python's `csv` module |
| Database | PostgreSQL in production, SQLite for local development; Alembic migrations |
| Tests | Pytest; Vitest with React Testing Library |
| Hosting | GitHub, GitHub Actions, Render |

Three small backend packages support these: `psycopg`, the PostgreSQL driver; `python-multipart`, which
FastAPI needs to receive files; and `pydantic-settings`, which reads environment variables.

## Screenshots

| Validation report | On a phone |
|---|---|
| ![Validation report listing eight rejected rows and the reason for each](docs/screenshots/validation-report.jpg) | <img src="docs/screenshots/mobile.jpg" alt="SmartDesk on a phone" width="260"> |

## Installation and local development

You need **Python 3.12 or newer** and **Node.js 22.12 or newer**.

> **Windows:** keep the project in a short path such as `C:\projects\smartdesk`. Some installed packages
> contain native libraries that Windows cannot load from paths longer than 260 characters. The error
> reads "The filename or extension is too long".

### 1. Start the backend

Windows (PowerShell):

```powershell
git clone https://github.com/Karanreddy033/smartdesk.git
cd smartdesk\backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

macOS or Linux:

```bash
git clone https://github.com/Karanreddy033/smartdesk.git
cd smartdesk/backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app --reload
```

The API runs at http://127.0.0.1:8000, with interactive documentation at http://127.0.0.1:8000/docs.
On first start, a SQLite database is created at `backend/data/smartdesk.db`. No database server and no
configuration are needed. Pending migrations are applied at every local start, and existing imports are kept.

`requirements-dev.txt` includes the test tools. To only run the API, install `requirements.txt` instead.

### 2. Start the frontend

Open a second terminal in the `smartdesk` folder:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173.

### 3. Try it

1. Select **Download sample CSV**, then upload that file. The result should match the
   [example below](#example).
2. Upload `sample_data/tickets_with_errors.csv` to see the validation report. It has one row for each
   kind of problem.
3. Select **View results** in the import history to return to the first file.

### Changing the database schema

Edit the models in `backend/app/models`, then create a migration from `backend/`:

```powershell
.venv\Scripts\python -m alembic revision --autogenerate --rev-id 0002 -m "describe the change"
```

Review the generated file in `backend/migrations/versions` before committing it. It is applied at the next
local start, and by Render at the next deployment. A test fails if the models and migrations disagree.

### Using PostgreSQL locally

Set `DATABASE_URL` in `backend/.env` to the target PostgreSQL URL. Both `postgres://` and
`postgresql://` select psycopg. The default SQLite file stays in place when you change the URL.
Alembic manages tables. Changing an address alone does not transfer existing rows.

For the PostgreSQL test suite use `TEST_DATABASE_URL` pointing to a separate database ending
in `_test`. Its role needs permission to create schemas. Each test creates a unique schema and
removes only that schema at teardown. Keep production credentials out of test environments.

### Copying an existing SQLite history to PostgreSQL

This is optional. Skip it for an empty local installation. Only transfer fictional data into
the shared demo. Keep the original local file and a verified backup of the destination.

1. Stop local writers. With Python 3.12+ and the backend environment activated, run the commands
   below from `backend/`. The first command makes a consistent snapshot of the default local
   database in a new directory. If you used a different SQLite path, adapt the source first.
2. Set `DATABASE_URL` privately for the PostgreSQL destination. Confirm the database and access
   before continuing. See [connection and backup precautions](#protecting-history-on-the-free-plan)
   for Render. The web service itself always uses the internal connection.
3. Run the preview. Check the count and only then run the command with `--apply`.

```bash
python -c "import sqlite3, pathlib; p=pathlib.Path('data/smartdesk.db').resolve(strict=True); d=pathlib.Path('data/transfer'); d.mkdir(); sqlite3.connect(p.as_uri()+'?mode=ro',uri=True).backup(sqlite3.connect(d/'snapshot.db'))"
python -m alembic upgrade head
python -m alembic current
python -m app.transfer_history data/transfer/snapshot.db
# Only after reviewing the preview
python -m app.transfer_history data/transfer/snapshot.db --apply
python -m app.transfer_history data/transfer/snapshot.db
```

The final preview should report zero pending imports. Reopen earlier results and compare totals,
priorities and validation reports. Each copied import receives a new destination ID. The tool
preserves timestamps, filenames, totals, open and closed tickets and rejection details. It opens
the source read-only, verifies copied rows and commits the batch in one transaction. An exact match
on filename, timestamp and contents is skipped. A conflict rolls back the batch. Stop and check
both copies if a conflict occurs. Keep snapshots outside version control.

## Running the tests

Backend, from `backend/`:

```powershell
.venv\Scripts\python -m pytest
```

On macOS or Linux, use `.venv/bin/python -m pytest`.

Frontend, from `frontend/`:

```bash
npm test
npm run typecheck
npm run build
```

| Test file | What it covers |
|---|---|
| `backend/tests/test_prioritization.py` | Priority rules, their exact boundaries, sorting and tie-breaks |
| `backend/tests/test_csv_processing.py` | Headers, encodings, every validation rule, duplicates, filenames |
| `backend/tests/test_api.py` | All endpoints against a temporary database, including the sample dataset |
| `backend/tests/test_middleware.py` | The request size limit |
| `backend/tests/test_config.py` | Environment variables, and refusing unsafe production settings |
| `backend/tests/test_transfer_history.py` | Read-only SQLite transfer, retry, rollback and restart |
| `backend/tests/test_migrations.py` | Migrations match the models, can be reversed, and keep existing records |
| `frontend/src/**/*.test.ts(x)` | API client, filters, pagination, reports, and the full upload, history and export flows |

GitHub Actions runs all of this on every push to `main` and every pull request, with the backend tests on
both SQLite and PostgreSQL. See `.github/workflows/ci.yml`.

### Test the live site

With Chrome installed, run the following from `frontend/` in PowerShell. Use your assigned
origins for a fork. The default check is read-only. The second command **adds two permanent
fictional imports** and also verifies their results, search, filtering, export and history.

```powershell
$env:SMARTDESK_SITE_URL = "https://smartdesk-dthk.onrender.com"
$env:VITE_API_BASE_URL = "https://smartdesk-api-dthk.onrender.com"
npm run test:live
npm run test:live -- --upload-samples
Remove-Item Env:SMARTDESK_SITE_URL, Env:VITE_API_BASE_URL
```

For Edge set `BROWSER_CHANNEL=msedge`. This uses a separate headless browser session.
CI runs isolated tests and never posts to the demo.

## Ticket prioritization algorithm

Only Open tickets receive a priority. The first rule that matches applies:

| Priority | Rule |
|---|---|
| **High** | Severity is High, **or** pending hours ≥ 48 |
| **Medium** | Pending hours ≥ 24 |
| **Low** | Everything else |

Closed tickets count toward the totals, but have no priority and never appear in the ticket list.

The list is sorted by priority (High, Medium, Low), then by pending hours with the longest first, then by
Ticket ID. The Ticket ID order is alphabetical and ignores case, so `T10` comes before `T2`.

All of these rules live in one place: `backend/app/services/prioritization.py`.

## CSV input format

| Column | Accepted values |
|---|---|
| Ticket ID | Any text up to 200 characters, unique within the file |
| Severity | `Low`, `Medium` or `High` |
| Pending hours | A number of zero or more; decimals are allowed |
| Status | `Open` or `Closed` |

Columns can be in any order. Values must be separated by commas, and a value that contains a comma must be
in double quotation marks. Files must be UTF-8 (with or without a byte order mark) and at most 5 MB
(1 MB on the hosted demo).

### Example

Input (`sample_data/sample_tickets.csv`):

```csv
Ticket ID,Severity,Pending hours,Status
T001,Low,5,Open
T002,High,2,Open
T003,Medium,30,Open
T004,Low,52,Open
T005,High,10,Closed
T006,Medium,12,Open
```

Output: 6 valid tickets, 5 Open, 1 Closed, 2 High, 1 Medium, 2 Low, 0 rejected rows.

| Ticket ID | Severity | Pending Hours | Status | Priority |
|---|---|---:|---|---|
| T004 | Low | 52 | Open | High |
| T002 | High | 2 | Open | High |
| T003 | Medium | 30 | Open | Medium |
| T006 | Medium | 12 | Open | Low |
| T001 | Low | 5 | Open | Low |

T005 is missing from the table because it is Closed.

## Validation and error handling

### Problems with the whole file

The upload is refused, nothing is saved, and the message says what to fix.

| Problem | Status | Error code |
|---|---:|---|
| Empty file, or a header with no ticket rows | 400 | `empty_file` |
| Broken quotation marks, binary data, or text that is not UTF-8 | 400 | `invalid_csv` |
| Larger than the upload limit | 413 | `file_too_large` |
| Name does not end in `.csv` | 415 | `unsupported_file_type` |
| Required columns missing | 422 | `missing_columns` |
| A required column appears more than once | 422 | `duplicate_columns` |

### Problems with a single row

The row is rejected and listed in the validation report, and the valid rows are imported. A row is rejected
when:

- Ticket ID, Severity, Pending hours or Status is missing.
- Ticket ID is longer than 200 characters. PostgreSQL cannot index very long values.
- Severity or Status is not one of the accepted values.
- Pending hours is not a number, is negative, or is not finite (`NaN`, `Infinity`).
- Its Ticket ID was already accepted from an earlier row.
- It has more values than the header has columns.

### Decisions where the requirements left room

- **Several problems in one row** are reported together, so a row can be fixed in one pass. It still counts
  as one rejected row.
- **Severity and Status ignore case** and surrounding spaces. `high` is accepted and stored as `High`.
- **Duplicates** are compared after trimming and without regard to case. The first *valid* occurrence is
  kept. A rejected row does not reserve its ID, so a later valid row with that ID is accepted. A repeated ID
  in a row that is invalid anyway is reported for its own problem.
- **Separate uploads are independent.** The same ID can appear in different imports.
- **Row numbers** count the header as row 1 and include blank rows, so they match a spreadsheet.
- **Rows with extra values** are rejected because an unquoted comma has probably shifted the data into the
  wrong columns. Extra *empty* values, which spreadsheets often add, are ignored.
- **Number formats** such as `1,000` and `1_000` are rejected rather than guessed at.
- **Files in which every row is invalid** are still saved, so the validation report can be reopened.
- **Broken quotation marks reject the whole file**, because a missing closing quote makes it impossible to
  tell where the following rows begin.

## Architecture

```
                    GitHub (main) ──► GitHub Actions ──► deploys only if every check passes
                                                              │
                        ┌─────────────────────────────────────┴──────┐
                        ▼                                            ▼
Browser ──► React dashboard  ───── HTTPS, /api ─────►  FastAPI backend ──► PostgreSQL
            Render Static Site                         Render Web Service    Render PostgreSQL
```

During local development, Vite serves the dashboard and forwards `/api` to the backend, which uses SQLite.

Inside the backend:

```
api routes ──► import_service ──► csv_processing     parse and validate
                              ├─► prioritization     rules and sorting
                              └─► import_repository  SQLAlchemy ──► SQLite or PostgreSQL
```

```
smartdesk/
├── .github/workflows/ci.yml      Tests and builds on every push and pull request
├── render.yaml                   Render Blueprint: frontend, backend and database
├── backend/
│   ├── app/
│   │   ├── main.py               Application factory
│   │   ├── transfer_history.py   Optional SQLite history transfer
│   │   ├── database.py           Engine, sessions, schema upgrades
│   │   ├── api/                  Routes: HTTP in, HTTP out, no business rules
│   │   ├── core/                 Settings, error responses, request size limit
│   │   ├── models/               SQLAlchemy tables and enums
│   │   ├── schemas/              Pydantic response bodies
│   │   └── services/
│   │       ├── prioritization.py     The priority rules and sort order
│   │       ├── csv_processing.py     Parsing and validation
│   │       ├── import_service.py     The import workflow
│   │       ├── import_repository.py  Every database query
│   │       └── export.py             CSV export
│   ├── migrations/               Alembic migrations
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/           Dashboard sections and shared UI
│       ├── hooks/                Imports, filters, pagination, notifications
│       ├── pages/                The dashboard page
│       ├── services/             API client, file checks and downloads
│       ├── types/                API response types
│       └── utils/                Number and date formatting
├── sample_data/                  The sample file and a file with errors
└── docs/screenshots/
```

Main technical decisions:

- **The business rules are pure functions.** They need no database or web server, so they are easy to read
  and to test.
- **Priorities are calculated only on the backend.** The frontend shows the order it receives and never
  repeats the rules, so the two cannot disagree.
- **An import is saved in one transaction.** If anything fails, nothing is stored.
- **Bulk inserts and column queries** keep large files workable. In local testing, a 4.5 MB file with 190,000
  rows took about 6 seconds to import with SQLite and 10 with PostgreSQL.
- **All errors share one JSON shape**, so the frontend handles them in one place.
- **One set of models serves both databases.** They use only portable column types and constraints, and the
  test suite runs on SQLite and PostgreSQL.
- **The API address is a build setting.** `VITE_API_BASE_URL` is read in one file, `services/apiClient.ts`. It
  is empty during development, when Vite forwards `/api` to the backend.
- **Unsafe production settings stop the server at startup**, for example a SQLite database or a CORS wildcard.

## Database design

```
imports 1 ──── * tickets
        1 ──── * validation_errors
```

**imports** – one row per uploaded file

| Column | Notes |
|---|---|
| `id` | Primary key |
| `filename` | Original name, without any path |
| `imported_at` | UTC, indexed |
| `total_valid_tickets`, `open_tickets`, `closed_tickets` | Totals |
| `high_priority_tickets`, `medium_priority_tickets`, `low_priority_tickets` | Open tickets only |
| `rejected_rows` | |

**tickets** – one row per valid ticket

| Column | Notes |
|---|---|
| `id` | Primary key |
| `import_id` | Foreign key to `imports`, deleted with the import |
| `ticket_id` | Unique within an import |
| `severity`, `status` | Limited to the accepted values |
| `pending_hours` | Zero or more |
| `priority` | Empty for Closed tickets, and only for them |
| `row_number` | Row in the original file |

**validation_errors** – one row per rejected CSV row

| Column | Notes |
|---|---|
| `id` | Primary key |
| `import_id` | Foreign key to `imports`, indexed, deleted with the import |
| `row_number` | Row in the original file |
| `ticket_id` | Empty when the row had none |
| `message` | Every reason for the rejection |

CHECK and UNIQUE constraints enforce these notes in the database as well as in the code. An index on
(`import_id`, `status`) supports loading an import's Open tickets. The uploaded file itself is not stored.
Alembic creates and changes the tables, in `backend/migrations`.

## API endpoints

Interactive documentation is available at http://127.0.0.1:8000/docs while the backend is running.

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/imports` | Import a CSV sent as the multipart form field `file` | 201 |
| `GET /api/imports` | List all imports with their totals, newest first | 200 |
| `GET /api/imports/{import_id}` | Get the complete result of one import | 200 |
| `GET /api/imports/{import_id}/export` | Download the prioritized Open tickets as CSV | 200 |
| `GET /api/health` | Check that the API and its database are working | 200, or 503 if the database cannot be reached |

Example, run from the `smartdesk` folder (in Windows PowerShell, type `curl.exe` instead of `curl`):

```bash
curl -F "file=@sample_data/sample_tickets.csv" http://127.0.0.1:8000/api/imports
```

Response, shortened to one ticket:

```json
{
  "import_id": 1,
  "filename": "sample_tickets.csv",
  "imported_at": "2026-01-15T09:30:00Z",
  "summary": {
    "total_valid_tickets": 6,
    "open_tickets": 5,
    "closed_tickets": 1,
    "high_priority_tickets": 2,
    "medium_priority_tickets": 1,
    "low_priority_tickets": 2,
    "rejected_rows": 0
  },
  "tickets": [
    {
      "ticket_id": "T004",
      "severity": "Low",
      "pending_hours": 52.0,
      "status": "Open",
      "priority": "High",
      "row_number": 5
    }
  ],
  "validation_errors": []
}
```

Items in `validation_errors` look like this:

```json
{ "row_number": 7, "ticket_id": "A104", "message": "Pending hours cannot be negative (-3)." }
```

Every error has this shape. `details` is present only when there is more to say:

```json
{
  "error": {
    "code": "missing_columns",
    "message": "Missing required column: Severity. The first row must contain Ticket ID, Severity, Pending hours, Status.",
    "details": { "missing_columns": ["Severity"] }
  }
}
```

Besides the file errors listed above, the API returns 404 `import_not_found`, 422 `invalid_request` and
500 `internal_error`.

## Environment variables

| Backend | Local default | Production value | Purpose |
|---|---|---|---|
| `DATABASE_URL` | `sqlite:///./data/smartdesk.db` | From Render PostgreSQL | Database address, including its password |
| `APP_ENV` | `development` | `production` | Production refuses SQLite and origins that are not `https://` |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | The frontend's address | Websites that may call the API, separated by commas |
| `MAX_UPLOAD_SIZE_MB` | `5` | `1` | Upload limit enforced by the backend |
| `LOG_LEVEL` | `INFO` | `INFO` | Log detail |
| `PYTHON_VERSION` | not used | `3.14.10` | Python version installed by Render |

| Frontend | Local default | Production value | Purpose |
|---|---|---|---|
| `VITE_API_BASE_URL` | empty | The backend's address | Where the page sends API requests |
| `VITE_MAX_UPLOAD_SIZE_MB` | `5` | `1` | Limit checked in the browser; keep it equal to the backend's |
| `VITE_API_PROXY_TARGET` | `http://127.0.0.1:8000` | not used | Where the local Vite server forwards `/api` |
| `NODE_VERSION`, `SKIP_INSTALL_DEPS` | not used | `26.15.1`, `true` | Render build settings |

**Locally**, every variable is optional. To change one, copy `.env.example` to `.env` in `backend/` or
`frontend/`, edit it, and restart that server. Git ignores `.env` files.

**In production**, [render.yaml](render.yaml) sets the deployment variables. Render fills in the database address and both public
addresses itself, so nothing secret is stored in the repository. `VITE_` variables become part of the public
JavaScript and must never hold a secret.

## Deploying SmartDesk to GitHub and Render

The [existing repository](https://github.com/Karanreddy033/smartdesk) is connected to Render.
For normal updates, use the existing services. **Do not create a second Blueprint or replace
the database.** The steps for a fresh deployment are included for forks and new workspaces.

### Updating the existing deployment

From the repository root, start with a clean working tree. Pull before editing.

```bash
git switch main
git pull --ff-only origin main
# Make changes and run the tests, then stage only the intended files.
git add -p
# Stage any new source files explicitly with git add <path>.
git diff --cached --check
git diff --cached --stat
git commit -m "Describe the change"
git push origin main
```

Check the commit on [GitHub Actions](https://github.com/Karanreddy033/smartdesk/actions/workflows/ci.yml).
A failing job shows the failed step and its logs. Fix it and push again. Once CI passes, compare the
commit with **Deploys** on each affected Render service.

### 1. Publish a new copy to GitHub

1. Sign into GitHub and [create an empty repository](https://github.com/new) named `smartdesk`.
   Leave README, license and gitignore unchecked. Skip this step for the existing repository.
2. From an extracted source folder without a Git history, replace `YOUR_ACCOUNT` below with the owner.
   Check the staged files before committing. Exclude credentials, databases, backups and build output.

   ```bash
   git init -b main
   git add .
   git status --short
   git diff --cached --stat
   git commit -m "Add SmartDesk"
   git remote add origin https://github.com/YOUR_ACCOUNT/smartdesk.git
   git push -u origin main
   ```

3. In GitHub, verify that `main` is the default branch. Check for the root `render.yaml`,
   `.github/workflows/ci.yml`, `backend/migrations`, both source folders, the lockfile and `sample_data`.
   Wait for both jobs to pass under **Actions** before the first deployment.

### 2. Connect Render and create the Blueprint

1. In the [Render Dashboard](https://dashboard.render.com), choose **New → Blueprint**.
   Connect GitHub and authorize access to this repository. Choose it through the GitHub integration
   so Render can see CI results.
2. Name the Blueprint, choose branch `main` and the root `render.yaml`. Review each proposed resource.
   Render can append a suffix to service names. The static site uses the global CDN.
3. Verify these settings before selecting **Deploy Blueprint**. If the free database is unavailable,
   stop and review the workspace. Do not remove an existing database or accept a paid plan by default.

| Resource | Location and runtime | Build or configuration | Start or output |
|---|---|---|---|
| `smartdesk-db` | Singapore, PostgreSQL 18, Free | Private network, database `smartdesk` | Managed by Render |
| `smartdesk-api` | Singapore, Python, Free, root `backend` | `pip install -r requirements.txt` | `alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| `smartdesk` | Static site, root `frontend` | `npm ci && npm run build` | `dist`, rewrite `/*` to `/index.html` |

### 3. Check deployment order and environment variables

1. Wait for PostgreSQL to become available. The backend receives `DATABASE_URL` from
   `fromDatabase.property: connectionString` over Render's internal network. Leave it out of
   GitHub and the frontend. The Blueprint supplies `APP_ENV=production` and `PYTHON_VERSION`.
2. The API runs Alembic before Uvicorn. A migration failure stops startup. The health path
   `/api/health` verifies access to all three tables. If the site has no address yet, the API starts
   with an empty CORS list and grants no cross-origin access.
3. The static site needs the API's public HTTPS origin **at build time**. Each service's
   `fromService` reference reads the other service's `RENDER_EXTERNAL_URL`. Once both addresses
   exist, inspect **Environment** on each service. Use the exact assigned values, including suffixes.

| Service | Variable | Value for the current demo |
|---|---|---|
| Static site | `VITE_API_BASE_URL` | `https://smartdesk-api-dthk.onrender.com` |
| Web service | `CORS_ORIGINS` | `https://smartdesk-dthk.onrender.com` |

4. If an address was absent on first creation, sync the Blueprint again after Render assigns both
   URLs. Rebuild the static site after any API URL change. Redeploy the API after an origin change.
   For a custom domain, change the relevant `fromService` entry to a literal public HTTPS origin
   in the Blueprint and review the sync. Omit trailing slashes, paths, `/api` and wildcards.
5. Open the public URL at the top of the static site's page. Visit the API's
   [health endpoint](https://smartdesk-api-dthk.onrender.com/api/health) or the corresponding URL
   on your own deployment. Expect HTTP 200, `status: ok` and `database: ok`. Check the API
   service's **Logs** for startup errors and its **Deploys** page for build logs.

### Continuous deployment and rollback

Both services use `autoDeployTrigger: checksPass` on `main`. Under **Settings → Auto-Deploy**,
confirm **After CI Checks Pass**. GitHub Actions runs on pushes to `main` and pull requests.
A push that changes a service's source triggers that service after the checks pass. The frontend
also watches the downloadable sample CSV. Documentation-only changes can skip deployment.

- **Manual deployment** — After verifying CI for the intended commit, choose **Deploys → Manual Deploy
  → Deploy latest commit** on the service. Review environment settings and the build log.
- **Rollback** — From **Deploys**, select **Rollback** beside a known good deploy and confirm.
  Verify health, history and export. A dashboard rollback disables automatic deployment for that
  service. Fix or revert the bad commit in Git and re-enable **After CI Checks Pass** when ready.
- **Database compatibility** — Rolling back the application does not revert migrations or restore
  records. Back up before schema changes. Add compatible fields first and postpone removals until
  older releases no longer depend on them. Never run `alembic downgrade base` on a populated database.

See Render's [Blueprint specification](https://render.com/docs/blueprint-spec),
[deployment controls](https://render.com/docs/deploys) and [rollback guide](https://render.com/docs/rollbacks).

### Protecting history on the free plan

**Free PostgreSQL expires 30 days after creation.** Data becomes inaccessible at expiry. Render
deletes the database after a further 14 days unless upgraded. Free databases have no managed backups.
Check the actual expiration date on the database page and arrange a verified backup **before** expiry.
An application deploy does not reset that clock. No automatic paid upgrade is configured.
See [Render's free plan limits](https://render.com/docs/free) and
[backup instructions](https://render.com/docs/postgresql-backups).

The dashboard CSV contains only prioritized open tickets. For a full backup, use PostgreSQL 18
client tools against a trusted connection. Use a protected password file or secret manager to
supply libpq settings. Keep dumps outside the repository and protect them like the database.

```bash
pg_dump --format=custom --no-owner --no-acl --file=smartdesk.dump
pg_restore --list smartdesk.dump
# Use a separate, newly created empty verification database.
pg_restore --exit-on-error --no-owner --no-acl --dbname=smartdesk_restore_test smartdesk.dump
```

Confirm the selected host and database before each operation. Check all three row counts and reopen
a known import on the restored copy. The Blueprint disables external database access. If an operator
needs to connect from a workstation, temporarily allow only its public IP as a single-host CIDR in
the database's **Networking** settings, use the external hostname with TLS, and restore the empty
allow list immediately afterward. Never open access to all IPs. See [Render connection settings](https://render.com/docs/postgresql-creating-connecting).

### Deployment checklist

- [ ] Review staged files and run both test suites, type checking and a production build.
- [ ] Check that GitHub Actions succeeded for the intended commit and each changed service deployed it.
- [ ] Confirm the database is PostgreSQL, migrations reached head, health returns 200 and CORS matches only the intended frontend.
- [ ] Check HTTPS, static assets, the public demo notice and the absence of localhost or broken API URLs.
- [ ] Download and upload `sample_tickets.csv`. Expect 6 valid, 5 open, 1 closed, 2 High, 1 Medium and 2 Low.
- [ ] Search for T002, filter High, clear filters and export the five open tickets in the documented order.
- [ ] Upload `tickets_with_errors.csv`. Confirm 8 rejected rows and reopen the earlier result.
- [ ] Reload both the root and `/dashboard`. Check the history again after a backend restart or deploy.
- [ ] Record the database expiration date and test a backup before it expires.

### Troubleshooting

| Symptom | Likely cause |
|---|---|
| The first visit takes about a minute | The free backend sleeps after 15 minutes without visitors |
| "SmartDesk cannot reach its server" that does not go away | The backend failed to start (see its logs), or `CORS_ORIGINS` is not the website's exact address |
| The frontend build stops at `Set VITE_API_BASE_URL` | The variable is missing on the `smartdesk` service |
| The backend stops at `needs a PostgreSQL DATABASE_URL` | `DATABASE_URL` is missing on `smartdesk-api` |
| A push is not deployed | A GitHub check failed, or automatic deployment is off after a rollback |

## Security

- The backend validates every upload by its content. The filename only decides whether the `.csv` ending is
  present, and the browser's MIME type is ignored.
- Oversized requests are stopped while they are being received, not after they have been stored in memory.
- Uploads are processed in memory and never written to disk. Filenames are stripped of any path and are only
  displayed.
- All queries go through SQLAlchemy with bound parameters.
- Error responses never contain stack traces, SQL or file paths. Those go to the server log.
- In production, browsers can read cross-origin responses only from the configured website. CORS does
  not authenticate callers or stop direct API clients. The public endpoints use HTTPS, and the database
  accepts connections only from Render's private network by default.
- Passwords are never in the repository or in error messages. Render supplies the database address.
- Dependency versions are pinned in `requirements.txt` and `package-lock.json`.
- Exported Ticket IDs that start with `=`, `+`, `-` or `@` get a leading apostrophe, so that a spreadsheet
  does not run them as formulas.

## Known limitations

- **There is no authentication, so this is not a secure multi-user system.** On the public demo, every visitor
  sees the same history and can add to it. Upload made-up data only, never real customer information.
- **Free hosting has limits.** The database expires after 30 days and holds 1 GB without managed backups. The backend sleeps after 15 minutes without visitors and then takes about a minute to wake up.
- **The hosted demo accepts files up to 1 MB**, about 40,000 tickets. Its server has 512 MB of memory, and a
  5 MB file needs over 400 MB of it.

- **All Open tickets of an import are sent to the browser at once.** This works up to the 5 MB limit; much
  larger files would need pagination on the server. The history list is not paginated on the server either.
- **Imports cannot be deleted** from the interface.
- **Pending hours are a snapshot** from the file. They do not increase after the import.
- **Migrations assume one backend instance**, which is all the free plan offers. With several instances, run them
  as a separate step (Render's `preDeployCommand`, on paid plans).
- **Only comma-separated UTF-8 files** are supported.
