# S0 manual replay

The timing lane on forest used one worker on logical CPU 6, Intel
Xeon E5-2697 v2, Linux 6.8.0-155-generic, rustc and Cargo 1.92.0,
Python 3.12.3 from the [project environment](../../python.md)
and perf 6.8.12. No other study jobs ran during measurement.
Keep all scratch directories outside Git. The replay needs the local
deck archive, offline dependencies and the full consumer audit logs
from the [integrated baseline](../20261222_depth/methods.md).

## Water boundary

The comparison measures the cost of distributed Rust water relative to
the existing hourly Forest production run. Forest reads the original
stdin, computes sediment and writes its requested reports and text or
HBP pass. It lacks the two Rust P11 chemistry ledgers. Rust reads a
converted run file with hourly balance and the isolated H1 identity.
The [manifest](../20261221_hydrology_architecture/cases.csv) pins
management, soil versions, overrides, sidecars and run lengths. Both
start at day one. No model options or diagnostic selectors were added
to production.

- [build.py](build.py) archives the source tree and projects the mixed
  HBP writer onto its water fields in both diagnostic paths. It retains
  water state encoding, hourly flows, ten-minute volumes, peak,
  rounding, directory and compressed blocks. The private file has
  magic `S0WATER1` and suffix `.s0`. It cannot feed a watershed.
  The original coupled pass is checked separately by strict readback.
- [isolate.py](isolate.py) removes the mineral state, replay records,
  routing, inventories and source accounting from the water run.
  It drops the loss and chemistry tables and the mineral and erosion
  columns of mixed tables. All remaining columns and row order must
  match the full consumer run. The staging harness omits WQ activation
  on P11, retaining the same soil, climate, tile and management inputs.
  Potential feedback through plant growth makes this equivalence specific
  to the verified histories.
- The driver retains forcing, management, roughness, plants, canopy,
  snow, ice, groundwater and peak diagnostics. Hourly exchange, toe
  returns, drainage, lateral flow, short arrivals and midnight transit
  remain on the production path. The wave emits every accepted step.
  The isolated observer retains direct arrival times, durations and
  volumes and accumulates minute spill for the five-minute peak.
  A mineral replay flag also controls when fully intercepted rain
  can skip a settled plane. Removing that update changed deck 1,
  year 1 day 006 from 95 to 181 steps in an early scratch run.
  Retaining the moving-water predicate restored the original count.
- [geometry.rs](geometry.rs) retains the hydraulic part of timed
  erosion. The driver carries rill width into the next day. For fixed
  spacing and cover the temporary top width is monotone in received
  discharge, so its final value follows from the maximum accepted
  packet rate, with a separate midnight carry. Hourly rill hydraulics
  still update width and the shear used to report radius. The same
  partial-bin routine records direct discharge. Returns enter at hour
  close. The probe checks widths, peaks and transfers on every day.
- The boundary at [timed.rs](../../../src/continuous/erosion/timed.rs#L976)
  also depends on mineral activity when peak shear is zero. Omitting
  this dependency changed reported intensity on 19 OFE-days and
  time of concentration and alpha on four days.
  For example on 1143, OFE 4, 2020/026, reported effective
  intensity went from 1.3811478182848003 to zero mm/h. On 2020/014
  time of concentration changed from 0.6775787472724915 to
  0.5672979950904846 hours. [visibility.py](visibility.py) extracts
  one Boolean per OFE-day from the coupled class audit. It supplies
  only the mineral presence test for that reporting branch. The timed
  process reads these bytes itself. No water, geometry or peak value
  comes from the reference. This is a conditional cost measurement
  for frozen histories, unsuitable as a standalone water executable.
  The first scratch run also exposed a suffix check expecting HBP.
  Both the diagnostic path check and completion check now use the
  private suffix. These setup runs preceded the baseline.

## Independent comparisons

The observed full run keeps sediment, sources and requested WQ.
[trace.rs](trace.rs) records counts and an ordered Rust DefaultHasher
digest of binary64 patterns for every strip, space, front, mobile and
retained stock, ponding flag, spill, outflow, endpoint, duration and
ordered packet stream including opening, accepted and pending transfers.
This compact internal comparison has the collision limitation of a
64-bit digest. Daily management, layer stocks, hourly flows, storage,
peaks, widths, transit and local balances are compared directly.
[verify.py](verify.py) checks all retained Parquet fields, the binary
water projection, frozen coupled reports and identical clean and
instrumented water files. The counters distinguish actual consumer
calls from a run with chemistry alone disabled.

The water audit uses independent day-open and day-close stocks and
external fluxes from the committed states. It checks continuity by OFE,
calendar coverage and nonnegative stores including pending supply,
water in flight and soil water with wilting-point storage restored.
Internal links cancel at hill scale. The [window definitions](../20261221_hydrology_architecture/protocol.md)
include the final partial week and the whole-history union. Residual
in m³ is supply minus losses minus stock change. Scale is the maximum
of supply, losses and absolute stock change. Use the absolute bound
alone at zero scale. The [original audit](../20261221_hydrology_architecture/audit.py)
allows 24 × (8 + 12) + 12 rounded operations per day, with binary32
unit roundoff. Sum the resulting gamma bounds on the daily endpoint
and flux magnitudes. Keep the separate local surface, soil, link,
lateral and whole-hill bounds. No residual correction is applied.

The hill boundary treats deep drainage as an exit, matching the
[driver](../../../src/continuous/driver.rs#L1977). Groundwater routing
after that boundary is compared in the projected state and reports.
The final untimed builds additionally compare every admitted packet
directly with the opening carry followed by the pre-midnight arrivals
in order, and separately sum both components of the midnight stock.

## Reproduction

Run in Bash at the repository root. The [depth methods](../20261222_depth/methods.md)
give the earlier scratch prerequisites. Use the S0 production commit
listed in [the decision](package.md) for the accepted revision.

```sh
set -euo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s0_water
a=docs/work-packages/20261221_hydrology_architecture
e=docs/work-packages/20261222_shear
old=/home/workdir/depth-fLUxhh3f
prior=/home/workdir/interrill-61SoAsfN/new
site=/home/workdir/outlet-clock-I1mMi7tg/fixed/net/1/1143
u=$(mktemp -d)
base=03112549cd545465a3acf4496863b7c715babaa3
pin=929621645508a6be22236bcd7cb2dc179bdc48e2
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --release --locked --offline
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$u/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $u/native" | sha256sum -c -
chmod +x "$u/native"
mkdir "$u/mask"
"$p" -B "$s/visibility.py" "$old" "$u/mask"
sha256sum_file=$(realpath "$s/visibility.sha256")
(cd "$u" && sha256sum -c "$sha256sum_file")

for label in b0 b1 b2 final; do
    case "$label" in
        b0) tree=$base ;;
        b1) tree=storage ;;
        *) tree=$pin ;;
    esac
    w="$u/$label"
    mkdir "$w"
    cp "$u/native" "$w/"
    ln -s "$u/mask" "$w/mask"
    for mode in ref probe water; do
        "$p" -B "$s/build.py" "$w" "$mode" "$tree"
        "$p" -B "$s/replay.py" "$w" "$mode"
    done
    "$p" -B "$s/verify.py" "$w"
    for f in verified.csv local.txt budgets.csv; do cmp "$w/$f" "$s/$f"; done
    taskset -c 6 "$p" -B "$s/replay.py" "$w" time water
    "$p" -B "$s/score.py" "$w"
done
```

The [storage-only patch](storage.patch) applies to the handoff in
scratch. B1 and B2 were checked against the original full observations
before timing. The final rerun regenerated both sides at the same
production tree. The replay above rebuilds both sides for every variant.
Build paths and formatting of the diagnostic Rust fragments can change
binary hashes. Compare within-run identities and the recorded physical
and product checks. Diagnostic archives produce expected unused-code
warnings when consumer paths are removed.

[replay.py](replay.py) adapts the [pinned timing harness](../20261222_profile/timing.py)
for the private pass marker and staging the report mask. One native
worker and one Rust worker run serially with one-thread OpenMP, Rayon
and OpenBLAS limits. Each execution gets fresh inputs. The monotonic
clock surrounds process creation through exit. The launcher records
user plus system CPU seconds and peak RSS in KiB using wait4, including
pre-exec pages. Native must finish and write its requested pass. Each
timed Rust run must reproduce every observed water file. Round zero
warms both binaries. Native runs first in rounds one and three.
[score.py](score.py) uses the median of the three ratios. Budget
seconds are multiples of native median seconds. The ratio of medians
can differ from the paired score.

## Profiling outside the timing lane

```sh
for label in b0 b1 b2; do
    w="$u/$label"
    bash "$s/profile.sh" "$w" 485
    if [ "$label" = b1 ]; then continue; fi
    tree=$pin
    if [ "$label" = b0 ]; then
        tree=$base
        bash "$s/profile.sh" "$w" 1143
    fi
    "$p" -B "$s/build.py" "$w" cost "$tree"
    "$p" -B "$s/replay.py" "$w" cost 485 1143
    for id in 485 1143; do
        diff -qr "$w/cost/check/$id/out" "$w/water/check/$id/out"
        grep PROFILE "$w/cost/check/$id/log"
    done
done
for id in 485 1143; do
    (cd "$u/b0/perf-$id"
     taskset -c 29 strace -f -c -e trace=read,write,writev,pread64,pwrite64,openat,close,fsync,fdatasync -o io.txt ../water/model hillslopes io runs/hill.toml --threads 1 2>io.log
     diff -qr io out)
done
```

The first 15 exclusive symbols come from [perf](profile.sh) sampling
user cycles at 997 Hz. Timed::coupled includes inlined wave and packet
work. [Counters](cost.py) use nested timers and incur significant
overhead. Positions 0–5 are driver, hourly block, hydraulic reporting,
peak, external ledger and pass state/append nanoseconds. Positions
6–9 count intake records, positive direct records, cumulative reserved
bytes for intake, direct and minute data, and internal arrival splits.
Positions 10 and 11 time wave plus observer and hourly soil in ns.
Positions 12–19 count visits, empty supply, zero room, mobile water,
mobile alone with zero room, empty without incoming, positive rain,
and mobile alone with room. B2 adds three counts for the two shortcuts
and positive room with zero conductivity or empty supply. The final
three entries count steps, CFL subdivisions and wholly empty steps.
The last scalar counts allocation and reallocation calls up to driver
exit. Reserved bytes are summed across histories, separate from peak RSS.

## Production and consumer checks

With the S0 model at HEAD, use a separate clean directory. Use the
variables above. The clock harness builds committed code. Keep the
long diagnostic replays manual and separate from timing.

```sh
w=$(mktemp -d)
cargo fmt --all -- --check
cargo test --locked --offline --lib saturated_
cargo test --workspace --locked --offline --no-fail-fast -j 8
cargo test --lib --release --locked --offline -j 6
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" "$p" -B -m unittest discover -s tools
cargo test --locked --offline --test subhourly_clock
cargo build --release --offline --locked -j 6
cp target/release/wepp-forest-rs "$w/model"
WEPP_FOREST_TEST_BIN="$w/model" python3 -B tools/test_subhourly.py -v
taskset -c 10-24 "$p" -B "$e/budgets.py" "$prior" "$w" "$pin"
taskset -c 10-24 bash "$e/check.sh" "$w" "$prior"
mkdir "$w/newmask"
"$p" -B "$s/visibility.py" "$w" "$w/newmask"
diff -qr "$u/mask" "$w/newmask"
taskset -c 30-44 "$p" -B "$s/compatibility.py" "$old" "$w"
for n in 1 8; do
    taskset -c 10-24 "$w/model" watershed "$site/ws.toml" "$w/net-$n" --threads "$n"
    diff -qr "$site/1" "$w/net-$n"
done
```

The original work directory was `/home/workdir/s0-YwCmuoQO`.
The unmodified integrated baseline provided the first mask. The final
full production audit regenerated identical bytes for every history.
[Checksums](visibility.sha256) cover the eight files. The manual
[compatibility check](compatibility.py) runs all eight standard Rust
histories with their normal options and repeats both P11 histories
without chemistry in both Rust modes. The confluence runs on fixed
passes. The full distributed H1 producer is checked independently.
