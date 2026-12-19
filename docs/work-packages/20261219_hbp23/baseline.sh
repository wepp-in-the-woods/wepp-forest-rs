#!/usr/bin/env bash
# From the Rust root. Supply a release executable built from 8c456a2.
set -euo pipefail
bin=${1:-target/release/wepp-forest-rs}
pkg=$(dirname "$0")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
reader=3a8cd83dad2941ed29f6b175832a7bbd2c74e8be
consumer=f08d09da61199510fd394714399fe89d61f6df9d
stage="$work/release/linux/py312"
echo "wepppyo3 $reader, WEPPpy $consumer"
git -C ../wepppy archive "$consumer" 'wepppy/*.py' | tar -x -C "$work"
control=wepp_interchange/tests/fixtures/hourly-reporting/interval.hbp
git -C ../wepppyo3 archive "$reader" release/linux/py312/wepppyo3/__init__.py \
    release/linux/py312/wepppyo3/wepp_interchange "$control" | tar -x -C "$work"
git archive 8c456a2 examples/run-files examples/delicate-game | tar -x -C "$work"
deck="$work/examples/run-files"
sed '/^\[inputs\]/a pollutants = "pollutants.toml"' "$deck/p1.run.toml" > "$deck/panel.toml"
unset WEPP_WQ_CONFIG WEPP_WQ_BUDGET_FILE
"$bin" write-pass "$deck/panel.toml" 1 > "$work/H1.hbp"
# An unsupported-minor error alone cannot identify the prototype.
(cd "$work" && sha256sum -c <<'SHA'
6c12fb0679f34551933e45ef4fcc94258deaad5f2da725f652f6feb7c3e7f023  release/linux/py312/wepppyo3/wepp_interchange/wepp_interchange_rust.so
c0b28f115be3b14032192b0c7d193f38ffa92b3d4602b40986c2f301417f3a0d  H1.hbp
e7d05ffa81a1f533331b18e422c7a86a087e9aa77677e0f53cc59df7a9730d6e  wepp_interchange/tests/fixtures/hourly-reporting/interval.hbp
SHA
)
py=../wepppy/.venv/bin/python
export PYTHONPATH="$stage:$work"
"$py" -B "$pkg/probe.py" "$stage" "$work" "$work/$control" --case interval
"$py" -B "$pkg/probe.py" "$stage" "$work" "$work/H1.hbp" --case parent-prototype
