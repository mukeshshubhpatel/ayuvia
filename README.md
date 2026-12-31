# AYUVIA

## Summary

AYUVIA is a healthcare platform for India. Patients can find verified doctors and hospitals, request appointments, and read medically reviewed health information in English and Hindi. Doctors and hospitals confirm requests in a provider portal. Platform staff verify credentials and review content in an admin console.

This repository holds **Sprint 1 of the product blueprint**: a working FastAPI backend, a Next.js website, a database schema with migrations, and an automated test suite. Every doctor, hospital and registration number in the seed data is invented for development.

## What works today

| Area | Status |
| --- | --- |
| Registration with mobile OTP, sign-in, sign-out (all devices), password reset | Done |
| Patient profile, consent records, account-deletion request | Done |
| Doctor search: name, specialty, city, hospital, consultation type, language, date | Done |
| Hospital search: city, state, type, department, 24×7 emergency | Done |
| Doctor and hospital profiles with directions and call links | Done |
| Appointment requests, double-booking protection, idempotent retries, cancel, reschedule | Done |
| Provider portal: confirm, decline, complete, no-show; doctors publish their own slots | Done |
| Admin: dashboard, doctor/hospital verification with recorded evidence, content review, user suspension, audit log | Done |
| Health articles in English and Hindi with sources, reviewer and review date | Done (6 starter articles) |
| Symptom checker: English, Hindi or Hinglish text or a symptom list; emergency warning rules; possible conditions; follow-up questions; how urgently to get care | Done (40 conditions; optional AI reading step, off by default) |
| Disease and condition library: A–Z, search, body systems; all standard fields; India notes; references; reviewer and review date | Done (40 conditions) |
| Medicine information: uses, side effects, precautions; Indian brand search; interaction checker | Done (35 medicines, 43 brands, 30 interactions) |
| Bulk import (always as drafts) and a review console for conditions, medicines and brands | Done, see [docs/medical-knowledge-base.md](docs/medical-knowledge-base.md) |
| Medication data from free sources (RxNorm, openFDA, DailyMed, MedlinePlus, PubChem; ABDM and CDSCO import), licence-checked, reviewer-gated | Done, see [docs/medication-data-sources.md](docs/medication-data-sources.md) |
| English/Hindi interface | Done |
| Tamper-evident audit log | Done |
| Android app (Expo): search, booking, appointments, symptom checker, library, medicines, interactions, profile | Done for patients; runs in Expo Go, see [apps/mobile/README.md](apps/mobile/README.md) |
| AI health assistant, health records | Planned (Phase 2, see [docs/roadmap.md](docs/roadmap.md)) |

## Project layout

```
aarogya-connect/
├── apps/
│   ├── web/            Next.js 16 + TypeScript + Tailwind CSS 4 website
│   └── mobile/         React Native (Expo SDK 58) Android app; shares text, types and formatting
│                       with the website (apps/web/src/lib)
├── backend/
│   ├── app/
│   │   ├── core/       settings, database, security, auth dependencies, pagination
│   │   ├── models/     SQLAlchemy models (identity, directory, scheduling, content, audit)
│   │   ├── modules/    one folder per business module: auth, patients, doctors, hospitals,
│   │   │               specialties, appointments, medical_content, conditions, medicines,
│   │   │               symptom_checker, admin
│   │   ├── knowledge/  knowledge-base schemas, loader, importer CLI and the starter data
│   │   ├── seed.py     demo data loader
│   │   └── main.py     FastAPI app
│   ├── migrations/     Alembic migrations
│   └── tests/          pytest suite (84 tests)
├── docs/               architecture, database, API, security, roadmap
└── docker-compose.yml  PostgreSQL + Redis + API for when Docker is installed
```

## Run it locally (Windows)

You need Python 3.12+ and Node.js 20+. The database is PostgreSQL 17 on localhost:5432 (user, password and database all `aarogya`), set in `backend/.env`. Without PostgreSQL, set `AC_DATABASE_URL=sqlite:///./aarogya_dev.db` instead.

**Quickest:** double-click `start-dev.bat`. It starts PostgreSQL (`start-db.bat`), then opens two windows (API and website), and applies migrations and demo data on first run. `stop-db.bat` stops the database.

**Android app:** double-click `start-mobile.bat` and scan the QR code with Expo Go on a phone on the same Wi-Fi. Details in [apps/mobile/README.md](apps/mobile/README.md).

**By hand:**

```powershell
# 1. Backend API on http://127.0.0.1:8000  (interactive docs at /docs)
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\alembic upgrade head
.venv\Scripts\python -m app.seed
.venv\Scripts\uvicorn app.main:app --reload --port 8000

# 2. Website on http://localhost:3000  (new terminal)
cd apps\web
npm install
npm run dev
```

### Demo sign-ins

| Role | Mobile | Password |
| --- | --- | --- |
| Patient | 9000000002 | Patient@123 |
| Doctor (Dr. Ananya Rao, Mumbai) | 9100000001 | Doctor@123 |
| Hospital admin (Mumbai demo hospital) | 9000000004 | Hospital@123 |
| Platform admin | 9000000001 | Admin@12345 |
| Content reviewer | 9000000003 | Review@12345 |

No SMS provider is connected yet. In development, the API returns the OTP in its response and the website shows it on screen.

### PostgreSQL

This PC uses a per-user PostgreSQL 17 install (no admin rights needed): programs in `%LOCALAPPDATA%\Programs\PostgreSQL17`, data in `%LOCALAPPDATA%\PostgreSQL17\data`, log in `%LOCALAPPDATA%\PostgreSQL17\server.log`. It listens on localhost only and does not start with Windows, so run `start-db.bat` (or `start-dev.bat`) after a restart. Open a SQL shell with `psql -h localhost -U aarogya aarogya`.

On a machine with Docker, `docker compose up -d db redis` gives the same database (stop the local server first, as both use port 5432).

On PostgreSQL, the migration also adds an exclusion constraint that stops a doctor having overlapping slots. The automated tests still run on a throwaway SQLite copy.

## Tests

```powershell
cd backend; .venv\Scripts\python -m pytest -q      # 84 tests: auth, OTP limits, search, verification,
                                                    # booking races, idempotency, access control, audit chain,
                                                    # knowledge base, import/review, symptom checker rules
cd apps\web; npx tsc --noEmit; npx eslint src; npm run build
```

## Before real patients use it

The demo is not ready for real patient data. [docs/security-and-compliance.md](docs/security-and-compliance.md) lists what must be done first. The main items are: connect an SMS provider, move sessions to httpOnly cookies, run on PostgreSQL with encryption and backups, have a qualified clinician review every article and knowledge-base record, clinically validate the symptom checker, and complete the DPDP Act and ABDM work.
