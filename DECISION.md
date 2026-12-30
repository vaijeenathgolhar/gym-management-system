# Decision log
- ADR-001: React/Vite/Tailwind + Django REST + PostgreSQL; retain agreed modular monolith.
- ADR-002: Same-origin session cookies and CSRF rather than browser-stored tokens.
- ADR-003: Single branch operation; branch entity retained for future expansion. Not tenant isolated.
- ADR-004: Manual payments; lock invoice and member rows to serialize payment and subscription writes. No online gateway.
- ADR-005: Deliver local source ZIP after GitHub write 403. Dependency installation blocked by network; no runtime verification claimed.
- ADR-006: Owner-only writes for training, progress and member profiles until safe delegated write rules are implemented. This is a temporary scope reduction, not an approved product policy.

## 0.2 — Freeze and reporting
Freeze dates inclusive; reject overlap and extensions conflicting with future subscriptions rather than silently moving them. Lock member before subscription for consistent write ordering. Cancellation owner-only, does not void invoices or refund payments. Dashboard cash surplus is not accounting profit. Front desk may edit member details but not account/trainer links. These are provisional policies, not owner-confirmed.

## v0.3.0 — 2026-12-30
Use existing Invoice rows for installments, splitting only before any payment. Refunds are append-only records; they reopen the outstanding balance, not automatically cancel debt. Renewals are manual and append after the latest noncancelled subscription. Text receipts and CSV are interim formats. No automatic money transfer.

## v0.4.0 — Training iteration
Trainer approval is permitted for assigned members provisionally; qualification verification remains pending. Health consent is append-only and visible only to owner and the member; trainer access to health details is deferred. Diet items use descriptions with optional exercise field; richer nutrition schema deferred.

## v0.5.0 — Operations
Use PostgreSQL queue and single scheduled worker rather than Celery. Latest consent governs dispatch; email ownership verification remains required before production. SMTP retries are bounded at five; exactly-once external delivery is not guaranteed. Lead conversion creates member only, not a paid subscription. No automatic linking to existing phone records.

## v0.6.0 — Frontend refinement
Responsive metric cards, monthly cash comparison, relation selectors, member summary, theme toggle and loading states. Existing migrations 0001–0005 unchanged. Basic dialogs and role-specific trainer/member landing pages remain; no historical chart API added. JSX syntax checked; runtime/build not verified. GitHub unchanged.

## v0.7.0 — Security hardening
Use local cache throttles as a development baseline only; production requires shared cache and trusted ingress. Limit login attempts per source IP, not forwarded headers. HTTPS redirect enabled by default outside DEBUG. No schema changes in this iteration.

## v0.8.0
Added scoped trainer/member workspaces, signed 60-second single-use attendance text passes, reception redemption, member CSV export and member weight trend. No schema change; existing migrations preserved. QR rendering/scanning, templates, assignment history, recurring expenses, birthday reminders and printable receipts remain pending. Runtime verification required. GitHub deferred.

## v0.9.0 — release preparation
Use single-worker Gunicorn and same-origin Nginx for local container smoke testing; shared rate limiting and TLS ingress remain release gates. Demo seed is restricted to DEBUG and an empty database. Attendance passes include random nonce.

## v0.9.1 — 2026-12-30

Refund retries with the same UUID and identical payload return the original record; conflicts are rejected. Plan duration is limited to 1–3650 days. Printable receipts use browser printing, not server PDF generation.

## v0.9.2 — QR and trainer assignment
QR is generated locally; scanner requires HTTPS or localhost. Owner alone changes assignments; existing assignment start dates are unknown and migration records baseline time.

## v0.9.3 — Training templates
Owner-approved reusable workout/diet templates with weekly text schedule (1–100 items), scoped bulk assignment (1–50 members), independent unapproved plan copies, audit records. Migration 0007 adds TrainingTemplate; prior migrations preserved. Editing a template resets approval. Structured nutrition macros, UI editing of individual plans and qualified diet review remain pending. Runtime tests require Django and frontend dependencies; do not deploy as production-ready. GitHub unchanged.

## v0.9.4 — Recurring expenses and birthday reminders
Added owner-only recurring expense API and creation form, monthly occurrence uniqueness, optional birthday field, separate birthday reminder opt-in (default off), and send-time consent check. Run `python manage.py recurring_expenses` daily from backend; only current month is generated, with short months clamped to their last day. Generated expenses are treated as recorded outflows; enable only for expenses actually paid on schedule. No historical backfill, no automatic scheduler, no WhatsApp integration. Birthday reminders use exact calendar dates (Feb 29 only in leap years). Existing email reminders retained. Migration 0008 adds two models and two fields; previous migrations unchanged. Runtime tests and frontend build remain unverified. GitHub unchanged.


## v0.9.5: Staff TOTP login with replay counter and operator-assisted enrollment; enrollment revokes existing database sessions. Fernet encryption for HealthConsent conditions, injuries and allergies and MFA secrets. Production requires FIELD_ENCRYPTION_KEYS and REDIS_URL; set REQUIRE_STAFF_MFA=1 explicitly (development example is 0). Generate key with python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" and store securely outside repository. First key encrypts; subsequent keys decrypt older records; rotation/re-encryption procedure still pending. Run migrate with stable keys, then python manage.py enroll_mfa USERNAME on a trusted private terminal; wait for next code before login. No self-service recovery codes; operator replacement only. Migration 0009 is intentionally irreversible; restore pre-migration backup for rollback. Existing backups may contain plaintext. Other health-related fields, logs, database backups and concurrent session revocation are not comprehensively protected. Django runtime and Redis tests pending. Production Redis must be provisioned separately. GitHub unchanged.


## v0.9.6 — QA

Reject roleless login; validate attendance token type and length before signature parsing. CI uses a synthetic encryption key only.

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
