#!/usr/bin/env bash
# Reuse the original controls and GW6 matched passes, changing only the watershed contract.
set -euo pipefail
d=$(realpath "${1:?empty benchmark directory}")
gw0=$(realpath "${2:?GW0 frozen directory}")
gw6=$(realpath "${3:?GW6 prepared benchmark directory}")
p=docs/work-packages/20261228_groundwater
echo "56d7979f8546c42976868e2df1cb5c4f2998ca6e9c92421ad0595c8259837180  $gw0/baseline" | sha256sum -c -
cp target/release/wepp-forest-rs "$d/candidate"
ln -s "$gw0/baseline" "$d/baseline"
for key in paired output; do ln -s "$gw6/$key" "$d/$key"; done
mkdir "$d/runs"
for src in "$gw6"/runs/*; do
    case ${src##*/} in
        scale.toml|scale.channel.toml) continue ;;
    esac
    ln -s "$src" "$d/runs/"
done
sed 's/channel-groundwater-v1/channel-groundwater-v2/' "$gw6/runs/scale.channel.toml" > "$d/runs/scale.channel.toml"
PYTHONPATH="$p/gw7a" .venv/bin/python -B - "$gw6" "$d" <<'PY'
from pathlib import Path
from replay import migrate
import sys
source, target = (Path(x)/"runs/scale.toml" for x in sys.argv[1:])
target.write_text(migrate(source.read_text()))
PY
.venv/bin/python -B "$p/gw6/bench.py" "$d" "$gw0"
