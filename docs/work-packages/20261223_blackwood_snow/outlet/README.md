# S13 · From liquid supply to Blackwood Creek

December 23, 2026 · [Review package](../package.md) · [S12 controls](../../20261223_blackwood_diagnosis/calibrated/methods.md)

**Most of the seasonal error is present at the hillslope toes.** In
November–December, distributed (D) lateral export alone exceeds the entire
observed flow by 55.01 mm on average. In April–July, D supplies 893.76 mm
of liquid, draws down soil water by 145.64 mm and loses 366.36 mm to ET.
Only 673.84 mm reaches the channels, against 877.70 mm observed at the
gauge. Net routing and channel exchanges change that delivery by −0.16 mm.
The standard (S) control gives the same seasonal signs.

## Seasonal attribution

[Means](means.csv) of [individual years](years.csv) for 1982–2025.
All depths here and below use the common hillslope area of 26,579,114.31 m²,
including the gauge volume. The contributing area in the model is 8.12%
smaller than at USGS 10336660. No area correction was applied.
RM is rain plus melt before interception. Net route is outlet minus
hill delivery. A positive error means excess discharge.

| Period | D RM | Δsoil | ET | Surface | Lateral | Base | Net route | Outlet | Gauge | D / S error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nov–Dec | 323.45 | +116.70 | 58.42 | 18.36 | 127.56 | 1.66 | +0.16 | 147.73 | 72.54 | +75.19 / +75.45 |
| Jan–Mar | 459.79 | +52.32 | 121.06 | 37.19 | 245.39 | 3.54 | +1.85 | 287.96 | 206.51 | +81.45 / +81.78 |
| Apr–May | 589.57 | +29.92 | 181.44 | 78.86 | 296.15 | 2.54 | −0.54 | 377.01 | 540.54 | −163.54 / −162.37 |
| Jun–Jul | 304.20 | −175.56 | 184.92 | 98.68 | 195.26 | 2.36 | +0.37 | 296.67 | 337.15 | −40.48 / −41.71 |

D exceeds the gauge in 40 of 44 Nov–Dec periods and falls short in 40
of 44 Apr–Jul periods. The middle halves of the signed annual differences
for these periods span +36.23 to +108.71 and −309.42 to −106.48 mm.
Excluding estimated gauge means and native peak flags leaves +55.08 and
−199.74 mm per year respectively, summed over the retained dates only
(44.1 and 118.9 days per year). These are incomplete periods. Preserve the
full record as primary. Full discharge over all months totals 51,118.87,
51,126.96 and 52,388.12 mm for D, S and gauge. Opposing seasonal errors
largely cancel.

## Storms and recessions

[Event totals](events.csv) use the package windows, five S9 two-day
windows and one extension through the preceding wet day in April.
[Daily evidence](daily.csv) includes the prior week, event, following
week, first scored day and [extremes](audit.csv). In the table, the last
two columns give errors on days 1–2 and 1–7 **after** the indicated
period. They overlap. New RM can enter during either window. None of
the indicated wetting intervals has a flagged date.

| Window | D RM | Δsoil | Surface | Lateral | Net route | D / S outlet | Gauge | D error next 2 | Next 7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Dec 29 1996–Jan 4 1997 | 331.49 | +62.99 | 138.75 | 122.88 | −0.20 | 261.71 / 262.28 | 491.54 | −3.70 | −8.39 |
| Nov 6–12 2002 | 311.29 | +210.54 | 20.19 | 73.46 | −0.41 | 93.32 / 93.03 | 3.87 | +7.77 | +15.20 |
| Dec 31 2005–Jan 1 2006 | 146.75 | −22.08 | 99.14 | 68.18 | +10.20 | 177.60 / 174.58 | 147.37 | +13.51 | +19.85 |
| Nov 29–Dec 1 2014 | 65.15 | +49.87 | 0.16 | 13.29 | −0.53 | 13.00 / 13.03 | 1.34 | +22.08 | +48.64 |
| Jan 8 2017 | 0 | −5.40 | 0.29 | 3.95 | +0.09 | 4.37 / 4.32 | 64.89 | −50.96 | −59.60 |
| Apr 7–8 2018 | 66.19 | +40.12 | 1.12 | 19.55 | −0.97 | 19.77 / 19.49 | 81.56 | −9.80 | −33.12 |
| Oct 24–25 2021 | 323.89 | +236.84 | 39.55 | 44.41 | −10.98 | 73.00 / 74.56 | 31.94 | +44.79 | +49.52 |

- **First discrepancy.** On January 1, 1982 the gauge was 1.444 m³/s,
  D 3.911 and S 3.856. D opened with 462.97 mm of soil water, received
  32.22 mm entirely into SWE and exported 11.11 mm laterally. There is
  no matching basin soil observation to identify the cause.
- **Missing flood water.** The December 1996 week first turns low on
  December 30. D stores all 70.87 mm in snow and passes 5.84 mm through
  the outlet versus 16.38 observed. January 1, 1997 has the largest daily
  miss, D 77.19 and S 73.80 versus 184.10 mm. Even with 212.25 mm RM that
  day, D gains 123.56 mm of soil water. On January 8, 2017 all 192.11 mm
  of P goes to SWE. Most outlet water then comes from prior stores.
- **Excesses.** On November 8, 2002 lateral delivery alone is 22.34 mm
  against 1.60 observed. The following week after the event has just
  1.53 mm RM but 15.42 mm lateral. In contrast the week after December 1,
  2014 receives another 140.46 mm RM. In October 2021, 11.85 mm of reach
  storage builds in the first two days and 10.91 mm drains in the next two,
  alongside 33.18 mm of new lateral export.
- **Timing.** December 30, 2005 has the largest daily D−S outlet difference,
  66.11 versus 71.94 mm for 154.68 mm RM in both. The next day D exceeds
  S by 4.80 mm. The [S9.3 schedules](../../20261223_blackwood_diagnosis/storm/README.md)
  cut the 48-hour half-hour RMSE from 41.67 to 12.91 m³/s in this flood,
  while centered weekly bias increased from +33.9% to +43.4%. Timing cannot
  be scored by crest alone.
- **Spring storage.** On April 5, 2018 D was already low, 0.94 against
  7.31 mm. On April 6 and 7 similar RM (52.24 and 52.85 mm) went into
  soil gains of 48.67 and 42.42 mm. April 7–8 RM alone is below gauge
  volume. Extending to April 6–8 gives **118.43 mm RM against 105.21 mm
  gauge**, yet D/S store 88.79/89.48 mm in soil and discharge just
  21.83/21.53 mm. The network subtracts only 1.05/1.10 mm. On April 7–8
  the [archived infiltration trace](infiltration.csv) shows D gross entry
  63.75 mm including 0.56 mm reinfiltration and 0.43 mm returned from soil.
  Gauge water can include older snow and groundwater. This identifies a
  sensitive storage path without establishing the correct infiltration rate.

[Recessions](recession.csv) use the 45 [S12 spells](../../20261223_blackwood_diagnosis/drainage/methods.md)
outside observed top-20 weeks in November–December. Lag 0 is the last
input date. Lags 2 and 7 sum days 1–2 and 1–7 of zero RM in all three
models. Snow can still accumulate. D starts at 2.82 mm versus 0.73 mm
observed on average, then delivers 4.04 versus 1.32 mm in two days and
8.76 versus 4.02 in seven. D loses 15.33 mm soil water in seven days,
including lateral export of 8.04 mm and ET of 6.87 mm. Median individual
day-seven to day-zero discharge ratios are 0.523 D, 0.524 S and 0.848
observed. Omitting whole spells with any estimate or native flag leaves
23 spells and seven-day errors of +2.35 D and +2.31 S. Excess discharge
can coexist with a faster fractional decline when the starting level is
high. Field input during these spells is unknown.

**Review priority.** Check observed soil wetness and contributing area
before the April 2018 storm, alongside in-basin melt and baseflow evidence.
Use the November excesses and January deficits to constrain both directions
of response. The [conductivity controls](../../20261223_blackwood_diagnosis/drainage/conductivity/README.md)
show the cost of delaying lateral flow across all events.

## Accounting and reproduction

Use the [project analysis environment](../../../python.md) at the repository root.
The archived calibrated histories start January 1980 at Rust `fd748085`,
with 601 hills, 2,335 OFEs, 315 channels and outlet 916. [basin.py](basin.py)
reads existing D/S ledgers and Parquet outputs only. The optional last
argument adds the saved [S9.3](../../20261223_blackwood_diagnosis/storm/methods.md)
generated controls from the equivalent Rust source (study revision
`41cb7ccf`). No alternative schedule enters these budgets.

```sh
p=docs/work-packages/20261223_blackwood_snow/outlet
out=$(mktemp -d)
.venv/bin/python -B "$p/basin.py" /home/workdir/blackwood-three-TOsLHmyQ "$out" \
  --s9 /home/workdir/s93-1mMmBWLE
for f in "$p"/*.csv; do cmp "$f" "$out/${f##*/}" || exit 1; done
```

Amounts are mm except columns ending in `_m3`. Daily gauge mean × 86,400 s
gives volume. Flags become counts in totals. Clean errors exclude both
flags. CSV retains up to 12 significant digits. Compute differences before
selection on the complete year/Julian-day calendar. `open_` stocks use the
preceding close and `d_` is closing minus opening. The audit gives dated
signed values at absolute maxima for each mode and at maximum separation,
plus scored totals for fluxes.

1. [S12 ledgers](../../20261223_blackwood_diagnosis/calibrated/water.py)
   sum area-weighted WAT stocks and fluxes and terminal PASS volumes.
   `snow_rem` = received P − RM − ΔSWE includes omissions and rounding.
   `hill_rem` = RM − Δplant carry − Δsoil − ET − deep − surface − lateral.
   Tile, hillslope ice and groundwater seepage are zero. `pass_delta`
   compares terminal surface plus lateral against WAT, within 0.000001 mm
   daily. Internal runon cancels. Count base once in delivery.
2. Distributed mobile, retained and in-transit stocks are absent in WAT.
   January 1, 1997's +4.87623 mm hill remainder matches their combined
   increase. Check all 601 deck and pass hash pairs across the S9 and S12
   manifests, then read generated rows by hill, OFE, year and Julian day.
   For these 20 days the maximum absolute remaining WAT difference after
   those stocks is 0.00000211 mm. The S9 surface balance is RM minus net
   interception, entry, terminal surface and those three stock changes,
   plus returns. Soil balance is entry minus returns, terminal lateral,
   deep, soil gain and the net soil debit (`soil_et` = ET + Δcarry − net
   interception, which can be negative
   when [unevaporated residue water](../../../../src/continuous/uptake.rs#L101)
   credits the upper layer). Both trace residuals stay below
   5 × 10⁻¹³ mm. Other dates and S lack these direct entry records.
   Keep the signed WAT remainder separate from infiltration.
3. Groundwater receives deep drainage. With the archived 0.04 daily
   coefficient, [pre-debit storage](../../../../src/continuous/driver.rs#L2447)
   is base divided by 0.04. Subtract today's base for closing storage.
   `gw_rem` = deep − base − Δgroundwater stays within 3.31 × 10⁻⁸ mm/day.
   `base_gap` compares total channel admissions against PASS base.
4. Sum [channel-plane](../../../../src/continuous/channel_water.rs#L327)
   depths × each channel area in `chnwb`. `c_exchange` = Q before reach
   routing − UpStrmQ, positive into routing. `c_toe` = lateral − subsurface
   runon. `c_rem` = channel RM − ET − deep − Δliquid soil − Δice − exchange
   − toe, within 0.00010 mm/day. Keep channel frost distinct from SWE.
   Unmet withdrawal is diagnostic only. `routing_m3` = terminal hill delivery
   + exchange − change in all reach storage (Surf) − outlet 916 from
   `chanwb`, converted to m³. Largest daily magnitudes are 1.282 D and
   1.023 S m³. The archived `reported_routing_m3` sums internal reach
   balances using a different order and precision. Single-precision PASS,
   Q, storage and inlet reporting limit this reconstruction, particularly
   when differencing large internal transfers. It cannot certify a strict
   relative tolerance on low-flow days.
