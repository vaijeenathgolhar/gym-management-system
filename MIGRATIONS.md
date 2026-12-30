# Migration history
- gym/0001_initial.py: initial branch, member, plan, subscription, invoice, payment, visit, lead, expense, progress, training and audit tables. Auth dependency uses Django swappable user model.
- Hand-authored from model declarations; not executed in this environment. Run `python manage.py makemigrations --check --dry-run` and `python manage.py migrate` against a fresh database before use.
- Never rewrite applied migrations. Back up and test restore before schema changes. Reversing initial migration destroys tables; only use on disposable databases.

## 0002_freeze
Adds Freeze table and valid date constraint. Apply with `python manage.py migrate`. Back up first. Reversing drops freeze history and does not undo extended subscription dates; reconcile dates manually before rollback or restore a consistent backup. Not executed in this environment.

## v0.3.0 — 2026-12-30
0003_refund adds Refund with unique UUID and protected payment/actor references. Run migrate after backup; reversing deletes refund history, so do not reverse on live data without a verified backup and reconciliation. 0001 and 0002 unchanged. Migration execution not verified.

## v0.4.0 — Training iteration
0004_training_details adds Exercise, TrainingItem, Completion and HealthConsent. Prior migrations unchanged. Back up before migrate; reversing to 0003 deletes new training detail and consent data. Runtime migration validation pending.

## v0.5.0 — Operations
0005_operations adds nullable lead conversion link and notification/consent tables. Prior migrations unchanged. Back up before migrate; reversing 0005 deletes queue and consent history and conversion links, so prefer forward repair. Not executed here.

## v0.6.0 — Frontend refinement
Responsive metric cards, monthly cash comparison, relation selectors, member summary, theme toggle and loading states. Existing migrations 0001–0005 unchanged. Basic dialogs and role-specific trainer/member landing pages remain; no historical chart API added. JSX syntax checked; runtime/build not verified. GitHub unchanged.

## v0.7.0 — Security hardening
No new migration. 0001–0005 unchanged. Backup and restore must be tested before deployment.

## v0.8.0
Added scoped trainer/member workspaces, signed 60-second single-use attendance text passes, reception redemption, member CSV export and member weight trend. No schema change; existing migrations preserved. QR rendering/scanning, templates, assignment history, recurring expenses, birthday reminders and printable receipts remain pending. Runtime verification required. GitHub deferred.

## v0.9.0 — release preparation
No schema change. Migrations 0001–0005 preserved. Verify fresh and upgrade paths before release.

## v0.9.1 — 2026-12-30

No schema changes; migrations 0001–0005 preserved.

## v0.9.2 — QR and trainer assignment
0006_trainer_assignment adds history and seeds current assignments. Back up before migrate; reversing to 0005 drops history but retains current Member.trainer.

## v0.9.3 — Training templates
Owner-approved reusable workout/diet templates with weekly text schedule (1–100 items), scoped bulk assignment (1–50 members), independent unapproved plan copies, audit records. Migration 0007 adds TrainingTemplate; prior migrations preserved. Editing a template resets approval. Structured nutrition macros, UI editing of individual plans and qualified diet review remain pending. Runtime tests require Django and frontend dependencies; do not deploy as production-ready. GitHub unchanged.

## v0.9.4 — Recurring expenses and birthday reminders
Added owner-only recurring expense API and creation form, monthly occurrence uniqueness, optional birthday field, separate birthday reminder opt-in (default off), and send-time consent check. Run `python manage.py recurring_expenses` daily from backend; only current month is generated, with short months clamped to their last day. Generated expenses are treated as recorded outflows; enable only for expenses actually paid on schedule. No historical backfill, no automatic scheduler, no WhatsApp integration. Birthday reminders use exact calendar dates (Feb 29 only in leap years). Existing email reminders retained. Migration 0008 adds two models and two fields; previous migrations unchanged. Runtime tests and frontend build remain unverified. GitHub unchanged.


## v0.9.5: Staff TOTP login with replay counter and operator-assisted enrollment; enrollment revokes existing database sessions. Fernet encryption for HealthConsent conditions, injuries and allergies and MFA secrets. Production requires FIELD_ENCRYPTION_KEYS and REDIS_URL; set REQUIRE_STAFF_MFA=1 explicitly (development example is 0). Generate key with python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" and store securely outside repository. First key encrypts; subsequent keys decrypt older records; rotation/re-encryption procedure still pending. Run migrate with stable keys, then python manage.py enroll_mfa USERNAME on a trusted private terminal; wait for next code before login. No self-service recovery codes; operator replacement only. Migration 0009 is intentionally irreversible; restore pre-migration backup for rollback. Existing backups may contain plaintext. Other health-related fields, logs, database backups and concurrent session revocation are not comprehensively protected. Django runtime and Redis tests pending. Production Redis must be provisioned separately. GitHub unchanged.


## v0.9.6 — QA

v0.9.6: no schema changes; all nine existing migration files compared byte-for-byte with v0.9.5.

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
