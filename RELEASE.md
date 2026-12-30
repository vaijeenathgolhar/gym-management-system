# v0.9.0 release candidate — acceptance gates

All runtime gates remain open until independently executed. Use synthetic data only.

- [ ] Fresh PostgreSQL migration and upgrade from v0.8 backup; verify no schema drift.
- [ ] Backend tests, frontend production build and browser smoke tests.
- [ ] Login/logout, CSRF, role isolation and direct API authorization for every role.
- [ ] Membership renewal/freeze/cancel, installments, refunds, concurrent payments.
- [ ] Attendance pass expiration, replay, concurrent redemption and checkout.
- [ ] Training approval, completion and member privacy; consent and notification retry.
- [ ] Restore encrypted backup to isolated database and compare record counts.
- [ ] TLS ingress, trusted proxy, shared rate limiter, secret rotation and security review.
- [ ] Resolve remaining V1 gaps: QR camera/rendering, templates, trainer history, recurring expenses, printable receipts, birthday reminders, WhatsApp, health data protection.

## Local container smoke test
Copy .env.example to .env, replace secrets, keep DEBUG=1, then run:

```sh
docker compose -f compose.release.yml up -d db
docker compose -f compose.release.yml build
docker compose -f compose.release.yml run --rm backend python manage.py migrate
docker compose -f compose.release.yml run --rm -e DEMO_PASSWORD backend python manage.py seed_demo
docker compose -f compose.release.yml up -d
```
Set DEMO_PASSWORD in your shell to a unique 12+ character test password before seeding. Open http://localhost:8080 and use demo_owner, demo_frontdesk, demo_trainer or demo_member. Never use demo accounts in production. The release compose is a loopback-only smoke-test configuration, not a TLS deployment. Do not run it against an existing production volume. Use a distinct Compose project name for isolated tests.

## Rollback
Retain the previous image/source and a verified database backup before upgrading. Stop writers, restore into an isolated database, validate, then switch traffic under operator control. No new migration in this version. Never use `down -v` on a database you need.

## v0.9.1 — 2026-12-30

Release remains blocked pending runtime tests, PostgreSQL migration execution, frontend build and security verification. New regression tests are not yet executed.

## v0.9.2 — QR and trainer assignment
Release gate: test QR rendering, camera denial/fallback, expiry/replay, assignment/unassignment, migration and authorization. No runtime verification yet.

## v0.9.3 — Training templates
Owner-approved reusable workout/diet templates with weekly text schedule (1–100 items), scoped bulk assignment (1–50 members), independent unapproved plan copies, audit records. Migration 0007 adds TrainingTemplate; prior migrations preserved. Editing a template resets approval. Structured nutrition macros, UI editing of individual plans and qualified diet review remain pending. Runtime tests require Django and frontend dependencies; do not deploy as production-ready. GitHub unchanged.

## v0.9.4 — Recurring expenses and birthday reminders
Added owner-only recurring expense API and creation form, monthly occurrence uniqueness, optional birthday field, separate birthday reminder opt-in (default off), and send-time consent check. Run `python manage.py recurring_expenses` daily from backend; only current month is generated, with short months clamped to their last day. Generated expenses are treated as recorded outflows; enable only for expenses actually paid on schedule. No historical backfill, no automatic scheduler, no WhatsApp integration. Birthday reminders use exact calendar dates (Feb 29 only in leap years). Existing email reminders retained. Migration 0008 adds two models and two fields; previous migrations unchanged. Runtime tests and frontend build remain unverified. GitHub unchanged.


## v0.9.5: Staff TOTP login with replay counter and operator-assisted enrollment; enrollment revokes existing database sessions. Fernet encryption for HealthConsent conditions, injuries and allergies and MFA secrets. Production requires FIELD_ENCRYPTION_KEYS and REDIS_URL; set REQUIRE_STAFF_MFA=1 explicitly (development example is 0). Generate key with python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" and store securely outside repository. First key encrypts; subsequent keys decrypt older records; rotation/re-encryption procedure still pending. Run migrate with stable keys, then python manage.py enroll_mfa USERNAME on a trusted private terminal; wait for next code before login. No self-service recovery codes; operator replacement only. Migration 0009 is intentionally irreversible; restore pre-migration backup for rollback. Existing backups may contain plaintext. Other health-related fields, logs, database backups and concurrent session revocation are not comprehensively protected. Django runtime and Redis tests pending. Production Redis must be provisioned separately. GitHub unchanged.


## v0.9.6 — QA

v0.9.6: Python compilation, JSX parsing, migration byte comparison passed. Django install unavailable; npm offline install unavailable; Docker unavailable. Runtime, database, MFA, browser and deployment gates remain open.

## v0.9.7 — browser release gate
Added Playwright smoke tests for four demo roles and anonymous access, CI browser execution and failure traces. Tests use synthetic accounts on an isolated development database; MFA is not exercised by these browser tests. No schema changes. Runtime execution remains blocked locally by missing Django/npm dependencies and Docker. GitHub synchronization deferred.


## v0.9.8 — manual fee records only
User confirmed manual fee recording is allowed; no payment processing or refund creation. API renamed to `/api/fee-records/`; old payment route and refund action removed. Existing Payment and Refund tables retained for historical accounting, with no new refund API. Historical adjustments still affect net collections. Members may read only their own fee records and receipts; staff may record fees, owner alone sees aggregate finance dashboard. Existing installment and due tracking retained. No schema change or new migration required. Fee correction workflow remains pending; existing records are immutable via API. Runtime tests and deployment remain unverified. GitHub synchronization deferred.

## v0.9.9 — deployment preparation
Added staging-only restore, backup catalog/checksum validation, maintenance-only field key rotation and stricter production settings. See DEPLOYMENT.md. No schema changes; prior migrations retained. Runtime verification, fee corrections and MFA recovery codes remain pending.

## v1.0.0-rc.1
Release gate checklist added in RELEASE-GATES.md; verification script now includes browser tests and requires explicit isolated test environment confirmation. No schema changes. Manual fee recording only; no payment processing or refund API. Runtime approval remains pending.

## v1.0.0-rc.2 — Operational fixes
- Stale visits close at their original check-in (unknown departure, zero duration, audited); same-day duplicates remain blocked.
- Owner approves individual plans; approval is not a writable form field.
- Owner creates member, trainer and reception accounts; staff MFA enrollment still requires trusted terminal.
- Login throttle uses IP + username (15/5 min) and IP ceiling (300/5 min). Trust X-Gym-Client-IP only behind isolated bundled Nginx, which overwrites it.
- Edit forms cover ordinary scalar fields, not foreign-key reassignment or financial history. Related labels are read-only.
- Cancelled invoices have zero outstanding; expiry and due reminders revalidated at send time.
- Five regression methods added; runtime unverified because Django is absent. Python and JSX syntax checks passed. No new migration. No GitHub push.

### v1.0.0-rc.3 — Approval and invoice integrity
- Item creation and updates invalidate approved plans atomically under the same parent lock used for approval; member plan/item/completion reads hide drafts. Item deletion remains disabled. Exercise catalog edits are disabled via API/UI; create a replacement exercise instead. Existing approval state is not retrospectively reset.
- Invoice options include member, unique invoice ID, plan, total, outstanding balance and due date. Paid/cancelled invoices are excluded from fee selection; unavailable invoice lookup disables submission. Cancelled memberships reject new fee records. Historical records remain intact.
- No migration. Manual fee recording only; no payment processing or refunds. Regression tests written; runtime verification pending. GitHub unchanged.
