#!/usr/bin/env bash
# Use a new scratch path. The .seconds markers allow resuming the same binaries.
set -euo pipefail
cd "$(dirname "$0")/../../.."
pkg=docs/work-packages/20261221_distributed_hydrology
work=$(realpath -m "${1:?scratch directory}")
forest=$(realpath "${2:-../wepp-forest}")
pin=b96bfced25b7388e930100693f5549df93375a99
archive=b03b7b644b81e961e775778fec672f6aa5e6e8e7
fixture=docs/work-packages/20260503-wb05a-h2637-ofe19-hourly-qcap-resolution/artifacts/replays/with_wepp_ui/runs
mkdir -p "$work"
if [[ ! -e "$work/control" ]]; then
    mkdir "$work/source"
    git archive 173f487 | tar -x -C "$work/source"
    cargo build --manifest-path "$work/source/Cargo.toml" --release --locked
    cp "$work/source/target/release/wepp-forest-rs" "$work/control"
fi
for id in H P; do
    mkdir -p "$work/$id"/{runs,output}
    if [[ "$id" == H ]]; then
        input=$archive:$fixture
        deck=p2637.run
    else
        input=$pin:tests/fixtures/mofe_coefficient_ownership/default
        deck=p11.run
    fi
    if [[ ! -e "$work/$id/runs/$deck.toml" ]]; then
        git -C "$forest" archive "$input" | tar -x -C "$work/$id/runs"
        python3 tools/convert_run.py "$work/$id/runs/$deck"
    fi
done
cargo build --release --locked
python3 "$pkg/replay.py" --jobs "${JOBS:-8}" "$work" "$work/control" target/release/wepp-forest-rs H P \
    $(PYTHONPATH="$pkg" python3 -c 'import replay as r; print(*r.cases,*r.daily,*r.excluded,1)')
git -C "$forest" show "$pin:release/wepp_261207_hill" > "$work/native"
chmod +x "$work/native"
for id in H P 1637 1143; do
    case "$id" in
        H) deck=p2637.run ;;
        P) deck=p11.run ;;
        1637) deck=p45.run ;;
        1143) deck=p395.run ;;
    esac
    (cd "$work/$id/runs" && "$work/native" <"$deck" >../native.log 2>&1)
    grep 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$work/$id/native.log"
done
python3 "$pkg/evidence.py" "$work"
