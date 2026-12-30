#!/usr/bin/env bash
# Run only against a disposable, migrated test environment with demo accounts.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ ${DEBUG:-} == 1 ]] || { echo 'Use DEBUG=1 in an isolated test environment' >&2; exit 1; }
[[ ${RELEASE_TEST_ISOLATED:-} == 1 ]] || { echo 'Confirm isolated database with RELEASE_TEST_ISOLATED=1' >&2; exit 1; }
(cd backend; python manage.py check; python manage.py makemigrations --check --dry-run; python manage.py migrate --check; python manage.py test --noinput)
(cd frontend; npm run build; npm run test:e2e)
echo 'Automated checks passed; manual release gates still required.'
