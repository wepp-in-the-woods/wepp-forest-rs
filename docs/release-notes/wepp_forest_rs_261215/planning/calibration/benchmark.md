# Routing time and peak memory on the 1,349-hillside network

The first three rows of the development benchmark reproduce the [original Rust runner comparison](../../../../work-packages/20261214_watershed_scale/package.md). It compared Rust `fe4f73a` with `4f1b1aa` using HBP 1.0 inputs and Parquet output. The original wall times were 921.13, 152.34 and 121.11 seconds. The last two rows use a new [measurement](timing.csv) on December 17 with the same archived watershed and 560 reaches. The WQbeta6 Fortran reader rejected those old transfers with `HBP calendar mismatch`. The failed attempt contributes no timing.

We regenerated all 1,349 files using the WQbeta6 hillside executable. Both watershed programs read the same physical HBP 2.1 files, climate, watershed inputs and 600-second routing control. The two programs wrote their own text products. The Fortran job wrote its legacy reports including the soil, loss and event reports. Rust wrote its requested watershed reports. Both timed commands include reading and checking the inputs, running the model and writing the reports. The hillside runs and file conversion are outside the timed interval.

The test used an Intel Xeon E5-2697 v2 Linux x86-64 host shared with other jobs. The runs overlapped. Each wall time is one observation. Peak resident set size in KiB measures the process’s peak physical memory and excludes scratch storage and file cache. Reporting costs, background work and cache state differ. The times do not establish a general speed ratio or isolate the effect of the programming language.

## Replay

Use a new directory on the archive host. Set `BIN` to the same authorized directory as in the [basin study](README.md#reproduce-the-evidence). Start from this directory and use Bash with no model environment overrides. The original run used isolated working directories for hillside generation. Adjust concurrency to the host.

```bash
set -euo pipefail
: "${BIN:?Need the original Linux programs}"
export BIN LC_ALL=C
export net=/wc1/runs/co/countrywide-kleptomania-ablation-route06/wepp
export scratch=$(mktemp -d /home/workdir/route100.XXXXXXXX)
root=$(git rev-parse --show-toplevel)
mkdir -p "$scratch"/{regen,common}/runs "$scratch/regen/output" "$scratch/src"
git -C "$root" archive 122577e229dd88acdc4f02e86d008949a79e5936 tools | tar -xf - -C "$scratch/src"
(
    cd "$net"
    sha256sum runs/{chan.inp,pw0.*,snow.txt,pmetpara.txt,gwcoeff.txt,tc.txt,wepp_ui.txt} | sha256sum
    sha256sum output/H*.hbp | sha256sum
)
cp "$net"/runs/{chan.inp,pw0.*,snow.txt,pmetpara.txt,gwcoeff.txt,tc.txt,wepp_ui.txt} "$scratch/regen/runs/"
seq 1 1349 | xargs -P 23 -n 1 bash -euc '
    i=$1
    row="$scratch/regen/decks/$i"
    mkdir -p "$row/runs" "$row/output"
    cd "$row/runs"
    ln -s "$net"/runs/{p"$i".{run,cli,slp,man,sol},chan.inp,snow.txt,pmetpara.txt,gwcoeff.txt,tc.txt,wepp_ui.txt,chntyp.txt} .
    TMPDIR="$row" "$BIN/beta_hill" < "p$i.run" > ../hill.log 2>&1
    grep -q "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" ../hill.log
    mv "../output/H$i.hbp" "$scratch/regen/output/"
' _
(
    cd "$scratch/regen/runs"
    PYTHONPATH="$scratch/src/tools" python3 -B - <<'PY'
from pathlib import Path
from convert_run import render
Path("pw0.run.toml").write_text(render(Path("pw0.run"), text_output=True))
PY
)
cp "$scratch"/regen/runs/* "$scratch/common/runs/"
ln -s "$scratch/regen/output" "$scratch/common/output"
(
    cd "$scratch/regen/runs"
    TMPDIR="$scratch/regen" /usr/bin/time -v -o ../time.log "$BIN/beta" \
        < pw0.run > ../route.log 2>&1
) &
fortran_pid=$!
(
    cd "$scratch/common/runs"
    TMPDIR="$scratch/common" /usr/bin/time -v -o ../time.log "$BIN/rust" \
        watershed pw0.run.toml ../routed --threads 8 --forest-sources > ../route.log 2>&1
)
wait "$fortran_pid"
python3 -B benchmark.py "$scratch" "$BIN"
```

The archive manifests matched both hashes in the development study. The regenerated manifest from `LC_ALL=C sha256sum output/H*.hbp | sha256sum` under the same C sort order in `regen` was `7135abadb5af84a81acb81663df13f70589d3afe412d03864fe78e19f31352dc`. [The checker](benchmark.py) verifies the program hashes, transfer versions, shared inputs, successful exits, exact dates, and nonnegative finite volume, peak and sediment at both reported reaches. The two output hashes in the table identify `ebe_pw0.txt` and `water_events.csv`. Each has 7,670 daily records at reach 1450 and another 7,670 at outlet 1909 from January 1, 1990 through December 31, 2010.
