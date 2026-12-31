# Security and compliance

## In place now

| Control | Implementation |
| --- | --- |
| Passwords | Argon2id (argon2-cffi defaults). Letters + numbers, 8+ characters. |
| OTP | 6 digits from `secrets`. HMAC-SHA256 stored, never the code. 10-minute expiry, 5 attempts, 5 sends/hour/number. `/request-otp` answers the same whether or not a number is registered. |
| Sessions | Short-lived JWT (60 min) carrying `token_version`. Logout, password reset and suspension invalidate all existing tokens. |
| Authorization | Role checks on every protected route. Doctors see only their own appointments; hospital admins only their hospitals'. Other users get 404, not 403, so records cannot be probed. |
| Verification | Doctors and hospitals stay out of search until an admin verifies them **and records the evidence checked**. Admins cannot verify themselves. |
| Content safety | Articles cannot be published without all 7 sections, a source, and a reviewer other than the author. |
| Audit | Hash-chained log of security-relevant actions with IDs only. Integrity check shown on the admin dashboard. |
| Privacy in logs | The global error handler logs exception type and path, never request bodies. Audit details exclude personal and clinical text. Admin user lists mask phone numbers. |
| Data minimisation | Registration asks only for name, mobile, password and optional email. Everything else is optional. |
| Consent | Versioned, append-only consent records. Deletion requests flagged for admin processing. |
| HTTP | CORS allow-list, `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store` on API responses. Open-redirect protection on `?next=`. |
| Config safety | The API refuses to start outside development with the default JWT secret or with SQLite. The seed refuses to run in production. |

## Must do before real patient data

1. **SMS provider**: connect a DLT-registered SMS gateway; set `AC_DEV_EXPOSE_OTP=false` (it is already ignored outside development).
2. **Session storage**: the website keeps the access token in `localStorage`, which XSS can read. Move to an httpOnly, Secure, SameSite cookie set through a Next.js route handler, add refresh tokens, and add a Content-Security-Policy.
3. **Rate limiting**: add per-IP and per-account limits on login and search (Redis), and lock accounts after repeated failed logins.
4. **Infrastructure**: PostgreSQL with encryption at rest, private networking, TLS everywhere, encrypted automated backups with restore tests, secrets in Azure Key Vault.
5. **Health records** (Phase 2): private blob container, customer-managed keys, short-lived signed download URLs, and patient-controlled sharing.
6. **Testing**: OWASP ASVS review, dependency scanning in CI, an external penetration test focused on authorization (IDOR) before the pilot.
7. **Operations**: Sentry with PII scrubbing, alerting, incident-response and breach-notification runbook.

## Regulatory workstream (India)

| Area | What it means for AYUVIA |
| --- | --- |
| Digital Personal Data Protection Act, 2023 and DPDP Rules | Notice and consent in plain language (English and Hindi), purpose limitation, a grievance officer, data-principal rights (access, correction, erasure), breach notification to the Board and to affected users, retention limits. Health data needs extra care. |
| ABDM (Ayushman Bharat Digital Mission) | Later integration: ABHA creation/linking, Health Facility Registry and Healthcare Professionals Registry for verification, the consent manager for record sharing, and FHIR R4 profiles defined by NHA. Needs sandbox certification. |
| Telemedicine Practice Guidelines (2020) | Apply when online consultations are added: identity checks, consent, prescription rules, record keeping. |
| CDSCO / Medical Device Rules | The current scope (directory, booking, reviewed education) is not clinical decision software. The AI assistant must stay educational. Any feature that diagnoses or recommends treatment needs a regulatory assessment first. |
| NMC / state councils | Doctor verification should check the Indian Medical Register (NMC) or the relevant state council, and record the lookup. |

## Medical content

The 6 seeded articles follow the cited WHO and Government of India sources, but their reviewer is a **placeholder**. A qualified, named clinician must review and sign off every article (English and Hindi) before public launch, and re-review on a fixed schedule.

## Medical knowledge base and symptom checker

- All 40 conditions, 35 medicines and 30 interactions are published under the same **placeholder** reviewer. A named clinician must re-review each one (English and Hindi) before launch. The 43 brand entries are unverified and labelled as such.
- The symptom checker must be clinically validated before launch: run it on physician-reviewed vignettes, measure how reliably it detects emergencies, and keep the results with each `engine_version`. Get regulatory advice on whether it counts as software as a medical device under the Medical Devices Rules.
- The optional AI reading step sends the typed description to a US provider. It is off by default and needs consent each time. Before turning it on for real users, complete legal review under the DPDP Act (notice, consent and cross-border transfer), and sign a data processing agreement with zero-retention terms.
- Symptom-checker requests are not stored. If they are stored later (for example for quality review), treat them as health data: get consent, minimise the data, and set a retention limit.
- The public knowledge endpoints need rate limiting before launch.
- Content licensing rules are in [medical-knowledge-base.md](medical-knowledge-base.md).
- Medication facts from outside sources are reviewer-gated and licence-filtered ([medication-data-sources.md](medication-data-sources.md)). FAERS adverse-event reports and US recalls are never public; ATC codes stay hidden until a WHO licence is held; SNOMED CT codes are not stored until the NRCeS licence is registered. The importer sends no user data to the sources, only medicine names and codes.

## Android app

- **Token storage**: the sign-in token is kept in the Android Keystore through `expo-secure-store`, read once at start-up, and deleted on sign-out or when the API answers 401.
- **Transport**: development uses plain HTTP on the local network (`start-mobile.bat`, which runs the API with `run_dev.bat lan`). Use that only on a trusted network. Store builds must point `EXPO_PUBLIC_API_URL` at an HTTPS address; Android blocks plain HTTP in release builds by default, and that default should stay.
- **Booking retries**: the app sends the same `Idempotency-Key` header as the website, so a retry on a weak connection cannot book twice. Requests time out after 20 seconds.
- **Account deletion**: available inside the app (Profile), as Google Play requires.
- **Play Store**: the data safety form must list phone number, name, email, appointment details and symptom-checker text (processed, not stored).
