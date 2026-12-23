# Architecture

## Shape

A **modular monolith**: one FastAPI process, one PostgreSQL database, with each business area in its own module. Microservices would add deployment and debugging cost that a small team does not need yet. Modules talk to each other through plain function imports, so any one can be split out later if traffic or team size calls for it.

```
 Next.js website ──┐                      ┌── PostgreSQL (core data, pgvector later)
                   ├── HTTPS /api/v1 ── FastAPI ──┼── Redis (cache, rate limits: planned)
 Android (planned) ┘                      └── Blob storage (health records: planned)
```

## Backend modules (`backend/app/modules/`)

| Module | Responsibility |
| --- | --- |
| `auth` | Registration, OTP send/verify, login, logout-all, password reset |
| `patients` | Profile, consent history, deletion requests |
| `specialties` | Specialty catalogue (English + Hindi names) |
| `doctors` | Public search and profiles, doctor applications, slot publishing |
| `hospitals` | Public search and profiles |
| `appointments` | Requests, cancel, reschedule, provider status changes |
| `medical_content` | Published articles and categories |
| `admin` | Dashboard, verification queues, content review, users, audit log |

Shared code is in `app/core/`: settings, database session, Argon2id hashing, JWTs, role checks and pagination. Models are in `app/models/`.

## Key decisions

| Decision | Why |
| --- | --- |
| SQLAlchemy models portable between SQLite and PostgreSQL | Development works today with no Docker. Production runs on PostgreSQL. Tests run on SQLite files. |
| UUID primary keys | Safe to expose in URLs, and records can be merged across systems later (ABDM). |
| Appointments start as *requests* | Hospitals confirm by hand at first, so no integration with each provider's scheduling system is needed for launch. |
| Slot claimed with a conditional `UPDATE … WHERE status='available'` | Atomic on both databases. Exactly one of several simultaneous requests wins (covered by a test). A partial unique index is the second safeguard. On PostgreSQL, an exclusion constraint also blocks overlapping slots. |
| `Idempotency-Key` header on booking | A retried request from a weak mobile connection returns the original booking instead of creating a second one. |
| `token_version` on users | Logout, password reset and suspension invalidate every token already issued, without a token blacklist. |
| Hash-chained audit log | Each row stores the hash of the previous row, so any edit or deletion is detectable (`/admin/audit-logs/verify`). |
| Website renders on the client and calls the API | One API serves web and Android. Pages are prerendered shells (Next.js Cache Components) that fetch data in the browser. Public profile pages can move to server rendering later for search-engine indexing. |
| Hindi via an in-app dictionary | Small and dependency-free while there are two languages. Move to `next-intl` or similar if more Indian languages are added. |

## Request flow: booking an appointment

1. The website loads `/doctors/{id}/slots` (available slots only, future only, verified doctors only).
2. The patient picks a slot. The browser sends `POST /appointments` with a fresh `Idempotency-Key`.
3. The API checks the patient is verified and active, and has fewer than 5 upcoming requests.
4. The slot moves from `available` to `held` in one conditional UPDATE. If no row changes, the API returns 409 and the website reloads the slots.
5. The appointment row is created as `requested`. An audit row (IDs only) is written in the same transaction.
6. The doctor, or an admin of that hospital, confirms it (`held` → `booked`) or declines it (slot released).

## Environments

| Setting | Development | Production |
| --- | --- | --- |
| Database | SQLite file | PostgreSQL (Azure Database for PostgreSQL) |
| OTP | Returned in API response | SMS provider (DLT-registered template) |
| `AC_JWT_SECRET` | Default allowed | Required, 32+ characters; startup fails otherwise |
| Demo seed | Allowed | Refused |
