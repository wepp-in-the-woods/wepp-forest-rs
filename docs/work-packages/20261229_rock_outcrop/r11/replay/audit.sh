set -euo pipefail
cd "$(dirname "$0")/.."
for n in engine worker web browse; do
    docker exec r11-private-$n python -B /ops/identity.py >"$1-$n.json"
    cmp "$1-$n.json" "$1-engine.json"
    docker inspect r11-private-$n --format '{{.Image}}' >"$1-$n.image"
    cmp "$1-$n.image" "$1-engine.image"
done
