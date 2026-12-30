#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# == 2 && -f "$1" && "$2" =~ ^gym_restore_[a-z0-9_]+$ ]] || { echo 'Usage: restore-staging.sh DUMP gym_restore_NAME' >&2; exit 2; }
# createdb fails if target already exists; never overwrite live data.
docker compose -f compose.release.yml exec -T db sh -c 'test "$1" != "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$1"' sh "$2"
docker compose -f compose.release.yml exec -T db sh -c 'pg_restore --exit-on-error --single-transaction --no-owner -U "$POSTGRES_USER" -d "$1"' sh "$2" < "$1"
echo "Restored staging database: $2"
