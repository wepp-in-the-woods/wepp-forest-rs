# Negative channel sediment at Blackwood Creek

**Fixed and verified in Rust.** The first invalid outlet day at 10 Pa was
7 October 1984. Element 592 exported −242.835 kg with no sediment input.
That negative load propagated through the network. Element 892 reported
−42.386 kg at the basin outlet. With the correction the source exports
zero and the outlet reports 200.436 kg. Native Forest reports 200.42 kg.

## Where the mass went

The original run had 60 reach-days of negative detachment in 12 channels.
The first was element 665 on 14 February 1980, during warm-up. It exported
−139.900 kg. Positive contributions elsewhere hid the error at the
outlet, where Rust reported 5,644.53 kg before and 5,784.41 kg after
the change. Forest reported 5,784.40 kg. On the October 1984 day,
58 reaches had negative total export.

For the October failure, replay through 1984 day 281 on Blackwood
channel 6, element 592. The two parent channels supplied 1.701557 m³
of water and zero sediment in all five classes. Hills 575 and 576
supplied no surface sediment. Routed volume was 2.534095 m³ and peak
flow was 0.000030901832 m³/s. The 289.7 m reach has slope 0.34062362
and Manning n of 0.04.

* In Forest `src/chnrt.for` lines 653–694, lateral flow with first
  section inflow below 0.001 ft³/s can set negative upper exchange
  rates. Here native inflow was 0.00073287 ft³/s. Flow width dropped
  from 1.000705 to 0.025313 ft and transport capacity fell in every
  class. Both models entered CASE34. Lower shear was 0.172009 lb/ft²
  against the deck's 0.21 lb/ft² critical value. No lower endpoint
  generated detachment.
* The first segment integrated negative upper rates over 95.05 ft.
  The five potential loads were −0.0528491, −0.0335089, −0.0685653,
  −0.0887151 and −0.0142733 lb/s/ft. In `src/detach.for` lines 128–162,
  Forest passes POTLD to TRNCAP by reference. At positive shear,
  `src/trncap.for` replaces each value below 1e−31 lb/s/ft with that
  underflow safeguard. DETACH uses the resulting array on acceptance.
  The [native probe](probe.for) checks that mutation and capacity for
  the Rust segment inputs rounded to REAL. All five Rust capacities
  agree to 1 part per million. The scratch Forest observer recorded
  54 CASE34 entries with negative first-section upper rates and zero
  negative first-section outgoing loads. Its full outlet file matched
  uninstrumented Forest byte for byte.
* Rust's capacity calculation used the safeguard on a local copy.
  On acceptance, `sediment_reach` recomputed the original signed load
  and added negative mass to detachment. The corrected trial limits
  deposition to each class's supply **before** testing capacity and
  carries the accepted flux into the budget. A decrease books as
  deposition. The numerical seed stays inside the capacity calculation
  so empty classes stay exactly empty. The Forest inlet rule is unchanged.
  The openWEPP reference is ce22bcd, routing modules 00 and 02.

The focused reach regression failed at −242.835052 kg on the parent.
It uses the shared test particle distribution and fresh bed geometry.
The full history gives −242.835051 kg. With the correction all five
classes, export and bed exchange are zero. Supplying 1 kg per class
to the same reach gives exactly 5 kg deposition, no detachment and
zero downstream mass. This independently checks conservation.

## Replay evidence

[Changed days](trace.csv) cover the 10 Pa original-flow replay with
identical Rust hillslope passes in both engines. All daily comparisons
match element, calendar year and Julian day. Forest prints outlet
sediment to 0.01 kg. Rust retains the CSV precision. The [comparison
table](parity.csv) uses Forest as the before column for each Rust build.

| Blackwood 1980–92 | Total export (kg) | Mean absolute daily gap to Forest (kg) | Largest absolute daily gap (kg) |
| --- | ---: | ---: | ---: |
| Forest | 25,217,145.90 | | |
| Parent Rust | 25,212,258.46 | 1.093 | 289.94 on 1987-11-15 |
| Corrected Rust | 25,217,188.67 | 0.055 | 5.84 on 1986-05-31 |

The correction increased export by 4,930.22 kg over 56 days in this
trial. The largest change was 607.51 to 897.45 kg on 15 November 1987.
With Kcb 0.75 and 10 Pa it increased export by 3,646.32 kg over 49 days.
At the original Kcb 0.95 and 19 Pa only 20 October 1981 changed,
by +40.23 kg during warm-up.

The [nine invalid outlet records](invalid.csv) include eight negative
exports and one positive export with a negative inlet. Both 10 Pa
replays also passed a reach-level check of downstream classes, class
exports, deposition and detachment. Scratch and release outlet series
matched byte for byte. [All 30 paired trials](changes.csv) compare full
daily histories, including warm-up. Five Blackwood trials changed export.
All 15 Bull Run export series stayed identical. The checks require nonnegative
outlet records, identical daily volume and peak, and byte-identical
`chan.out` and `chanwb.out`.

## Effect on calibration

The original calibration excluded both 10 Pa trials. Reopening them
changes the fitted Blackwood choice from 35 to 10 Pa with Kcb 0.75.
Both have 6 of 19 training events within ±50%. Median absolute log
error breaks the tie, 0.849 versus 0.981. With original hydrology the
choice remains 19 Pa. South Fork Bull Run retains 145 Pa and one
quarter of the original bedrock conductivity.

[Observed windows](windows.csv) preserve the prior study's USGS daily
suspended sediment totals (80155, short tons converted to kg) at
12 significant digits. Windows join consecutive days at or above
the station's 95th percentile with one adjacent day on either side,
merging overlaps. [Training scores](scores.csv) maximize the count
of simulated to observed mass ratios in [0.5, 1.5], then minimize
median absolute log ratio and distance from original shear. No test
window enters selection. Training starts in 1982 and ends in 1985
at Blackwood and 1984 at Bull Run. [Held-out events](events.csv) run
through September 1992 and September 1986 respectively.

| Held-out predictions within ±50% | Blackwood | Bull Run | Both |
| --- | ---: | ---: | ---: |
| Original settings | 9/17 | 8/15 | 17/32 |
| Prior two-stage selection | 8/17 | 6/15 | 14/32 |
| Corrected two-stage selection | 12/17 | 6/15 | 18/32 |

All 96 held-out event predictions agreed with the original daily scoring routine
to within 0.000001 kg. The gain comes from admitting a previously invalid
candidate.
Blackwood still underpredicts total
test event mass by 74.3% and Bull Run by 72.0%. WEPP reports total
sediment export, whereas the gauges measure suspended load. On 6–11
March 1986 the fitted Blackwood simulation exported just 171 tonnes
against 2,854 observed.
Leave defaults unchanged. **Next action** is to check precipitation, snow
release and channel inflow for 6–11 March 1986 at Blackwood and
3–12 November 1985 at Bull Run before further sediment fitting.

## Reproduction

Parent Rust was `83c9e5d4fbb6ddd6254f8e16d7a3bb4d7bf72dc4`.
Corrected `src/channel.rs` has Git blob
`cdbc59ef6bb58c395519e3c06a3ef4d40f892488`.
Use the HBP 2.1 build of Forest at
`23918d27f54dde8e45ee55b244080f1091fec517` with WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Only the original
hydrology 10 Pa trial was routed in native Forest.

Use the sediment calibration workspace as `trials` and its baseline
workspace as `base`. The local staging command
`bash docs/work-packages/20261214_sediment_calibration/run.sh`
creates both, with `base=$trials/base` when run without arguments.
The two archives are `throbbing-sylvan` (586 hills, 306 channels,
V9002, ObservedPRISM) and `mdobre-accredited-gumdrop` (783 hills,
378 channels, V7778, GridMetPRISM). Both use hourly PM, archived
frost and snow settings, zero ponds and 600 s routing from January
1980. Hold the parent HBP files fixed within a paired trial.

For the focal case set all 306 critical shears from 19 to 10 Pa in
both `pw0.chn` and V7778 `pw0.sol`. Keep the original hills, Kcb 0.95
and sidecars. The staged SHA-256 hashes are
`fd40fbcfb64a0d0c0b8cd533fdeeb74587edef46ca09b1cdbf075606f4bb5cff`
and `39e4460d8d62248016de3d6cf9be21498f0e0ed8d0f1cdd8f0c89a7152a7d18a`
respectively. Set `forest` to a scratch checkout of the pinned Forest.

```bash
pkg=$PWD/docs/work-packages/20261214_blackwood_negative_sediment
work=$(mktemp -d /home/workdir/blackwood.XXXXXXXX)
export TMPDIR=$work
cargo test --workspace --locked
cargo build --release --locked
bash "$pkg/replay.sh" "$base" "$trials" "$work/fixed" "$PWD/target/release/wepp-forest-rs"
gfortran -fno-align-commons -mcmodel=medium -ffixed-line-length-none \
  -I"$forest/src/includes_watershed" -I"$forest/src" "$pkg/probe.for" \
  "$forest/src/trncap.for" "$forest/src/shield.for" -o "$work/probe"
"$work/probe"
bash "$forest/tools/build_wepp_wq_pair.sh" /workdir/WEPP-WQ "$work/bin"
deck=$trials/10336660/control10
mkdir "$work/runs" "$work/output"
cp -L "$deck"/runs/* "$work/runs/"
cp -L "$deck"/output/*.hbp "$work/output/"
(cd "$work/runs" && "$work/bin/wepp" < pw0.run > ../native.log)
python3 "$pkg/compare.py" "$base" "$trials" "$work/fixed" \
  "$work/output/ebe_pw0.txt" "$work/report"
```

The workspace suite passed 419 tests with three fixture-dependent tests ignored.

Apply [Rust](rust.patch) and [Forest](forest.patch) observers only in
scratch source copies before rebuilding and repeating the focal replay.
Rust logs the two source reaches, all reaches on 1984 day 281 and
negative records on other days to stderr. Forest writes first-section
diagnostics to unit 0 (`runs/fort.0` here). Compare each outlet file
against the corresponding uninstrumented run.
