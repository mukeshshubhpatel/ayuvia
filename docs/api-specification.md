# API specification

The live, always-current specification is the OpenAPI document the backend generates:

- Interactive docs: http://127.0.0.1:8000/docs
- OpenAPI JSON: http://127.0.0.1:8000/api/v1/openapi.json (import into Postman)

All endpoints are under `/api/v1`. Authenticated endpoints need `Authorization: Bearer <token>`. Errors return `{"detail": "..."}` with a message that is safe to show to users.

## Endpoints

| Method | Path | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/auth/register` | Public | Create account; sends OTP |
| POST | `/auth/request-otp` | Public | Resend code (`verify_phone` or `reset_password`) |
| POST | `/auth/verify-otp` | Public | Verify phone; returns token |
| POST | `/auth/login` | Public | Mobile or email + password |
| POST | `/auth/logout` | Signed in | Sign out on every device |
| POST | `/auth/reset-password` | Public | OTP + new password |
| GET | `/auth/me` | Signed in | Current user and roles |
| GET / PATCH | `/patients/me` | Signed in | Profile |
| GET / POST | `/patients/me/consents` | Signed in | Consent history / record a decision |
| POST | `/patients/me/deletion-request` | Signed in | Ask for account deletion |
| GET | `/specialties` | Public | Specialty list |
| GET | `/doctors` | Public | Search: `q, specialty, city, hospital_id, consultation_type, language, available_on, page, page_size` |
| GET | `/doctors/{id}` | Public | Verified doctor profile |
| GET | `/doctors/{id}/slots` | Public | Open slots: `from_date, days, consultation_type` |
| POST | `/doctors/apply` | Signed in | Submit doctor profile for verification |
| GET | `/doctors/me` | Doctor | Own profile and status |
| GET / POST | `/doctors/me/slots` | Verified doctor | List / publish slots (no overlaps) |
| GET | `/hospitals` | Public | Search: `q, city, state, hospital_type, specialty, emergency` |
| GET | `/hospitals/{id}` | Public | Profile with departments and doctors |
| POST | `/appointments` | Verified patient | Request a slot. Optional `Idempotency-Key` header. |
| GET | `/appointments/me` | Signed in | `when=upcoming\|past\|all` |
| GET | `/appointments/provider` | Doctor / hospital admin | Requests to act on |
| GET | `/appointments/{id}` | Patient, provider, admin | Details (404 for anyone else) |
| POST | `/appointments/{id}/cancel` | Patient or provider | Cancel; frees the slot |
| POST | `/appointments/{id}/reschedule` | Patient | Move to another slot with the same doctor |
| POST | `/appointments/{id}/status` | Provider | confirmed, completed, no_show, cancelled |
| GET | `/articles` | Public | `lang, category, q` |
| GET | `/articles/categories` | Public | Topic list |
| GET | `/articles/{slug}` | Public | `lang`; falls back to English |
| GET | `/symptom-checker/symptoms` | Public | Symptom list: `lang, q` |
| GET | `/symptom-checker/settings` | Public | Whether the optional AI reading step is available |
| POST | `/symptom-checker/parse` | Public | Find symptoms in free text: `text, lang, ai_consent` |
| POST | `/symptom-checker/assess` | Public | `age, sex, pregnant, symptoms[{code, present}], text, duration_days, severity, lang, ai_consent` → triage level, warning signs, possible conditions, follow-up questions |
| GET | `/conditions` | Public | `lang, q, body_system, letter, india_priority, page, page_size` |
| GET | `/conditions/body-systems` | Public | Body systems with counts |
| GET | `/conditions/{slug}` | Public | Full record in `lang`; untranslated sections fall back to English (`fallback_fields`) |
| GET | `/medicines` | Public | `lang, q` (generic, Hindi or brand name) |
| GET | `/medicines/lookup` | Public | Autocomplete over medicines and brands: `q` (2+ characters) |
| POST | `/medicines/interactions` | Public | `items[{kind: drug\|brand, id}]` (2–10), `lang` → interactions by severity, duplicate ingredients |
| GET | `/medicines/{slug}` | Public | Full record with brands, interactions and references; plus `identifiers`, `regulatory` (IN/US labelled), `more_info` links and `attributions` from accepted source records |
| GET | `/admin/knowledge/summary`, `/queue`, `/review-due` | Admin, reviewer | Counts, drafts with publishing problems, records due for re-review |
| POST | `/admin/knowledge/conditions/{slug}`, `/medicines/{slug}` | Admin, reviewer | `publish` or `unpublish`; 422 lists the problems if publishing is blocked |
| GET / POST | `/admin/knowledge/brands`, `/brands/{id}` | Admin, reviewer | Brand verification; `evidence` required |
| GET | `/admin/knowledge/sources` | Admin, reviewer | Source registry: licence, reuse rule, record count, last fetch |
| GET / POST | `/admin/knowledge/sources/records`, `/records/{id}` | Admin, reviewer | Source records; `accept` (note required, optional `public_summary`) or `dismiss` |
| GET / POST | `/admin/knowledge/sources/codes`, `/codes/{id}` | Admin, reviewer | Suggested codes; `verify` or `reject` |
| POST | `/admin/knowledge/sources/fetch/{slug}` | Admin, reviewer | Fetch the free sources again for one medicine |
| GET | `/admin/dashboard` | Admin | Counts and audit-chain check |
| GET | `/admin/doctors`, `/admin/hospitals` | Admin | Verification queues by `status` |
| POST | `/admin/doctors/{id}/verification` | Admin | Decide. `evidence` required to verify. |
| POST | `/admin/hospitals/{id}/verification` | Admin | Decide. `evidence` required to verify. |
| GET | `/admin/articles` | Admin, reviewer | Review queue |
| POST | `/admin/articles/{id}/review` | Admin, reviewer | publish, return_to_draft, archive |
| GET | `/admin/users` | Admin | Users (phone masked) |
| POST | `/admin/users/{id}/status` | Admin | Suspend or reactivate (reason required) |
| GET | `/admin/audit-logs`, `/admin/audit-logs/verify` | Admin | Read log / verify chain |
| GET | `/health`, `/meta` | Public | Liveness; emergency numbers and environment |

## Status codes the clients handle

| Code | Meaning |
| --- | --- |
| 401 | Not signed in, or token invalidated. The website clears the session. |
| 403 | Signed in but not allowed (wrong role, unverified phone, suspended). |
| 404 | Not found, or exists but this user may not see it (no existence leaks). |
| 409 | Conflict: slot taken, duplicate registration, invalid status change. |
| 422 | Validation error (field messages in `detail`). |
| 429 | Rate limit: OTP sends, or too many upcoming bookings. |
