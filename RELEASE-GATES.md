# v1.0.0-rc.1 release gates

Status: NOT production approved. Record date, commit, environment and evidence for each gate.

| Gate | Status |
|---|---|
| Django checks, migration drift and regression suite | Pending |
| PostgreSQL fresh install and upgrade from v0.9.9 | Pending |
| React production build and four-role browser smoke tests | Pending |
| Concurrent manual fee records and attendance | Pending |
| MFA enrollment, replay rejection and administrator recovery | Pending |
| Encryption rotation and staging backup restoration | Pending |
| Trusted HTTPS ingress, Redis and deployment smoke test | Pending |
| Mobile UI, accessibility and authorization review | Pending |
| No online payment or refund API | Requires runtime verification |

Use synthetic data in an isolated database. Install dependencies, configure test environment, migrate, seed demo accounts and install Playwright Chromium as in CI. Run `RELEASE_TEST_ISOLATED=1 scripts/verify-release.sh` with DEBUG=1 and DEMO_PASSWORD exported. Never run against production. CI must pass on the exact release commit. Manual gates require independent evidence; a green CI run alone is insufficient. Pending features: audited fee corrections, self-service MFA recovery codes, automatic backup scheduling. No new migration in this candidate.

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
