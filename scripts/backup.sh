#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p backups
file=$(mktemp backups/gym-XXXXXXXX.dump)
trap 'rm -f "$file"' EXIT
docker compose -f compose.release.yml exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$file"
docker compose -f compose.release.yml exec -T db pg_restore --list < "$file" >/dev/null
trap - EXIT
sha256sum "$file" > "$file.sha256"
echo "$file"
