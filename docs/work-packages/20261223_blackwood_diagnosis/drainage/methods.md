# Blackwood lateral flow methods

December 23, 2026 · [Findings](README.md) · [Interactive report](drainage.html) · [S12](../package.md)

## Inputs and calendar

We used the [three completed calibrated runs](../calibrated/methods.md)
for `graceful-ratification`. F is Forest 260430 at `dac3c950`. S and D
are the standard and distributed paths in Rust `fd748085`. The linked
protocol records full revisions, digests, pass precision and run files.
The probes use the [same model sources](../package.md#reproducing-the-model-revisions) from the shared commit.
All three use precipitation ×1.20, rain–snow threshold −1.5 °C, Kcb 0.95
and 10 → 25 on 6,901 soil horizons. We left the other 3,085 at 1.
Keep the calibrated channel settings, Forest resistance, hourly soil
balance and complete history from January 1, 1980 through December 31, 2025.
The outlet is 916. We made no fit, forcing substitution or production edit.

[Study code](study.py) takes the previous [daily means](../calibrated/daily.csv)
and the three daily water ledgers produced by [water.py](../calibrated/water.py).
We score 2,684 November and December days in 1982–2025. We retain every
USGS 10336660 observation for the primary analysis. The gauge catchment
is larger than the modeled area. Compare actual volumes directly. To show
a depth equivalent, divide **both** volumes by the modeled hillslope area
of 26,579,114.31 m². Daily m³/s times 86,400 gives m³.

- Rank the largest 20 or 50 daily means within these months. Require a
  complete seven-day window before ranking and at least seven days between
  centers. Keep only the November and December parts of each centered week.
  The observed centers and primary volumes must reproduce the
  [earlier split](../calibrated/season.csv). The union check removes
  the independently ranked weeks from all four series on a common calendar.
  Model-only weeks may include genuine floods. This is a sensitivity
  check on peak timing and selection.
- Count uninterrupted days since positive basin WAT RM in **any** model
  on the continuous calendar. RM is reported rain plus melt before
  infiltration. Any trace counts, including melt without precipitation.
  Repeat on each model’s own clock, on precipitation alone and after
  dropping estimate or native peak flags. A zero refers to reported
  water at file precision. A lag cannot identify water age.
- [Volumes](volumes.csv) sum modeled minus observed volumes with signs.
  The share column always divides by that model’s original outside-20
  net excess. The viewer recomputes the denominator for each selected
  subset. The route term is outlet minus total hillslope delivery,
  including storage, timing, exchanges and reporting differences.
  It does not separate channel processes. Total delivery includes surface,
  lateral, groundwater and zero tile flow. Deep percolation is distinct
  from groundwater discharge.
- [Spells](spells.csv) use the last input date and the first seven
  consecutive days without input. Require all eight dates to fall in
  November–December and outside observed top-20 weeks. Use each spell
  once. Compute discharge ratios within spells before taking the median.
  Do not assume these dates were dry in the field.
- [Storage](storage.csv) groups outside days by the upper quartile of
  three-day liquid total ending that day and the median of soil water
  **before** that three-day interval. Cut points come from each model’s
  own dates, without using the errors. Adjacent intervals overlap.
  These are descriptions of the simulations with no independence claim.
  [Cases](cases.csv) includes the largest positive and negative daily
  errors, largest lateral depths and largest lateral minus gauge depths
  outside observed weeks, plus November 6–12, 2002. Water quantities
  are mm, including equivalent gauge and outlet depths.

## Locating lateral delivery

[Profiles](profiles.py) reads all 601 hill histories in each model. Match
year, Julian day, OFE order and areas. Use lateral volume from the daily
pass at the last OFE. Adding successive local OFE outflows would double
count transfers. The sum across sites must recover the daily basin ledger.
The shallow group has 400 mm input profiles with deepest ratio 25.
The other profiles end deeper with ratio 1. These class labels are
constant within each hill. In [profiles.csv](profiles.csv), `sealed` is
the overlapping zero-bed-conductivity subset of the shallow group.
Opening volume is the mean opening stock on the selected days. Change
is the sum of closing minus opening stocks, including disjoint dates.
[Hills](hills.csv) reports the outside-20 period and November 8, 2002.
Entries for individual groups in [shares.csv](shares.csv) are depths
over **all** hillslopes for comparison with whole-basin fluxes.

[The mapping probe](depth.rs) calls both Rust versions of
`Column::new` on every calibrated OFE. For diagnosis only, construct a
second column after setting each source ratio to 1. Divide the two
mapped lateral conductivities to isolate anisotropy. Dividing by vertical
conductivity would mix this effect with the different averaging rules
across material boundaries. The unit reference is only a property
calculation. It supplies no water and produces no hydrograph.
[Depth statistics](depth.csv) give layer bottom depths, the final mapped
depth, multiplier and horizontal saturated conductivity. The source
[histogram](horizons.csv) uses final run files. The local WEPPpy tree
at `ef5fa09b` shows the generation convention in
`wepppy/wepp/soils/horizon_mixin.py::_computeAnisotropy` and a
property-preserving split in `horizon_boundary.py`. The archived
decks determine which values were actually used.

[The observer](observe.py) sums the actual hourly layer debits in
`Column::drain_hourly` in a scratch archive. [The audit](layers.py)
requires the SHA-256 of every complete HBP to equal its archived value.
Compare daily debits to WAT latqcc on each OFE and terminal volume
to PASS sbrunv. The budget is 32 single-precision epsilons relative
for 24 hourly accumulations, arithmetic and output conversion.
Use the driver’s single-precision area and retain the preceding study’s
0.1 m² area comparison against WAT geometry. No small flows are excluded.
Count positive requests equal to the stock cap, including exact ties.
The [audit table](audit.csv) gives counts for all OFEs and hydraulic
properties for the terminal OFE.

In [donors.csv](donors.csv), ratio 0 means both profile groups combined.
The bottom debit is water actually removed from the last layer.
During hours when the bottom alone supplies the entire wet and conducting
depth, the ledger also records that volume separately as `sole`.
Mixed-layer demand uses aggregate transmissivity and top-down withdrawal,
so a debit is not generally the contribution to demand. All three
depths in [flows.csv](flows.csv) are on the basin area. Outlet and
observations are in m³/s. Other water columns are mm. Rust HBP volume
and WAT lateral depth have single-precision reporting, even for the
distributed solve. Fortran PASS uses five significant digits and WAT
depths usually have two decimal places. CSV summaries use up to 12
significant digits and the viewer rounds daily data to seven decimals.

## Hourly check

[Event code](event.py) uses the [existing layer observer](../lateral/availability/code/observe.py)
for H417 and H572. The [hours](hours.csv) cover November 6–12, 2002
in both Rust modes. Each hour ends at the indicated time, 1 through 24.
Input includes subsurface runon. Above and base are upper and bottom
withdrawals. Opening, pre-withdrawal, closing, threshold and capacity
are bottom liquid above wilting in mm. Length and layer thickness are m,
slope is dimensionless and lateral conductivity is mm/h. Check each
layer’s inputs, vertical transfers, evaporation during the update, debit,
return and closing stock. End-of-day plant operations can follow the
last recorded hour. Both H417 OFEs have equal area. Verify incoming
subsurface runon from the first against its local debit.

With only the unfrozen bottom layer contributing, below capacity, the
fraction of excess released per hour before capping is

$$
r = \frac{3600 K_{\mathrm{lat}}\,\Delta z\,\sin(\arctan S)}
              {L\,(U-T)}.
$$

Here K is in m/s, layer thickness, OFE length, upper limit U and
drainage threshold T are in m. Multiply the excess above T by
the smaller of 1 and r. We checked this against eligible isolated hours
in both traces. This coefficient describes one fixed state. It does
not predict the integrated response to parameter changes.

## Reproduction

Use the [project Python environment](../../../python.md) with the
analysis dependencies. Run from the repository root using an existing
[calibrated archive](../calibrated/methods.md) containing F.csv, S.csv and
D.csv, or recreate them using the linked run protocol. The replay is manual.
Use fresh scratch storage for the instrumented builds and passes.

```sh
set -euo pipefail
g=$PWD/docs/work-packages/20261223_blackwood_diagnosis/drainage
p=$PWD/.venv/bin/python
w=/home/workdir/blackwood-three-TOsLHmyQ
l=$(mktemp -d /home/workdir/blackwood-drainage-XXXXXXXX)
out=$l/results
"$p" -B "$g/study.py" "$w" "$out"
"$p" -B "$g/profiles.py" "$w" "$out"
bash "$g/depth.sh" "$w" "$l"
"$p" -B "$g/depth.py" "$w" "$out" "$l"
bash "$g/event.sh" "$w" "$l"
"$p" -B "$g/event.py" "$l" "$out"
bash "$g/build.sh" "$l"
"$p" -B "$g/replay.py" "$w" "$l" 42
"$p" -B "$g/layers.py" "$l" "$out"
"$p" -B "$g/render.py" "$out"
```

The completed scratch directory on forest is `$w/drainage`.
[Browser checks](browser.py) use Playwright against the published copy.
Pass the local Chromium executable as the first argument if needed.
