# Database design

The source of truth is the SQLAlchemy models in `backend/app/models/`. The schema is created and changed only through Alembic migrations (`backend/migrations/versions/`).

## Tables

### Identity (`models/identity.py`)

| Table | Purpose | Notes |
| --- | --- | --- |
| `users` | One row per person | `phone` unique, stored as `+91XXXXXXXXXX`. `email` unique, lower-case. `password_hash` is Argon2id. `token_version` invalidates sessions. `status`: active, suspended, deletion_requested. |
| `user_roles` | Many roles per user | patient, doctor, hospital_admin, platform_admin, content_reviewer. Unique on (user, role). |
| `otp_codes` | One-time codes | Only an HMAC-SHA256 of the code is stored. Expires after 10 minutes; 5 attempts; 5 sends per hour per number. |
| `consent_records` | Consent history | Append-only. A withdrawal is a new row, so every decision and its version is kept. |
| `patient_profiles` | Optional patient details | DOB, gender, city, state, emergency contact. None of it is required at registration. |

### Directory (`models/directory.py`)

| Table | Purpose | Notes |
| --- | --- | --- |
| `specialties` | Specialty catalogue | `slug`, English and Hindi names, icon. |
| `doctors` | Doctor profile | Linked 1:1 to a user. Unique on (council, registration number). `verification_status`: pending, verified, rejected, suspended. `verification_evidence` records what the reviewer checked. Only verified doctors appear in search. |
| `doctor_specialties` | Doctor ↔ specialty | Many-to-many. |
| `doctor_languages` | Languages spoken | ISO 639-1 codes. A separate table, so search by language is an indexed join on any database. |
| `hospitals` | Hospital or clinic | Address, coordinates, facilities (JSON), `has_emergency`, verification fields. |
| `hospital_departments` | Hospital ↔ specialty | Many-to-many. |
| `doctor_hospitals` | Affiliation | `affiliation_status`: pending, active, ended. |
| `hospital_admins` | Tenant boundary | A hospital admin can only act on hospitals listed here for them. |

### Scheduling (`models/scheduling.py`)

| Table | Purpose | Notes |
| --- | --- | --- |
| `appointment_slots` | Bookable time | `status`: available, held, booked, blocked. Unique on (doctor, start). Check `end_at > start_at`. **PostgreSQL only:** exclusion constraint `ex_slot_no_overlap` blocks overlapping ranges for one doctor (needs `btree_gist`). |
| `appointments` | A patient's request | `status`: requested, confirmed, rescheduled, completed, cancelled, no_show. Partial unique index: one *active* appointment per slot. Unique on (patient, idempotency key). |

### Content (`models/content.py`)

| Table | Purpose | Notes |
| --- | --- | --- |
| `medical_articles` | Health articles | Unique on (slug, language), so one slug has an English and a Hindi version. `content` is JSON with the 7 required sections. `review_status`: draft, in_review, published, archived. Publishing needs every section, at least one source, and a reviewer who is not the author. |
| `article_sources` | Citations | Title, publisher, URL, date. |

### Audit (`models/audit.py`)

| Table | Purpose | Notes |
| --- | --- | --- |
| `audit_logs` | Who did what | `prev_hash` + `row_hash` form a SHA-256 chain. `details` holds IDs and status values only: no names, phone numbers, reasons or clinical text. |

## Times

All timestamps are stored in UTC (`TIMESTAMPTZ` on PostgreSQL). The website shows them in `Asia/Kolkata`. "Available on" date filters use the Indian calendar day.

## Planned tables

Arriving in later migrations: `notifications`, `health_records` (with blob storage keys), `prescriptions`, `allergies`, `measurements`, `ai_conversations`, `reviews`, `payments`, and ABDM linking (ABHA number, consent artefacts).

## Before production

- Run on PostgreSQL with encryption at rest and automated, encrypted backups.
- Add row-level security policies for the hospital-admin tenant boundary as defence in depth. It is already enforced in the API.
- Partition or archive `audit_logs` once it grows, and take an advisory lock around audit inserts when running several API workers.
