# Blackwood · November–December lateral flow

December 23, 2026 · [Standalone comparison](drainage.html) · [Methods and reproduction](methods.md) · [Calibrated runs](../calibrated/README.md) · [Anisotropy evidence](literature.md) · [S12](../package.md)

**The excess is concentrated during wetting and the first two days afterward.**
On the 2,556 dates outside the 20 largest observed November–December flood
weeks, 194 shallow hills occupy 34.0% of the modeled area. They receive
34.6–34.7% of modeled rain plus melt and supply 62–65% of hillslope
lateral delivery. After seven days without liquid input their share
falls to 11–13%. The pattern is common to Forest and both Rust modes.

We used Forest 260430 (`dac3c950`) and Rust standard and distributed
(`fd748085`). All use precipitation ×1.20, rain–snow threshold −1.5 °C,
Kcb 0.95 and anisotropy 10 → 25. All histories begin in 1980.
The comparisons use 1982–2025 and USGS 10336660, without refitting.

## What depth means in this deck

[Input horizons](horizons.csv) · [Mapped layers](depth.csv) · [Two examples](examples.csv) · [Hillslope totals](hills.csv)

WEPPpy’s generation rule uses horizon bottom depth, with the higher
ratio through 500 mm. The calibration replaces existing 10s with 25s.
Reclassifying the finished files by depth would also change **550 rows
ending at 200 mm** that currently have ratio 1. A generated 200 mm
boundary can inherit a deeper horizon’s properties. H572 is an example.

In the [production column constructor](../../../../src/continuous/soil.rs),
Forest’s input mapping extends the final horizon before building the
numerical layers. Both Rust modes give identical mapped properties.
All 808 OFEs on the 194 shallow hills have a 400 mm input depth and
**600 mm modeled depth with 25× lateral conductivity through the base**.
Each of the remaining 1,527 OFEs has a mapped depth of 800–1,800 mm
and a bottom multiplier of 1. The label refers to the multiplier on
the bottom layer. Most deeper hills still have 25s above it.

There is a second distinction. **181 shallow hills have zero bed
conductivity**. Their deepest lateral conductivity is 6,750–11,250 mm/h
when saturated. They cover 31.3% of the basin and supply 58.5% of
distributed lateral flow outside observed flood weeks. High lateral
conductivity, limited vertical escape, profile depth and topography
vary together. These runs cannot isolate the anisotropy effect.

## When the models run high

[Volume partitions](volumes.csv) · [Matched recessions](spells.csv) · [Opening stocks](storage.csv)

All volumes below are in million m³ over 44 years. The gauge recorded
47.95 million m³ outside the 20 observed weeks. Net excess includes
both overpredictions and underpredictions.

| Outside gauge weeks | Fortran 260430 | Standard | Distributed |
|---|---:|---:|---:|
| Outlet | 122.71 | 122.73 | 122.88 |
| Lateral delivery before routing | 110.52 | 114.11 | 114.31 |
| Net outlet excess | 74.77 | 74.79 | 74.93 |
| Share of excess on input days and next two days | 93.2% | 94.1% | 93.9% |
| Excess after at least seven days without liquid input | 0.32 | 0.50 | 0.53 |
| Excess after also excluding each model’s 20 largest weeks | 62.19 | 63.29 | 63.55 |

All three exceed the gauge in 42 of 44 years on the outside dates.
Removing the union of all four top-20 sets leaves 2,494 days and positive
excess in 41 years. Counting from precipitation alone puts 83–84% of
the excess in the same three-day interval. Each model’s own rain-plus-melt
calendar gives 92–93%. Dropping gauge estimates and flagged native dates
gives 96–97% on the common rain-plus-melt calendar.

In 45 paired spells across 33 years with seven successive days of zero
modeled rain plus melt, median day-seven discharge divided by starting
discharge was 0.848 observed, 0.561 Fortran, 0.524 standard and 0.523
distributed. Distributed entered at a median 0.441 m³/s against 0.130
observed. By day seven those medians were 0.185 and 0.102 m³/s.
The models entered high and declined faster. The near-zero **net**
error over all long dry periods hides errors of both signs.

Stored water still matters. On distributed dates outside the upper
quartile of three-day liquid input, that input averaged 2.54 mm for
drier opening soils and 2.67 mm for wetter ones. Daily lateral flow
averaged 0.34 and 1.50 mm respectively. The timing partition cannot
distinguish newly arrived water from older water displaced by a pulse.

## Which layer is draining?

[All 1,202 pass checks](audit.csv) · [Terminal withdrawals](donors.csv) · [Daily ledger](flows.csv) · [Shallow contributions](shares.csv)

Both Rust replays reproduced every calibrated binary hillslope pass
byte for byte. The largest absolute mismatch between summed hourly
debits and reported daily OFE lateral depth was 0.000221 mm in standard
and 0.000031 mm in distributed. In each mode only H166, H196, H380 and
H599 reached the stock cap. These are single-OFE hills 2.1–6.4 m long.
There were 55,733 and 55,584 such hourly calls respectively, out of
150,411,360 November–December calls per mode. All lateral delivery from
those four hills combined was just 0.061% of the outside-week total.

The important difference is **how often the bottom drains on its own**.
Outside the gauge weeks, 72.9% of the shallow group’s lateral delivery
in both Rust modes occurred when only the bottom layer contributed.
For the deeper group that share was 14.5–14.6%. Across all hills,
distributed withdrew 51.2% from the bottom and 48.8% from upper layers.
On November 8, 2002 the bottom share fell to 30.1%. High flows also
involve the upper layers.

For each hill’s last OFE, evaluate the [single-layer formula](methods.md#hourly-check)
below capacity with no frozen water. The median uncapped fraction of
excess requested per hour was **9.61%** for the shallow group and
**0.062%** for the deeper group. These are unweighted medians of
hydraulic coefficients. The difference also reflects slope, OFE
length, conductivity and storage. It is not a measured recession rate.

## November 6–12, 2002

[Daily cases](cases.csv) · [Profile budgets](profiles.csv) · [Hourly traces](hours.csv)

November 8 gives the largest positive daily outlet error outside observed
weeks in all three runs. Gauge discharge was 0.493 m³/s. The week has
no estimated observations. Entering snow water and ice were zero on
November 8 and all models received 121.16 mm of liquid that day.

| November 8 | Opening soil, mm | Surface, mm | Lateral, mm | Outlet, m³/s |
|---|---:|---:|---:|---:|
| Fortran 260430 | 147.54 | 43.83 | 5.03 | 15.04 |
| Standard | 144.98 | 11.83 | 23.05 | 9.95 |
| Distributed | 145.27 | 13.89 | 22.34 | 10.41 |

The shallow hills supplied 98.5% of Rust lateral flow on November 8.
Across the week they supplied 91.5% for Fortran and 94.6% in both Rust
modes. Below, depths use each group’s **own** area for distributed Rust.

| Hills | Liquid, mm | Soil gain, mm | Lateral, mm | Surface, mm | ET, mm | Deep, mm |
|---|---:|---:|---:|---:|---:|---:|
| 194 shallow | 322.91 | 57.33 | 204.59 | 53.79 | 6.45 | 0.11 |
| 407 deeper | 305.31 | 289.36 | 5.99 | 2.90 | 6.80 | 0.23 |

For the basin, distributed outlet volume equals 93.32 mm versus 3.87 mm
observed over the modeled area. The modeled surface contribution alone
is 20.19 mm before routing. Even a large change in lateral timing would
leave a separate question about supply and runoff generation.

H417 led distributed lateral export on November 8 with 19,462 m³.
Its first OFE delivered 114.76 mm laterally into the second. The second
exported 236.40 mm over its own area, or 118.20 mm over the entire hill.
Counting the first OFE again would inflate the export. The second OFE
withdrew 100.03 mm from the bottom and 136.38 mm from above it.

At hour 15 only the bottom layer conducted. It held 100.47 mm above
wilting before withdrawal, against an 8.61 mm threshold. The isolated
drainage calculation gives 10.28% of this excess per hour and reproduces
the 9.44 mm debit. H572’s corresponding fraction is 0.83%. Both are
conditional rates. Actual hourly demand also depends on which layers
conduct, the hydraulic gradient, geometry and new supply.

## Follow-up on the 200 mm split

The [conductivity experiment](conductivity/README.md) traces the
cover-specific surface adjustment, then separates vertical and lateral
conductivity in three routed trials. Compare the [daily series](conductivity/conductivity.html)
and the [surface-referenced pilot](conductivity/curve.md) before
assigning a depth-dependent ratio.

## Next experiment

**Deferred.** The [internal anisotropy backlog](../../../backlog/20261223-internal-anisotropy.md)
records the decision to retain the current inputs. The following
last-horizon test is a proposal for a future study.

Use a single input change to distinguish the effect of extending high
anisotropy to the base. Restore the original 10 **only on the last
source horizon of the 808 shallow OFEs**, preserving upper 25s and every
other horizon. The same source horizon supplies the extension and part
of the layer above. Keep the 174 nonterminal rows ending at 400 mm
untouched. Replay the complete histories and compare November–December
bias, April–July timing, flood weeks, full-period NSE and KGE, and
lateral versus surface delivery. Check for a switch to surface return
or later release. A smooth taper by depth would be a separate calibration
hypothesis if the controlled change helps. No parameter or solver
change has been adopted.

If a configurable depth rule proceeds, group its opt-in
`use_internal_anisotropy` with its parameters inside
`[inputs.anisotropy]` in the hillslope run file. The current executable
has no such table. The explicit soil-file ratios remain the control.
