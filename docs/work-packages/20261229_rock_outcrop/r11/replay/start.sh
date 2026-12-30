source "$(dirname "$0")/runtime.sh"
umask 077
mkdir -p "$l/state" "$l/wc1/runs"
test ! -e "$l/state/network"
python3 - "$l/state/env" <<'PY'
import sys,secrets
from pathlib import Path
p=Path(sys.argv[1])
p.write_text(''.join(key+'='+secrets.token_hex(32)+'\n' for key in ['SECRET_KEY','SECURITY_PASSWORD_SALT','WEPP_AUTH_JWT_SECRET'])+"""ASSET_VERSION=r11
SQLALCHEMY_DATABASE_URI=postgresql://postgres@127.0.0.1:5432/postgres
POSTGRES_HOST=127.0.0.1
REDIS_HOST=127.0.0.1
REDIS_URL=redis://127.0.0.1:6379/0
WEPPPY_PROJECT_CONFIG_READER_ENABLED=true
WEPPPY_PROJECT_CONFIG_BUILDER_WRITER_ENABLED=true
PYTHONPATH=/ops:/workdir/wepppy:/workdir/wepppyo3/release/linux/py312:/workdir/peridot:/workdir/weppcloud-wbt
""")
PY
docker run --network none --pull never --rm -d --tmpfs /data redis:latest redis-server --save "" --appendonly no > "$l/state/network"
docker run --network "container:$(cat "$l/state/network")" --pull never -d --rm --tmpfs /var/lib/postgresql/data -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16 >"$l/state/pg"
openssl req -new -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=localhost' \
    -addext 'subjectAltName=IP:127.0.0.1' -out "$l/state/web.pem" -keyout "$l/state/web.key"
for i in {1..60}; do
    if docker exec "$(cat "$l/state/pg")" pg_isready -h 127.0.0.1 -U postgres; then break; fi
    sleep 1
done
run_r11 /ops/users.py
