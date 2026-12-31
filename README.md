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
- [Environment variables](#environment-variables)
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

This is optional. Set `DATABASE_URL` in `backend/.env` to a PostgreSQL address. To run the backend tests
against PostgreSQL, set `TEST_DATABASE_URL` instead. **The tests erase that database**, so its name must
contain `test`.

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
| `backend/tests/test_migrations.py` | Migrations match the models, can be reversed, and keep existing records |
| `frontend/src/**/*.test.ts(x)` | API client, filters, pagination, reports, and the full upload, history and export flows |

GitHub Actions runs all of this on every push to `main` and every pull request, with the backend tests on
both SQLite and PostgreSQL. See `.github/workflows/ci.yml`.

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

**In production**, `render.yaml` sets every variable. Render fills in the database address and both public
addresses itself, so nothing secret is stored in the repository. `VITE_` variables become part of the public
JavaScript and must never hold a secret.

## Deploying SmartDesk to GitHub and Render

`render.yaml` describes the three parts to Render: the `smartdesk` static site, the `smartdesk-api` web
service, and the `smartdesk-db` PostgreSQL database. The backend and database run in Singapore. All three use
free plans.

> **Free databases are temporary.** Render makes a free PostgreSQL database inaccessible 30 days after it was
> created, and deletes it with its data 14 days later. To keep the import history, move `smartdesk-db` to a
> paid plan before then: change its `plan` in `render.yaml` and push. A workspace can have one free database.

### 1. Publish to GitHub

1. Create an empty repository named `smartdesk` at https://github.com/new. Do not add a README, .gitignore
   or license, because the project already has its files.
2. In the project folder, run:

   ```bash
   git init -b main
   git add .
   git status
   git commit -m "Add SmartDesk"
   git remote add origin https://github.com/Karanreddy033/smartdesk.git
   git push -u origin main
   ```

   Before committing, check that `git status` lists no `.env` file, database file, `node_modules` or `.venv`.
3. Open the repository on GitHub. You should see `render.yaml`, `backend`, `frontend` and this README.
4. Open the **Actions** tab and wait until the CI run is green.

### 2. Deploy to Render

1. Sign in at https://dashboard.render.com. If asked, connect your GitHub account and give Render access to
   the `smartdesk` repository.
2. Select **New > Blueprint**, then **Connect** next to `smartdesk`.
3. Give the Blueprint a name and keep the `main` branch.
4. Review the list. It should show one database, one web service and one static site, all free.
5. Select **Deploy Blueprint**. The first deployment takes a few minutes.

You do not enter any environment variables, and you do not create the database yourself. Render may add a
short suffix to the names, such as `smartdesk-api-ab12`.

### How the two addresses are connected

The frontend must know the backend's address when it is *built*, and the backend must know the frontend's
address when it *runs*. Render assigns both when it creates the services, and `render.yaml` passes them on:

| Variable | Set on | Filled with |
|---|---|---|
| `VITE_API_BASE_URL` | `smartdesk` | The public address of `smartdesk-api` |
| `CORS_ORIGINS` | `smartdesk-api` | The public address of `smartdesk` |

Because each service needs the other's address, Render creates the API first and adds `CORS_ORIGINS` once the
website exists. Until then the API runs but refuses requests from every website.

If either is missing or wrong, check it on the service's **Environment** page. After correcting it, redeploy
that service. The frontend needs a new build, because the address is part of the built files.

If you add a **custom domain**, replace the matching `fromService` block in `render.yaml` with
`value: https://your-domain.example` and push. Values changed only in the Dashboard are overwritten by the
next Blueprint sync.

### 3. Verify the deployment

1. In the Render Dashboard, open `smartdesk-api`. Its address is at the top of the page. Add `/api/health` to
   it; the answer should be `{"status":"ok","database":"ok","version":"1.0.0"}`. The address on its own opens the
   API documentation.
2. Open `smartdesk`. The address at the top of that page is the **public website**.
3. Upload `sample_data/sample_tickets.csv` and compare the result with the [example](#example).
4. Work through the [checklist](#deployment-checklist).

### Continuous deployment

```
git push ──► GitHub Actions ──► all checks pass ──► Render builds, migrates and deploys
                      └──► a check fails ──► nothing is deployed
```

Render redeploys only the part that changed. Before the new backend starts, it applies pending migrations. If
a migration or the health check fails, the previous version stays online.

- **Logs:** open a service and select **Logs**, or select a deployment on its **Deploys** page.
- **Deploy manually:** open the service's **Deploys** page and use the **Manual Deploy** menu.
- **Roll back:** on the **Deploys** page, select **Rollback** next to an earlier successful deployment. Render
  then turns automatic deployment *off* for that service. Turn it on again in **Settings** after fixing the
  problem.
- **Migrations are not rolled back.** Prefer changes that the previous version can live with, such as adding
  a column, and remove old columns in a later release.

### Deployment checklist

Before publishing:

- [ ] Backend tests, frontend tests and `npm run build` pass locally
- [ ] `git status` lists no `.env` files, databases or passwords

After deploying:

- [ ] The GitHub Actions run on `main` is green
- [ ] `/api/health` answers with status 200 and `"database":"ok"`
- [ ] The website opens over `https://` and shows the public demo notice
- [ ] Uploading `sample_tickets.csv` gives 6 valid, 5 Open, 1 Closed, 2 High, 1 Medium and 2 Low
- [ ] Uploading `tickets_with_errors.csv` lists 8 rejected rows
- [ ] **Export prioritized CSV** downloads the tickets in the same order
- [ ] After refreshing the page, the history is still there and an earlier import can be reopened
- [ ] After **Manual Deploy** on `smartdesk-api`, the history is still there
- [ ] A reminder is set for the free database's 30-day limit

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
- In production, only the website's exact address may call the API from a browser, all traffic uses HTTPS, and
  the database accepts connections only from Render's private network.
- Passwords are never in the repository or in error messages. Render supplies the database address.
- Dependency versions are pinned in `requirements.txt` and `package-lock.json`.
- Exported Ticket IDs that start with `=`, `+`, `-` or `@` get a leading apostrophe, so that a spreadsheet
  does not run them as formulas.

## Known limitations

- **There is no authentication, so this is not a secure multi-user system.** On the public demo, every visitor
  sees the same history and can add to it. Upload made-up data only, never real customer information.
- **Free hosting has limits.** The database expires after 30 days, as described above, and holds 1 GB without
  backups. The backend sleeps after 15 minutes without visitors and then takes about a minute to wake up.
- **The hosted demo accepts files up to 1 MB**, about 40,000 tickets. Its server has 512 MB of memory, and a
  5 MB file needs over 400 MB of it.

- **All Open tickets of an import are sent to the browser at once.** This works up to the 5 MB limit; much
  larger files would need pagination on the server. The history list is not paginated on the server either.
- **Imports cannot be deleted** from the interface.
- **Pending hours are a snapshot** from the file. They do not increase after the import.
- **Migrations assume one backend instance**, which is all the free plan offers. With several instances, run them
  as a separate step (Render's `preDeployCommand`, on paid plans).
- **Only comma-separated UTF-8 files** are supported.
