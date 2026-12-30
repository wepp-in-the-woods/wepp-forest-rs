#!/bin/bash
# Private stopped R7 cluster copy. No TCP listener on PostgreSQL.
set -eu
export PGHOST="$U" PGPORT=55389 PGDATABASE=postgres
pg_ctl -D "$U/pg" -l "$U/pg.log" -o "-k $U -p $PGPORT -c listen_addresses=''" start
DATABASE_URL="host=$U port=$PGPORT user=soil_serve dbname=postgres" \
  LISTEN_ADDR=127.0.0.1:45829 CODE_REVISION=$(git -C "$A" rev-parse HEAD) \
  "$A/target/release/soil-data-access" >"$U/service.log" 2>&1 &
server=$!
trap 'kill "$server" || true; pg_ctl -D "$U/pg" stop -m fast' EXIT
for _ in {1..50}; do
  kill -0 "$server"
  if curl -fsS http://127.0.0.1:45829/v2/metadata >/dev/null 2>&1; then break; fi
  sleep .2
done
"$PY" -B "$(dirname "$0")/survey_check.py" "$U" "$DB" "$Wp/$S/evidence.py"
