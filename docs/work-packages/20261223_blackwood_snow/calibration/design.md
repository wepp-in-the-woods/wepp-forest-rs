# Independent Blackwood phase calibration

23 December 2026 · [Work package](../package.md) · [Fixed phase trial](../basin/README.md)

## Selection fixed before scoring

Follow the [S8 discharge objective](../../20261222_s8_blackwood/calibration/design.md).
For each phase rule separately, maximize the arithmetic mean of daily
Nash–Sutcliffe efficiency (NSE) and original Kling–Gupta efficiency (KGE).
KGE uses the Euclidean distance of correlation, standard deviation ratio
and mean ratio from (1,1,1). Both ratios are simulated over observed.
Use all 16,071 daily means at USGS 10336660 in 1982–2025 including
estimated flows, in m³/s at outlet 916. A tie favors higher NSE, then
the archived setting, then lower parameter value. Report the maxima
for the individual terms too. Monthly means, seasonal timing, floods,
snow, sediment and physical balances do not enter the ranking.
These are in-sample fits. The ancillary observations diagnose mechanisms
and tradeoffs. They are not independent temporal validation.

Every point runs **distributed hydrology** on all 601 hills and 315
channels from January 1980 through December 2025, including the same
two warm-up years. Use production Rust `42ed64a3` and the
[S12 files](../../20261223_blackwood_diagnosis/calibrated/methods.md).
Preserve positive precipitation ×1.20, the entire weather sequence,
Kcb 0.95, anisotropy 25 on the selected horizons, hourly balance,
snow density settings 100 and 250 kg/m³, corrected widths, routing,
groundwater, soil and sediment parameters. Change only the selected
phase setting on all 602 decks. Each trial builds and routes its own
passes. Standard repeats the selected settings and adjacent sampled
points as a paired check. It cannot move the distributed selections.

Reuse the two controls at their archived revisions, Rust `fd748085`
for legacy −1.5 °C and `e4b37223` for hourly zero. Keep Fortran
`wepp_260430` (`dac3c950`) as the fixed historical reference.
The [zero check](check-zero.sh) compared omitted and explicit 0.0
against archived 46-year H195 and H417 passes and all interchange
files for both rules and both modes. All matched byte for byte.
The workspace tests and Python run-file suite passed. The executable
SHA-256 for new runs is
`4c2421ea1dc42c8d2cb5893f9ac447b122954ab3ebbe43e6200ca00f4c12d7ed`.

## Physical interpretation and search bounds

* **Legacy RST** varies `rain_snow_threshold_c` from −3 to +3 °C.
  Warm the threshold to classify more arrivals as snow. Equality gives
  snow. [Jennings et al. (2018)](https://www.nature.com/articles/s41467-018-03629-7)
  report 50% rain–snow air temperatures of −0.4 to +2.4 °C for
  95% of stations and roughly +0.6 to +1.5 °C in the Pacific coast,
  Cascades and Sierra Nevada region. The envelope includes these
  transitions, freezing and the existing −1.5 °C Blackwood fit. It
  extends as far below that fit as the fit is below freezing to test
  whether discharge rewards an even colder effective threshold.
* **Hourly Harder–Pomeroy** varies `hp_phase_temperature_offset_c`
  from −2 to +4 °C. The [hourly curve](../phase.md) sees the solved
  hydrometeor temperature **plus** this offset. A positive shift
  gives more rain. The 50% point is
  `−ln(2.50286)/ln(0.125006) − offset`, about +0.44 °C at zero,
  ranging from +2.44 to −3.56 °C over this search. This brackets
  nearly the same transition range at saturation, with extra room
  on the cold side because evaporative cooling can put the particle
  below air temperature. The legacy threshold stays −1.5 and is
  inactive. Air, humidity and all energy inputs stay unchanged.

These are broad sensitivity bounds around the phase transition,
including deliberately cold stress tests. Neither the literature's
air thresholds nor the search limits measure local particle-temperature
bias. A fit near an extreme could compensate for the climate-file
dew point, arrival timing, pack retention, fixed precipitation scaling
or melt errors. It requires independent evidence before interpretation
as a physical correction. These limits apply only to this experiment.

## Numerical design

[Search code](search.py) evaluates both endpoints and every 0.5 °C
across each interval. At each subsequent level refine **every** sampled
local maximum in each profile, including one-sided endpoints and tied
neighbors. Test new points on both sides where in bounds, successively
0.25, 0.125, 0.0625 and 0.03125 °C away. Always retain all earlier
trials. Compare the best point, its sampled neighbors and the score
increment by level. The final step is a sixteenth of the original
spacing and finer than the 0.1 °C daily temperature reporting increment.
It describes numerical search resolution only.

No unimodality or smoothness assumption enters selection. The global
maximum is known only over the evaluated points. An RST step between
sampled values can flip individual wet hours. H–P has a smooth fraction
but the coupled model has discrete activation, storage and runoff
branches. Narrow peaks can escape the first grid, and an endpoint
maximum leaves the exterior unresolved. No claim of a continuous global
optimum, transferable calibration or production adoption follows.

## Manual reproduction

Use the [project environment](../../../python.md) and the complete
[S12 and fixed phase histories](../basin/README.md#reproduction).
Use a fresh directory on a volume with several hundred GB free. The
first two paths below are the original archives on this machine.
The original calibration directory was `/home/workdir/blackwood-fit-GaUq20Qq`.

```sh
s=docs/work-packages/20261223_blackwood_snow
study=$s/calibration
archive=/home/workdir/blackwood-three-TOsLHmyQ
hp=/home/workdir/blackwood-hp-DGLoiItw
work=$(mktemp -d /home/workdir/blackwood-fit-XXXXXXXX)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$s/spatial/aso.sha256"
cargo build --locked --release
cp target/release/wepp-forest-rs "$work/model"
bash "$study/check-zero.sh" "$archive" "$hp" "$work"
.venv/bin/python -B "$study/search.py" "$archive" "$work" "$hp" --simulate
```

[Staging](run.py) checks the full parsed TOML before launching the
[S12 driver](../../20261223_blackwood_diagnosis/spring/replay.py).
The driver uses 44 hill workers and 12 routing threads per job,
overlapping routing with the next hill batch. Omit `--simulate` to
recompute the search from completed runs. Retain every directory,
including logs. A failed job requires investigation before a clean
retry. Never use an incomplete history in the ranking.

The search checks the file set and contents against S12 for each mode,
verifies 601 deck hashes, and records the hashes of the executable, the
input tree, the concatenated pass digests in hill order and the daily
outlet CSV. It reuses the S8 scoring functions and checks the outlet
calendar, sediment ledger and interval water bound. Binary hashes
depend on toolchain and build environment.
