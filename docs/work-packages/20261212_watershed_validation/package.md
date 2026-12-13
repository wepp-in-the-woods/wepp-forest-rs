# Watershed parity and validation

**First comparison complete.** Rust `a053b9e400c1d5d276c18e6506862cb1cef8ba48`
repairs a flat-channel crash. Both routers ran the same regenerated
Forest passes through 11 networks, 1,289 hillslopes, 563 channels and
57,711 outlet days. The other ten Rust histories reproduced the parent
byte for byte. [Daily maxima and totals](comparison.csv) show remaining
differences. This validates routing on shared forcing. It leaves
hillslope generation parity, field accuracy and ponds open.

## Scope and inputs

A scan of `/wc1/runs/*/*/wepp/runs/pw0.run` found 177 controls including
variants, 170 ASCII and seven binary. One of the seven declares a pond.
The [earlier inventory](../20261212_release_audit/package.md) only
covered the hillslope sample. Here [networks.csv](networks.csv)
identifies the selected US, Canadian and Spanish cases, calendar,
outlet and SHA-256 digests of the hill and routing manifests. The sample
spans 1–39 years and 1–238 channels. It covers the supported unimpounded,
parabolic MC4 path, 600 s point sampling, hourly balance, channel soil
V7778, ksflag 1, 0.75 initial saturation and footer `1 10000 0.0001`.
Hillslope soils are V7778, V9002 and V9003. Preserve the project
management, climate, soil overrides and support files. The soil
properties have not been independently validated.

Four networks had binary controls. Seven required the WEPPpy binary
pass prompts in place of legacy text prompts. The archived Foursquare
files carry `wepp-gregorian-legacy-centurial-v1`, rejected by current
Forest. Generate every hill from day one in isolated directories with
the same Forest build. Keep the resulting files identical between
routers. WQ is off. No watershed chemistry or WEPPpy change is included.

Seven networks retained their original channel management and slopes.
The other four are **controlled variants**. Forest rejected the zero
fallow HMAX on McCall, Cambridge, McMinnville and Grand Lake. Both
routers received 0.304 m from WEPPpy's `wepppy/wepp/management/data/channel.man`
at `06a458221f97fb424d6a84ff7024969c3c7a83d3`. This equals the
existing cut height. Grand Lake also has four fields on each 2025.8
slope metadata line. Rust rejected 2414.9 on line 3 as a point count.
Keep only the azimuth and width read by Forest `input.for`. With the
HMAX control fixed, Forest's three output histories were byte-identical
with and without the two extra fields. The original deck compatibility
gaps remain visible. No hillslope physical inputs were adjusted.

## Flat channel correction

Rust parent `85a1a03f966b3e93a770d954cbe3d17bd2b1f68e` panicked on
the first day of declassified-ruse before producing an outlet row.
Channel 20, element 78 has a 21.2 m profile with zero gradients at
both ends, 2 m width, roughness 0.04 and focal height 4.9975 m. The
Manning rating at zero slope cannot carry 0.02177449 m³/s at any depth.

In a scratch Forest run, record chnslp and avgslp immediately after
profil and the first parabolic call in mann.for. The observed gradients
are 0.0001 for routing and 0.000001 for the soil profile. Forest at
0.0217744801 m³/s gives 0.161367819 m depth. Calling
`parabolic_normal_depth` in the same object with the Rust parent
discharge gives 0.161367849 m depth and 3.59207082 m top width.
Rust now uses the two distinct input defaults only for nonpositive
mean gradients. Its regression checks depth, width and preservation of
a small positive mean. The pinned openWEPP search at `ce22bcd` found
no equivalent parabolic solve in the Rust crates.

The repaired 10,957-day run discharged 4,063,775.08 m³ against
4,063,773.58 m³ in Forest. Its maximum daily gap was 0.21 m³ on year
30 day 4. On day 1 Forest reported 2027.70 m³ and Rust 2027.70 m³.
Native instrumentation preserved both channel files and EBE exactly.

## Comparison and independent checks

Join by calendar year, Julian day, element and channel. Verify EBE
day, month and simulation year separately. Compare printed water
to 0.01 m³, time in seconds, peak to three significant digits in
m³/s and daily sediment to 0.01 kg. Sum daily fluxes, take final
storage and the maximum peak. Report the earliest largest absolute
gap. Period outflow differs by less than 0.00071% on each network.
Peak maxima agree at printed precision. Peak timing includes trace
flows. For example, Mallorca year 20 day 363 has zero printed volume
in both, with Forest peak zero at 0 s and Rust 8.41e-22 at 86400 s.

[Balance checks](balances.csv) reconstruct outlet inflow minus outflow,
loss and storage change starting on day two. Initial storage is
unprinted. Baseflow is already in inflow. Both McCall histories show
large opposite residuals on year 5 days 85 and 86. Forest prints
124.02 and −123.22 m³, Rust 124.03 and −123.22 m³. Small period sums
do not establish daily closure.

Rust outlet sediment residual is inlet plus detachment minus deposition
minus export. The largest magnitude is 378.337 kg in Mallorca on year
18 day 269. Reweighting head inputs by 2.2064 × 0.4536 and side inputs
by 35.31984 × 0.06241818 × 0.4536 reduces it to 0.062 kg. This diagnostic
isolates the conversion factors and leaves the raw residual visible.
The two sides are the left and right direct hills in the outlet row.

**Grand Lake.** The maximum daily outlet outflow gap is 65.94 m³ on
2022 day 91, and the largest sediment gap is 150.25 kg on 2020 day 160.
In fresh copies request all 159 channels by setting the last two
records of chan.inp to 159 and the list 302 through 460. Preserve the
first two records and rerun from initialization. All 174,264 daily
channel keys match. Outlet balances reproduce the outlet-only runs.
[Selected rows](grand_lake.csv) include the first printed outflow
difference at element 357 on 2020 day 1. Both receive 3850.26 m³,
but transmission loss is 1.51 in Forest and 0.56 in Rust.
On 2022 day 91 summed losses are 114.87 and 45.15 m³, including
16.63 and 3.46 at element 444. The difference reaches the outlet
in the inflow. On the sediment peak day outflows differ by just
0.56 m³. Check sediment delivery separately.

## Reproduction

Use Forest `86924d1f7728f2d5676e8e0584d0e38326ce1508` and its HBP
build with published WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.
The plain ASCII host consumes different prompts. From the Rust root
with the local archive available, run the following in fresh scratch.

```sh
set -euo pipefail
work=$(mktemp -d /workdir/watershed-XXXXXXXX)
export TMPDIR="$work"
mkdir "$work/source"
git -C ../wepp-forest archive 86924d1f7728f2d5676e8e0584d0e38326ce1508 src fpm-src tools | tar -xC "$work/source"
unset WQ_RESEARCH_REV
bash "$work/source/tools/build_wepp_wq_pair.sh" /workdir/WEPP-WQ "$work/bin"
cargo test --workspace --locked
cargo build --release --locked
p=docs/work-packages/20261212_watershed_validation
python3 -B "$p/replay.py" "$work/pairs" "$work/bin"
python3 -B "$p/compare.py" "$work/pairs" "$work/reports"
for file in networks.csv comparison.csv balances.csv; do
  diff "$p/$file" "$work/reports/$file"
done
```

For a single network use `--project declassified-ruse` on replay.py.
Compare.py expects the full set. The workspace passed 295 tests.
The two ignored fixture tests passed separately in release.

**Follow-up.** [Sediment units](../20261212_channel_sediment_units/package.md)
and [dry channel runon](../20261212_dry_channel_runon/package.md) were
corrected after this comparison. Keep these historical reports with
their original revisions.
