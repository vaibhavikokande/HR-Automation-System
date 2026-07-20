# AI Recruitment Assistant

Automates the JD → parsing → resume import → semantic matching → ranked
shortlist → Excel export workflow for HR teams. See the architecture,
schema, and phased build plan discussed with the requester for the full
system design; this repo currently implements the **MVP slice**:

- JD upload (PDF/DOCX/TXT) and LLM-based structured parsing
- Manual bulk resume import with OCR fallback for scanned PDFs
- LLM-based resume field extraction
- Embedding-based semantic matching engine (skills/experience/education/
  location/notice-period) with a per-candidate rationale and P1/P2/P3
  priority classification
- Ranked candidate list + Excel dashboard export
- JWT auth with role-based access control (Admin/HR/Interviewer)
- Pipeline status tracking (Applied → ... → Joined)
- Search history persistence (per import run: query, downloaded/shortlisted/rejected)
- Recruiter dashboard (today's applications, downloads, pending screening,
  shortlisted/rejected, interviews, offers, joiners this week)
- Recruitment analytics (skills distribution, candidate location distribution,
  experience distribution, match-score histogram, time-to-hire, recruiter
  productivity) — `GET /api/v1/analytics`, optionally filtered by `job_id`
- Interview scheduling via Google Calendar: checks the HR user's and the
  interviewer's calendars for busy periods, intersects with HR-entered
  candidate availability windows, and books the chosen slot as a real
  calendar event on both calendars (see "Calendar scheduling" below)

Not yet implemented: Microsoft Outlook calendar support, live job-portal
sourcing via official APIs (no portal API access was available at build
time — candidate sourcing stays manual-import only, which is the compliant
default per the original constraints), and Celery-based background
processing (resume import currently runs synchronously per request, fine
for MVP volumes).

## Prerequisites

- Python 3.11+
- Node 18+
- PostgreSQL 16 (or `docker compose up postgres`)
- An `ANTHROPIC_API_KEY` (JD/resume structuring calls fail without one)
- `tesseract-ocr` and `poppler-utils` installed locally if you want OCR to
  work outside Docker (the Dockerfile installs both already)

## Backend setup

```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
cp ../.env.example ../.env   # then fill in ANTHROPIC_API_KEY, DATABASE_URL, JWT_SECRET_KEY
python scripts/init_db.py    # dev-only: creates tables directly from models
uvicorn app.main:app --reload
```

For a real deployment, use Alembic instead of `init_db.py`:

```bash
alembic revision --autogenerate -m "init"
alembic upgrade head
```

Register your first user via `POST /api/v1/auth/register` (role
`admin` or `hr`), then log in via `POST /api/v1/auth/login` to get a JWT.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL` if the backend isn't at `http://localhost:8000`.

## Docker Compose

```bash
docker compose up --build
```

Runs Postgres, the FastAPI backend, and the Next.js frontend together.

## Config

All external credentials (LLM key, DB URL, JWT secret, calendar/portal
API keys) are read from environment variables — see `.env.example`. No
credentials are hardcoded anywhere in the codebase.

## Calendar scheduling

Interview scheduling uses a Google Workspace **service account with
domain-wide delegation**, not per-user OAuth — appropriate for an internal
HR tool where HR/interviewers are all on the same Workspace domain:

1. In Google Cloud Console, create a service account and enable the
   Calendar API for its project.
2. Generate a JSON key for the service account and set
   `GOOGLE_CALENDAR_CREDENTIALS_JSON` to its file path.
3. In the Workspace Admin Console, grant that service account domain-wide
   delegation for the scope `https://www.googleapis.com/auth/calendar`.
4. Every `User.email` in this app must be a real address on that Workspace
   domain — the service account impersonates that address to read
   free/busy and create events on their actual calendar.

Candidate availability isn't pulled automatically (there's no candidate
self-service portal in this MVP) — HR enters the candidate's available
window(s) manually when scheduling, and `POST .../interview-slots/suggest`
intersects that window with both calendars' busy periods. Outlook/Microsoft
Graph support is not implemented; `app/services/calendar_client.py` is the
only place a second provider would need to plug in behind the same
interface `app/services/scheduling.py` already depends on.

## Candidate sourcing

Per the compliance constraint, this project does not scrape job portals.
Candidate sourcing today is the manual resume-bundle import endpoint
(`POST /api/v1/job-descriptions/{job_id}/resumes`). Wiring an official
job-portal API is a Layer 4 item once portal credentials/API access are
available — it would plug into the same `resume_parser`/`matching_engine`
services, just with a different upstream for the raw files.
