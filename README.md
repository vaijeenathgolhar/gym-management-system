# Gym Management System — development foundation

Not production ready. Python 3.12+, Node 22+, Docker and PostgreSQL required.

1. Copy `.env.example` to `.env`, replace secrets, then `docker compose up -d`.
2. In a Bash shell run `set -a; source .env; set +a`.
3. `cd backend; python -m venv .venv; source .venv/bin/activate; pip install -r requirements.txt`.
4. `python manage.py migrate; python manage.py createsuperuser; python manage.py runserver`.
5. In another terminal `cd frontend; npm install; npm run dev`. Open the Vite URL and sign in with the superuser username/password.
6. Create a branch record, member and plan, then a subscription (automatically creates invoice), payment and visit. Foreign keys currently use numeric IDs from record tables.

Local development only. Do not expose DEBUG or Vite publicly. Staff groups and account links currently require Django shell provisioning. See PROJECT.md for gaps. No real member data in Git.

### 0.2 upgrade
Run `python manage.py migrate` and `python manage.py test` before use. Staff dashboard is available in navigation. Freeze/cancel actions currently API-only: POST `/api/subscriptions/{id}/freeze/` with start, end, reason; POST `/api/subscriptions/{id}/cancel/` (owner). Cancellation leaves billing unchanged. See MIGRATIONS.md before rollback.

## v0.3.0 — 2026-12-30
After upgrading, run python manage.py migrate and python manage.py test from backend with configured PostgreSQL. Subscription actions support renew, freeze, cancel and installments; payments support refund and receipt. Finance CSV is owner-only. Refunds record externally completed refunds, not actual transfers. Do not use for live financial records before runtime testing.

## v0.4.0 — Training iteration
Run python manage.py migrate and python manage.py test after installing dependencies. New API resources: exercises, training-items, completions, health-consents. Training item day is 1–7; completion references an approved item. Health data is sensitive; do not use real records until security review.

## v0.5.0 — Operations
Run `python manage.py reminders` daily to enqueue; `python manage.py reminders --send` periodically with SMTP environment variables EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, DEFAULT_FROM_EMAIL. Configure one scheduler/worker; do not enable real email until consent and address verification reviewed. WhatsApp not implemented. Status sent means SMTP accepted, not confirmed delivery.

## v0.6.0 — Frontend refinement
Responsive metric cards, monthly cash comparison, relation selectors, member summary, theme toggle and loading states. Existing migrations 0001–0005 unchanged. Basic dialogs and role-specific trainer/member landing pages remain; no historical chart API added. JSX syntax checked; runtime/build not verified. GitHub unchanged.

## v0.7.0 — Security hardening
Run `bash scripts/backup.sh` with the Compose database running. Restore only to an isolated test database using `pg_restore --exit-on-error --no-owner -U gym -d gym_restore backup.dump` after creating that database and supplying credentials securely. Never overwrite production during a drill. Encrypt backups and store off-host. Production requires TLS, shared throttling cache, strong secrets and verified permissions. Local development uses DEBUG=1.

## v0.8.0
Added scoped trainer/member workspaces, signed 60-second single-use attendance text passes, reception redemption, member CSV export and member weight trend. No schema change; existing migrations preserved. QR rendering/scanning, templates, assignment history, recurring expenses, birthday reminders and printable receipts remain pending. Runtime verification required. GitHub deferred.

## v0.9.0 — release preparation
See RELEASE.md for local container smoke test, rollback and release gates. Run bash scripts/verify-release.sh after dependencies and migrations are installed. Not production ready.

## v0.9.1 — 2026-12-30

Use Print receipt in Payments to open a printable HTML receipt. Retry a refund using its original UUID and identical payload.

## v0.9.2 — QR and trainer assignment
Install updated npm dependencies and run python manage.py migrate. Owner: Members > Trainer assignments. Member: generate pass; reception: Visits > Scan QR or paste.

## v0.9.3 — Training templates
Owner-approved reusable workout/diet templates with weekly text schedule (1–100 items), scoped bulk assignment (1–50 members), independent unapproved plan copies, audit records. Migration 0007 adds TrainingTemplate; prior migrations preserved. Editing a template resets approval. Structured nutrition macros, UI editing of individual plans and qualified diet review remain pending. Runtime tests require Django and frontend dependencies; do not deploy as production-ready. GitHub unchanged.

## v0.9.4 — Recurring expenses and birthday reminders
Added owner-only recurring expense API and creation form, monthly occurrence uniqueness, optional birthday field, separate birthday reminder opt-in (default off), and send-time consent check. Run `python manage.py recurring_expenses` daily from backend; only current month is generated, with short months clamped to their last day. Generated expenses are treated as recorded outflows; enable only for expenses actually paid on schedule. No historical backfill, no automatic scheduler, no WhatsApp integration. Birthday reminders use exact calendar dates (Feb 29 only in leap years). Existing email reminders retained. Migration 0008 adds two models and two fields; previous migrations unchanged. Runtime tests and frontend build remain unverified. GitHub unchanged.


## v0.9.5: Staff TOTP login with replay counter and operator-assisted enrollment; enrollment revokes existing database sessions. Fernet encryption for HealthConsent conditions, injuries and allergies and MFA secrets. Production requires FIELD_ENCRYPTION_KEYS and REDIS_URL; set REQUIRE_STAFF_MFA=1 explicitly (development example is 0). Generate key with python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" and store securely outside repository. First key encrypts; subsequent keys decrypt older records; rotation/re-encryption procedure still pending. Run migrate with stable keys, then python manage.py enroll_mfa USERNAME on a trusted private terminal; wait for next code before login. No self-service recovery codes; operator replacement only. Migration 0009 is intentionally irreversible; restore pre-migration backup for rollback. Existing backups may contain plaintext. Other health-related fields, logs, database backups and concurrent session revocation are not comprehensively protected. Django runtime and Redis tests pending. Production Redis must be provisioned separately. GitHub unchanged.


## v0.9.6 — QA

v0.9.6: run scripts/verify-release.sh after installing dependencies and applying migrations. Set a stable FIELD_ENCRYPTION_KEYS value for tests; never use CI keys in production.

## v0.9.7 — browser release gate
Added Playwright smoke tests for four demo roles and anonymous access, CI browser execution and failure traces. Tests use synthetic accounts on an isolated development database; MFA is not exercised by these browser tests. No schema changes. Runtime execution remains blocked locally by missing Django/npm dependencies and Docker. GitHub synchronization deferred.

Browser smoke tests (isolated empty development database only): configure backend environment, set DEBUG=1 and DEMO_PASSWORD (at least 12 characters), migrate and run `python manage.py seed_demo` from backend. From frontend run `npm install`, `npx playwright install chromium`, and `npm run test:e2e`. The test runner starts both local servers. Do not use production data or credentials.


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
