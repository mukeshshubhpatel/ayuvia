# Roadmap and milestone status

Based on the 20-week plan in Product Blueprint v1.0. Status as of 22 December 2026.

## Milestones

| # | Milestone | Status |
| --- | --- | --- |
| 1 | Finalize product name and brand identity | Name chosen: AYUVIA (22 December 2026); trademark, domain and company-name checks still to do |
| 2 | Create GitHub monorepo | Local git repository with the full monorepo; not yet on GitHub |
| 3 | Set up FastAPI backend | Done |
| 4 | Set up PostgreSQL and Alembic | Done (local PostgreSQL 17; docker-compose for machines with Docker) |
| 5 | Implement authentication and user roles | Done |
| 6 | Create patient, doctor and hospital models | Done |
| 7 | Build doctor and hospital APIs | Done |
| 8 | Build responsive website homepage | Done |
| 9 | Build doctor and hospital search | Done |
| 10 | Build appointment workflow | Done (request → confirm, cancel, reschedule) |
| 11 | Create Android application | Patient app done in Expo (runs in Expo Go); store build, icon and real-device testing still to do |
| 12 | Build admin dashboard | Done |
| 13 | Add English/Hindi translations | Done for the interface and 2 articles; needs professional translation review |
| 14 | Add medical content management | Review workflow done; authoring screens still to build |
| 15 | Complete security and integration testing | 84 automated backend tests; external testing still to do |
| + | Symptom checker, condition library, medicine information | Done with a 40-condition / 35-medicine starter set; clinical validation and reviewer sign-off still to do |

## Next sprint (suggested)

1. **Notifications**: SMS and email on request, confirmation and cancellation (provider-agnostic interface, DLT templates).
2. **Session hardening**: httpOnly cookie sessions, refresh tokens, Redis rate limiting, CSP.
3. **Article authoring**: editor screens for authors, version history, scheduled re-review.
4. **Hospital admin tools**: manage departments, doctor affiliations and staff.
5. **CI**: GitHub Actions running pytest, ESLint, type checks and the Next.js build on every pull request.
6. **Azure staging**: App Service or Container Apps, Azure Database for PostgreSQL, Key Vault.
7. **Knowledge base growth**: register with NRCeS (SNOMED CT) and the WHO ICD-11 API, license an interaction database, recruit clinical reviewers, and import conditions in batches through the draft → review flow.
8. **Symptom checker validation**: a physician-reviewed set of clinical vignettes, measured emergency detection, and rate limiting on the public endpoints.

## Phase 2

- AI health assistant (RAG over reviewed articles with pgvector, citations, English and Hindi, emergency escalation, no diagnosis or prescribing), with a physician-reviewed evaluation set.
- Patient health dashboard: uploaded reports, medications, allergies, timeline (patient-controlled).
- Android app: push notifications, offline reading, Play Store release.
- ABDM sandbox integration.
