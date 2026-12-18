#!/usr/bin/env bash
# Manual follow-up. Run from the repository root with the completed geometry study,
# an empty scratch directory and absolute paths to both clean release executables.
set -euo pipefail
s=$(realpath "$1")
t=$(realpath "$2")
p="$PWD/docs/work-packages/20261218_channel_geometry"
q="$PWD/docs/work-packages/20261218_channel_routing_minimum"
cp "$3" "$t/parent"
cp "$4" "$t/candidate"
(cd "$s" && sha256sum --quiet -c "$p/cases.sha256")
ln -s "$s/base" "$t/base"
mkdir "$t"/{hills,probe}
cp -r "$s/base/runs" "$t/hills/"
(cd "$t/hills" && "$t/candidate" hillslopes output runs/p[0-9]*.run.toml)
diff -qr "$s/base/output" "$t/hills/output"
git archive HEAD src Cargo.toml Cargo.lock third_party examples | tar x -C "$t/probe"
(cd "$t/probe"
 patch -p1 < "$p/observer.patch"
 cargo build --release --locked --bin wepp-forest-rs)
probe="$t/probe/target/release/wepp-forest-rs"
for name in noop precision; do
    cp "$s/$name.slp" "$t/parent-$name.slp"
    cp "$s/$name.slp" "$t/$name.slp"
    bash "$p/replay.sh" "$t" "parent-$name" "$t/parent"
    diff -qr "$s/$name/reports" "$t/parent-$name/reports"
    bash "$p/replay.sh" "$t" "$name" "$t/candidate"
done
diff -qr "$t"/{parent-noop,noop}/reports
cp "$t/noop.slp" "$t/archived.slp"
cp "$t/precision.slp" "$t/measured.slp"
bash "$p/replay.sh" "$t" archived "$probe"
bash "$p/replay.sh" "$t" measured "$probe"
diff -qr "$t"/{noop,archived}/reports
diff -qr "$t"/{precision,measured}/reports
cmp "$s/noop/reach.bin" "$t/archived/reach.bin"
ln -s "$s/audit.csv" "$t/audit.csv"
ln -s "$s/precision" "$t/before"
ln -s "$t/measured" "$t/minimum"
ln -s "$t/archived" "$t/original"
PYTHONPATH="$p" python -B "$q/compare.py" "$s" "$t"
if grep -q "[^[:space:]]" "$t/offpath.csv"; then echo "Unexpected off-path change" >&2; exit 1; fi
for name in parent-precision precision; do
    bin=candidate
    if [[ $name == parent-* ]]; then bin=parent; fi
    (mkdir "$t/wave-$name"
     cd "$t/wave-$name"
     cp -r "../$name/runs" .
     ln -s ../base/output output
     sed -i 's/format = "text"/format = "parquet"/' runs/pw0.run.toml
     echo 'steps = "steps.csv"' >> runs/pw0.run.toml
     "$t/$bin" watershed runs/pw0.run.toml reports --threads 6)
done
python -B "$p/waves.py" "$t" parent-precision precision
(cd "$s/base/output" && sha256sum --quiet -c ../passes)
