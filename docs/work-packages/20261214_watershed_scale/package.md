# Watershed runner at production scale

**Implemented and verified** at Rust `4f1b1aa01474d82d25d0f0c88e03a6df6a035e81`.
The Rust baseline is
`fe4f73a62b23f99f723d590ca7e041d5d96609b4`. The local Forest reference is
`b03b7b644b81e961e775778fec672f6aa5e6e8e7`. This is a comparison of two
Rust runners using the same passes. No native routines were changed or
rerun. A search of pinned openWEPP `ce22bcd` found no parallel channel
driver for this path.

## Execution and invariants

Use one Rayon pool with 1–16 workers, defaulting to the smaller of eight
and available parallelism. Validate complete HBP histories in batches of
one file per worker. Check IDs, CRC32C, calendar and payloads before routing.
Use the accelerated CRC32C implementation and borrow payload slices from
the validated buffer. Parse the common soil, management, PMET, snow and
frost files once. Index the unchanged fallow schedule once per network.

The [pass store](../../../src/pass_store.rs) keeps the exact routing operands,
including tile and lateral flow rounded separately to REAL, and unrounded
double precision LOSS fluxes. Above a 512 MiB window it writes anonymous
temporary files by time window and hill ID. The last window can be shorter.
Scratch space is 104 bytes per hill-day plus 112 for native source components
when requested. Set `TMPDIR` to use a particular disk. Otherwise scratch
uses the closest existing directory on the output path. The window is an
I/O budget. Peak process RSS also includes the current batch of parsed files,
channel and frost profiles, climate, management, daily results and Parquet
writers. Individual file size, OFEs and simulation length still matter.

The daily scans preserve the Forest order of shared state.

* WINTER starts with the last winter plane's closing air temperature, subject
  to the existing inactive-pack reset. Smoothing ends at hour four. Hour 24
  follows HRTMP or the existing mean for a daily range up to 1 °C. The test
  checks the predicted temperature against a full snow calculation immediately
  below, at and above that boundary. Warm rain is cumulative in plane order.
* Compute snow and frost in parallel. Include melt from all planes before
  evaluating WSHIRS. Accumulate held baseflow in top, left, right order.
  Save both the entering and leaving IDAT durations for each reach in deck
  order. The next reach can read duration from an unrelated branch.
* Route reaches at equal upstream depth together after their parents have
  finished. Preserve the order of all sums within a reach. Publish in original
  channel order, including the separate left, top, right tie order for WSHTC.
  The runner advances to the next day only after completing these reports.

## Real network

The local archive has a usable binary network above 1,000 hillslopes.
`countrywide-kleptomania-ablation-route06` has 1,349 HBP 1.0 files,
560 channels and no impoundments. The larger `addicted-reservist` control
has 3,698 hillslopes and legacy text passes. The Rust runner needs HBP.
The binary case uses 600 s point sampling, parabolic MC4, hourly channel
balance, V7778 soil, ksflag 1, initial saturation 0.75 and footer
`1 10000 0.0001`. Use the original sidecars and no overrides. The LEABURG
climate file is longer than the requested 1990–2010 period.

From the checkout, build each revision separately. Save its release binary
as `$work/parent` or `$work/candidate`. Use a fresh work directory on
disk. The three output directories below must be new.

```sh
export TMPDIR="$work"
src=/wc1/runs/co/countrywide-kleptomania-ablation-route06/wepp
mkdir "$work/runs" "$work/output"
cp "$src"/runs/{pw0.*,chan.inp,pmetpara.txt,snow.txt,gwcoeff.txt,tc.txt,wepp_ui.txt} "$work/runs/"
cp "$src"/output/H*.hbp "$work/output/"
cd "$work"
export LC_ALL=C
sha256sum runs/{chan.inp,pw0.*,snow.txt,pmetpara.txt,gwcoeff.txt,tc.txt,wepp_ui.txt} | sha256sum
sha256sum output/H*.hbp | sha256sum
/usr/bin/time -v ./parent watershed runs/pw0.run baseline --parquet
/usr/bin/time -v ./candidate watershed runs/pw0.run release8 --threads 8 --parquet
env -u TMPDIR /usr/bin/time -v ./candidate watershed runs/pw0.run release16 --threads 16 --parquet
diff -qr baseline release8
diff -qr baseline release16
```

The two manifest SHA-256 values in command order are
`7c9daaa1f36a6cf925112a7c91addc06dcd990668033ab70c6c41a6b177ed086`
and `27835ab8d9e46f7c183fee217eed032435079def2011df1895b39a8219936921`.

## Connected stress case

The [generator](../../../tools/watershed_scale.py) uses one year of P1
and writes 50,000 schema 2.0 files with distinct IDs and recomputed file
checksums. Every pair enters one of 25,000 reaches in a balanced tree.
This is a routing load test. It does not simulate 50,000 different hillslope
histories or validate the physical realism of repeated P1 forcing.

```sh
cargo build --release --locked
export TMPDIR="$work"
python3 tools/watershed_scale.py "$work/stress"
/usr/bin/time -v target/release/wepp-forest-rs watershed "$work/stress/runs/pw0.run" "$work/stress/reports" --threads 16 --parquet
```

## Verification

`cargo test --workspace --locked` passed 408 tests with three existing
fixture-dependent tests ignored. Coverage includes thread arguments,
short final windows, calendar errors, mixed precision, source weights,
winter handoff and identical reports for a two-branch confluence on one
and eight workers. A 24-hill variant also reproduced the parent's three
text files byte for byte with interval averaging and the Forest layout
flag on minor-zero passes.

## Measured runs

Linux x86-64, Xeon E5-2697 v2, Rust 1.92.0, release builds with locked
dependencies. Each row measures one complete `watershed --parquet` process
including validation, routing, summaries and publication. Runs overlapped
on a shared host with different file cache states. Treat wall times as
observations on this host. RSS excludes filesystem cache and scratch disk.

| Network | Runner | Wall seconds | Peak RSS KiB |
| --- | --- | ---: | ---: |
| 1,349 hills, 21 years | Parent, serial | 921.13 | 2,657,252 |
| 1,349 hills, 21 years | 8 workers | 152.34 | 716,028 |
| 1,349 hills, 21 years | 16 workers | 121.11 | 869,852 |
| 50,000 hills, 1 year | 16 workers | 146.26 | 775,188 |

The 50,000-hill case peaked at 793,792,512 bytes against the 12,000,000,000
byte target. The scratch file held 1,898,000,000 bytes. PyArrow 16.1 read
50,000 hill and 25,000 channel annual rows, 9,125,000 rows in each of the
water and soil tables, 365 outlet days and 80 timing rows. Element 75000
discharged 94,692,968.51135217 m³ and exported 412,530.26526420115 kg.
This measurement covers a single year with one OFE per hill. It does not
establish a universal upper bound for arbitrary HBP sizes. The existing
Parquet OFE field is signed 16-bit, so the channel count must fit 32,767.

The parent and both parallel runs match byte for byte across all 14
Parquet tables and the manifest. There are 4,295,200 channel-days in each
of the water and soil tables. Join EBE and channel balance on element,
calendar year and Julian day. Both selected reaches have 7,670 unique
dates from 1990/001 through 2010/365. EBE runoff equals channel outflow
on every row. Maximum absolute daily differences from the parent were
zero for runoff (m³), peak (m³/s) and sediment (kg) at both elements.
Below are the full-period sums and maximum daily peaks from
the double precision columns, before any text rounding.

| Element | Runoff m³ | Sediment kg | Peak m³/s |
| --- | ---: | ---: | ---: |
| 1450 | 15,342,118.668346405 | 28,265,194.06665425 | 11.120779991149902 |
| 1909 (outlet) | 3,547,735,868.826172 | 2,870,445,638.0399046 | 1663.04833984375 |

From each result directory with `LC_ALL=C`, run
`sha256sum interchange/* | sha256sum`. The real network produced
`1a04e58ae9b5902b496341428b3c3b4cdcf768b1ffa84798aafa62bfcae344c4`.
The scale test produced
`751ee6266871c8a6756757f869cbe604f8c6848cedf65115cd04059b91ab4e14`.


## Next action

Keep the 21-year byte comparison when changing the scheduler. Repeat the
scale check with heterogeneous, multi-year passes when such a 50,000-hill
archive is available. Measure scratch I/O as well as peak RSS.
