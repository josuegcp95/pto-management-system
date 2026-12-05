# PTO-Management-System

CMSC 495 Capstone: AI-Assisted PTO Management System

## Team

| Name | Role | Main contributions |
|---|---|---|
| Nicolas DiPaolo | Lead Architect | Database schema and migrations, data models, authentication, PTO endpoints, seed script, request cancellation |
| Evan Darby | Interface Designer | Login page, employee and manager dashboards, frontend API client, session persistence |
| Josue Cruz | Integration Lead | Rule engine, PTO policy, AI chatbot (backend and UI), CI/CD pipeline, Render deployment, annual PTO reset |

## Live Deployment

- **App:** https://pto-web.onrender.com
- **API:** https://pto-api-m5lw.onrender.com ([API docs](https://pto-api-m5lw.onrender.com/docs))

## Features

- **Login with roles:** email/password login with JWT tokens. Employees and managers see different dashboards.
- **Employee dashboard:** view your PTO balance (available, used, pending) and submit requests with an optional reason. Each request shows its dates, hours, status, policy notices, and the manager's comment.
- **Rule engine:** invalid requests are rejected (past start date, end before start, no workdays, overlapping requests). Policy concerns are flagged for the manager: short notice (under 7 days), long requests (more than 10 workdays), and requests that exceed the available balance. Weekends and company holidays are not counted.
- **Cancel requests:** employees can cancel their own pending requests, and the reserved hours return to their balance.
- **Manager review:** managers see pending requests from their own team and approve or deny them with an optional comment. Approval is blocked if it would exceed the employee's balance.
- **AI policy chatbot:** any logged-in user can ask questions about the PTO policy. Answers come only from `backend/app/policy/pto_policy.md`. Every answer shows the policy section it came from, and answers the policy doesn't cover are marked for confirmation with a manager or HR.
- **Stays logged in:** refreshing the page keeps you logged in until you log out or your session expires.
- **Annual reset:** a script starts each new PTO year with 120 hours plus up to 40 carried-over hours (see [Annual PTO Reset](#annual-pto-reset)).

## How to Use

Open https://pto-web.onrender.com and log in with one of the [demo accounts](#demo-accounts).

**Employees** (e.g. `bob@example.com`)
1. Check your balance at the top of the dashboard: available, used, and pending hours.
2. Submit a request: pick a start and end date, add an optional reason, and click submit. Weekends and company holidays aren't counted.
3. Read any policy notices on the request, such as short notice or a long request. Your manager sees them too.
4. Track your requests and their status. Click **Cancel** on a pending request if your plans change.

**Managers** (`manager@example.com`)
1. Review pending requests from your team, including dates, hours, reason, and policy notices.
2. Add an optional comment and click **Approve** or **Deny**. Approval is blocked if the employee doesn't have enough hours.

**PTO Policy Assistant** (everyone)
- Type a question about the PTO policy, such as "How many hours carry over into next year?", and press Enter.
- Each answer shows its **Source** section in the policy. If the policy doesn't cover the question, the answer says so and asks you to confirm with your manager or HR.
- The assistant can't see your balance or requests and can't approve time off.

## Quality and Performance

**Tests and coverage.** 130 backend tests with **95% code coverage**, run on every pull request and every merge to `main` against PostgreSQL 18 in CI (locally they use SQLite by default). Every change is reviewed and approved by a teammate before merging.

```bash
cd backend
pytest --cov=app
```

**Response times.** Measured on the live Render deployment on December 5, 2026 with `python -m scripts.benchmark` (run from `backend/`):

| Endpoint | Requests | Median | Slowest |
|---|---|---|---|
| `GET /health` | 20 | 99 ms | 160 ms |
| `POST /api/v1/auth/login` | 20 | 596 ms | 712 ms |
| `GET /api/v1/pto/balance` | 20 | 93 ms | 149 ms |
| `GET /api/v1/pto/requests` | 20 | 100 ms | 202 ms |
| `POST /api/v1/ai/chat` | 5 | 1042 ms | 1481 ms |

- The AI chatbot answers in about 1 second, well under our 10-second requirement.
- Login is slower than other endpoints by design: bcrypt password hashing is intentionally slow to resist brute-force attacks.

## CI/CD Pipeline

1. Every push to a pull request runs GitHub Actions: backend tests (with a PostgreSQL 18 service and `alembic upgrade head`) and the frontend lint and build.
2. `main` is protected: merging requires a pull request, one teammate approval, both checks passing, and resolved review comments.
3. After a merge, CI runs again on `main`. When it passes, Render deploys the API and frontend automatically, running database migrations before the new API version goes live.

![GitHub Actions runs](docs/images/github-actions.png)

![Render deploy](docs/images/render-deploy.png)

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React + TypeScript (Vite), Oxlint |
| Backend | Python 3.12 + FastAPI |
| Database | PostgreSQL (Render) |
| AI | OpenAI API (backend only) |
| CI/CD | GitHub Actions + Render auto-deploy |

## Repository Structure

```
pto-management-system/
├── backend/        FastAPI app, tests, scripts
├── frontend/       React + TypeScript app
├── .github/        CI workflow and PR template
└── .nvmrc          Node version (24 LTS)
```

## Prerequisites

- Git
- Python 3.12
- PostgreSQL 15+ (running locally)
- Node.js 24 LTS (via [nvm](https://github.com/nvm-sh/nvm); run `nvm use` in the repo root)
- VS Code (recommended)

## Local Setup

### 1. Clone

```bash
git clone https://github.com/josuegcp95/pto-management-system.git
cd pto-management-system
```

### 2. Local PostgreSQL Database

- Ensure PostgreSQL is running locally 
- Create the `pto_db` database with the following commands depending on your platform:

- Windows:
```bash
psql -U postgres -c "CREATE DATABASE pto_db;"
```

- MacOS:
```bash
brew install postgresql@18
brew services start postgresql@18
createdb pto_db
```

### 3. Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # then fill in local values (see below), update DATABASE_URL
alembic upgrade head
python -m scripts.seed             # load demo accounts (see "Demo Accounts" below)
uvicorn app.main:app --reload
```

- Health check: http://localhost:8000/health
- API docs: http://localhost:8000/docs
- Run tests: `pytest` (uses an in-memory SQLite database, no setup needed)
- Run tests against PostgreSQL, like CI does: `TEST_DATABASE_URL=postgresql://localhost/pto_test pytest`. Use a separate, empty database: the tests drop and recreate all tables.
- Run migrations: `alembic upgrade head`
- Generate a new migration: `alembic revision --autogenerate -m "description"`

### 4. Frontend

In a second terminal:

```bash
cd frontend
nvm use
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:5173 and log in with one of the [demo accounts](#demo-accounts).

To work on the frontend without the backend, set `VITE_USE_MOCK_API=true` in `frontend/.env.local`. Mock mode uses built-in sample data: any email and password logs in, and emails starting with `manager@` log in as a manager.

### Backend Dependencies

`backend/requirements.in` lists the direct dependencies. `backend/requirements.txt` is the lockfile generated from it, with every package pinned, so local machines, CI, and Render install the same versions.

To add or upgrade a dependency, edit `requirements.in` (never `requirements.txt` directly), then from `backend/` with the venv active:

```bash
pip-compile requirements.in -o requirements.txt
pip install -r requirements-dev.txt
```

Commit both files.

## Environment Variables

| Variable | File | Purpose | Local value |
|---|---|---|---|
| `DATABASE_URL` | `backend/.env` | PostgreSQL connection string | Windows: `postgresql+psycopg://postgres:postgres@localhost:5432/pto_db` MacOS: `postgresql+psycopg://YOUR_MAC_USERNAME@localhost:5432/pto_db` |
| `JWT_SECRET` | `backend/.env` | Signs login tokens | Any dev string, e.g. `dev-only-local-secret` |
| `OPENAI_API_KEY` | `backend/.env` | OpenAI access | Empty unless working on AI features |
| `OPENAI_MODEL` | `backend/.env` | OpenAI model for the chatbot | `gpt-5.4-mini` (default) |
| `AI_PROVIDER` | `backend/.env` | `openai` or `mock` (fixed demo reply, no API calls) | `mock` if you don't have an OpenAI key |
| `FRONTEND_ORIGIN` | `backend/.env` | Allowed origin for CORS | `http://localhost:5173` |
| `VITE_API_URL` | `frontend/.env.local` | Backend URL | `http://localhost:8000` |
| `VITE_USE_MOCK_API` | `frontend/.env.local` | `true` uses built-in mock data instead of the backend | `false` |

- **Never commit `.env` or `.env.local` files.** Both are gitignored. Production values live only in Render.
- **OpenAI keys:** you don't need one unless you're working on the AI feature. The rest of the app runs without it. If you do need one, ask the Integration Lead for your own dev key; keys are never shared between developers.

## Demo Accounts

Load or reset the demo accounts with the seed script. It is safe to run more than once: demo users and their requests are updated in place, and balances are recalculated.

- **Locally:** from `backend/` with the venv active, after `alembic upgrade head`, run `python -m scripts.seed`.
- **On Render:** open the `pto-api` service in the Render dashboard, go to the **Shell** tab, and run `python -m scripts.seed`.

| Name | Email | Password | Role | Balance (Total / Used / Pending / Avail) |
|---|---|---|---|---|
| Alice Manager | `manager@example.com` | `manager-pass-123` | `manager` | 120h / 0h / 0h / 120h |
| Bob Employee | `bob@example.com` | `bob-pass-123` | `employee` | 120h / 40h / 24h / 56h |
| Carol Employee | `carol@example.com` | `carol-pass-123` | `employee` | 120h / 16h / 16h / 88h |
| David Employee | `david@example.com` | `david-pass-123` | `employee` | 120h / 0h / 96h / 24h |

- **Alice Manager** supervises Bob, Carol, and David.
- **Bob Employee** has 1 approved request (40h) and 1 pending request over Thanksgiving week (24h).
- **Carol Employee** has 1 approved request (16h), 1 pending request with a `SHORT_NOTICE` flag (16h), and 1 denied request (24h).
- **David Employee** has 1 pending request with a `LONG_REQUEST` flag (96h).

## Annual PTO Reset

On January 1, run the reset script to start the new PTO year (policy Sections 2 and 8). Each employee gets 120 hours plus up to 40 unused hours from last year. Anything above 40 expires, and pending requests stay pending.

```bash
python -m scripts.annual_reset --dry-run   # preview, changes nothing
python -m scripts.annual_reset             # apply for the current year
```

Run it from `backend/` locally, or in the `pto-api` **Shell** tab on Render. It is safe to run more than once: balances already on the new year are skipped, and it refuses to start a year that hasn't begun.

## Development Workflow

1. Branch from `main`: `feature/...`, `fix/...`, `chore/...`, or `docs/...`
2. Commit using the same prefixes, e.g. `feat: add PTO request form`
3. Open a pull request and fill in the template
4. CI runs backend tests and frontend lint/build automatically
5. Get **one teammate approval**, **all checks green**, and **all review comments resolved** before merging
6. **Squash and merge.** Render deploys automatically after CI passes on `main`

> **Branch protection:** `main` requires a pull request, one approval, passing CI checks, and resolved conversations before merging. Only squash merging is allowed.