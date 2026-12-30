# v0.9.9 deployment and recovery runbook

Not production approved. Use a disposable environment first. Set DEBUG=0, random secret (50+ characters), strong DB password, explicit ALLOWED_HOSTS, HTTPS CSRF_TRUSTED_ORIGINS, valid FIELD_ENCRYPTION_KEYS, REDIS_URL and REQUIRE_STAFF_MFA=1. Provision Redis privately. Configure a trusted TLS ingress; ensure forwarded scheme cannot be spoofed and reaches Django (bundled nginx currently forwards its own scheme, so TLS proxy topology needs validation). Do not expose backend directly.

Build images, start database, run `docker compose -f compose.release.yml run --rm backend python manage.py migrate`, enroll staff MFA using trusted terminal, then start services. Run CI and browser tests before real data. No automatic scheduler is configured; arrange reminders and recurring expenses separately.

## Backup and recovery
Run `scripts/backup.sh` from a trusted host. It creates a restricted local PostgreSQL custom dump, validates its catalog and writes a SHA256 checksum. Store encrypted offsite copies and encryption keys separately; dumps may contain personal data. Schedule externally. Check checksum before restoring. `scripts/restore-staging.sh backups/FILE.dump gym_restore_drill` creates a fresh staging database and restores atomically; never targets the configured live database. A failed restore can leave an empty staging database. Test application against staging in isolation with email disabled. Production cutover is manual after verification. Retain old keys for old backups.

## Key rotation
Stop all writers, back up DB and keys, prepend a new Fernet key to FIELD_ENCRYPTION_KEYS while retaining old keys, run `python manage.py rotate_field_keys --confirm-maintenance` with the new configuration, verify data and MFA, then restart. Keep old keys securely for backup recovery. Command is transactional but untested against PostgreSQL. Large datasets may require a maintenance window.

## Release gates
Django tests, migration checks, frontend build, browser tests, concurrent fee recording, MFA and rotation, restore drill, HTTPS ingress and security review must pass. Manual fees only; no payment processing or refunds. Audited fee corrections and self-service MFA recovery remain pending.

## v1.0.0-rc.1
Release gate checklist added in RELEASE-GATES.md; verification script now includes browser tests and requires explicit isolated test environment confirmation. No schema changes. Manual fee recording only; no payment processing or refund API. Runtime approval remains pending.
