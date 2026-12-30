# Project status — 0.1.0-alpha
Implemented in source (not runtime verified): session login/logout, role-filtered APIs, branch/member/plan CRUD subset, subscription overlap guard and automatic invoice, partial manual payments with unique reference, attendance check-in/out, leads, expenses, basic progress/training, responsive record UI.

Pending: staff provisioning UI, granular permissions, trainer/member write flows, freeze/cancel/renew actions, installment schedules, refunds/reversals, receipt export, dashboard and reports, health/consent/private photos, notifications, diet/workout structured logs, import/export, MFA/reset/rate limits, audit coverage, production deployment and security review. No PWA service worker yet. Frontend currently uses numeric foreign keys and no edit UI. No full multi-branch isolation. Payment duplicate reference rejects rather than replaying success. No actual gym policies confirmed.

Verification: Python syntax compilation only; Django/npm runtime and PostgreSQL migration tests not run because dependencies unavailable. CI supplied for future execution.

## 0.2.0-alpha update
Added freeze and cancellation API actions, frozen attendance blocking, owner/front desk dashboard API and tabular frontend view, front desk member creation/edit API with protected account links, lifecycle tests. Freeze/cancel UI, renewal automation, refunds, installments, payment idempotent replay and remaining production work still pending. Runtime verification unavailable; syntax checks only. Single-branch assumption remains.

## v0.3.0 — 2026-12-30
Added staff-confirmed renewals, unpaid invoice splitting, manual owner refunds, net collections, text receipts, CSV finance export and frontend action controls/search. Pending: runtime verification, renewal/refund replay protection, cross-invoice concurrent UUID collision handling, richer forms, member selection, tax receipts, notifications and security review.

## v0.4.0 — Training iteration
Added exercise library, weekly assigned items, per-set completion, member health consent history and scoped training/progress writes. Pending reusable templates, assignment history, charts, private photos, member-specific navigation, notifications and production security. Runtime unverified.

## v0.5.0 — Operations
Added lead conversion, positive expense validation, email consent history, reminder queue and SMTP worker, frontend lead action and consent forms. Pending WhatsApp, recurring expenses, richer reporting, verified email ownership, scheduler deployment, birthday data, runtime tests. SMTP acceptance is not proof of delivery; crash after send can duplicate. No production use yet.

## v0.6.0 — Frontend refinement
Responsive metric cards, monthly cash comparison, relation selectors, member summary, theme toggle and loading states. Existing migrations 0001–0005 unchanged. Basic dialogs and role-specific trainer/member landing pages remain; no historical chart API added. JSX syntax checked; runtime/build not verified. GitHub unchanged.

## v0.7.0 — Security hardening
Security hardening implemented but runtime unverified. Pending: shared rate-limit cache, MFA, QR attendance, health encryption/retention, complete permission audit, restore drill and frontend integration tests. Do not deploy real data yet.

## v0.8.0
Added scoped trainer/member workspaces, signed 60-second single-use attendance text passes, reception redemption, member CSV export and member weight trend. No schema change; existing migrations preserved. QR rendering/scanning, templates, assignment history, recurring expenses, birthday reminders and printable receipts remain pending. Runtime verification required. GitHub deferred.

## v0.9.0 — release preparation
Added container smoke-test stack, demo seed, verification script and acceptance checklist. Runtime dependencies and Docker unavailable here; all runtime gates remain open. Outstanding V1 gaps listed in RELEASE.md.

## v0.9.1 — 2026-12-30

Implemented refund replay handling, plan validation and printable receipts. Remaining QR, templates, assignment history, recurring expenses, birthday reminders, WhatsApp, MFA and health protection are open. Runtime verification remains blocked.

## v0.9.2 — QR and trainer assignment
QR and assignment source implemented; camera/browser, database and authorization runtime verification pending.

## v0.9.3 — Training templates
Owner-approved reusable workout/diet templates with weekly text schedule (1–100 items), scoped bulk assignment (1–50 members), independent unapproved plan copies, audit records. Migration 0007 adds TrainingTemplate; prior migrations preserved. Editing a template resets approval. Structured nutrition macros, UI editing of individual plans and qualified diet review remain pending. Runtime tests require Django and frontend dependencies; do not deploy as production-ready. GitHub unchanged.

## v0.9.4 — Recurring expenses and birthday reminders
Added owner-only recurring expense API and creation form, monthly occurrence uniqueness, optional birthday field, separate birthday reminder opt-in (default off), and send-time consent check. Run `python manage.py recurring_expenses` daily from backend; only current month is generated, with short months clamped to their last day. Generated expenses are treated as recorded outflows; enable only for expenses actually paid on schedule. No historical backfill, no automatic scheduler, no WhatsApp integration. Birthday reminders use exact calendar dates (Feb 29 only in leap years). Existing email reminders retained. Migration 0008 adds two models and two fields; previous migrations unchanged. Runtime tests and frontend build remain unverified. GitHub unchanged.


## v0.9.5: Staff TOTP login with replay counter and operator-assisted enrollment; enrollment revokes existing database sessions. Fernet encryption for HealthConsent conditions, injuries and allergies and MFA secrets. Production requires FIELD_ENCRYPTION_KEYS and REDIS_URL; set REQUIRE_STAFF_MFA=1 explicitly (development example is 0). Generate key with python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" and store securely outside repository. First key encrypts; subsequent keys decrypt older records; rotation/re-encryption procedure still pending. Run migrate with stable keys, then python manage.py enroll_mfa USERNAME on a trusted private terminal; wait for next code before login. No self-service recovery codes; operator replacement only. Migration 0009 is intentionally irreversible; restore pre-migration backup for rollback. Existing backups may contain plaintext. Other health-related fields, logs, database backups and concurrent session revocation are not comprehensively protected. Django runtime and Redis tests pending. Production Redis must be provisioned separately. GitHub unchanged.


## v0.9.6 — QA

v0.9.6 QA candidate: runtime release gates remain blocked; no production approval.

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
