# Seasonal exchange and microbial N retention on straw

**Decision** Keep the Rust experiment opt-in. Do not add a permanent
surface sink or select a soil access coefficient from harvest alone.
The two mechanisms have distinct signatures. Retaining turnover N
changes the residue inventory. Access to existing mineral N strongly
changes crop uptake. A third assumption, applying the oilseed rape
fast N fraction to every type of wheat residue, affects the sign of
the leaf response to fertilizer.

## Experiment

[Reproducer](run.py) modifies a fresh archive of Rust
4c071f80a10300f3a75e9056e3267769df7aa243. No changes to either
executable in the working repositories. Base is the
[experimental surface model](../20261212_surface_implementation/package.md).
The following substitutions isolate mechanisms.

- Retain the nonmineral half of microbial turnover N beside unresolved
  turnover C instead of crediting active soil N. Keep the mineral half
  available as ammonium. Store retained N without decay, removal or
  burial for this upper bound only. Check that each day's addition is
  half the turnover and include that stock once in both balances.
- Make a fraction of existing top-layer nitrate and ammonium accessible
  each day. Leave newly mineralized N available. Use constant fractions
  in the assays. On hillslopes also test the existing daily temperature
  and moisture activity factor as the accessible fraction. This affects
  donor access while the physical model still controls substrate loss.
- Compare fast N shares of 0.71 and 0.39 with fast C fixed at 0.39.
  The second option gives both fractions equal C:N. Keep efficiency
  0.4, microbial C:N 8 and turnover 0.022/day throughout.

The [assay](assay.rs) runs the surface reaction with measured dry
matter endpoints interpolated linearly from the initial stock. Set
initial N to one and initial C to measured C:N in these units. Soil
organic N receives transfers but has no subsequent reaction here.
Mineral inputs use the nitrate pool as a common donor in the isolated
balance. There is no gas loss, leaching, crop competition or tracer.
Check nonnegative donors and total N each day. [Output](assay.csv)
reports N as percent of initial straw N. Net mineral draw includes
changes in the soil active pool. It cannot be compared directly with
gross tracer transfer. The experiment tests N given physical loss and
does not independently predict decay, carbon transport or respiration.

## Winter to summer

Use the [previous no-till observations and supply scenarios](../20261212_surface_field/package.md).
The two dates indicate roughly 91% → 171% of initial N remaining.
At constant activity 0.25 with unrestricted access, the following
results use the same supply in each paired run. Spring adds one initial
straw N unit on day 146. Ample starts with ten units.

| Supply and fast N | Retain | Day 145 | Day 290 | Change in points |
| --- | --- | ---: | ---: | ---: |
| Ample, 0.71 | No | 125.2 | 120.9 | −4.3 |
| Ample, 0.71 | Yes | 136.0 | 154.5 | +18.5 |
| Spring, 0.71 | No | 92.2 | 106.1 | +13.9 |
| Spring, 0.71 | Yes | 95.4 | 123.0 | +27.6 |
| Spring, 0.39 | No | 95.7 | 122.5 | +26.8 |
| Spring, 0.39 | Yes | 97.5 | 136.1 | +38.6 |

Even the last combination explains under half of the estimated
80-point gain. Each spring case is within ±50% at both dates.
In every matched assay, moving dead N leaves the mineral draw, loose
N and live N unchanged. For example, with the spring input and fast
N 0.71 the net mineral draw by day 290 stays at 31.7% of initial N.
Retention changes where that N is counted. The timing of colonization
and fertilizer contact remains unresolved.

## Independent wheat treatments

[Frey, dissertation, chapter 3, pp. 58–64 and Tables 3.1–3.6](https://api.mountainscholar.org/server/api/core/bitstreams/c91e19aa-79f9-47ae-ad8e-95112b3112ce/content)
and the [associated paper](https://doi.org/10.1016/S0038-0717(99)00205-9)
report transfer from soil to surface straw. Use Tables 3.1–3.3 for
inputs and endpoints. Isotope transfer in Table 3.6 provides separate
evidence of soil access. The lab and field results address different
questions.

**Field control.** Initial stem C:N was 187. At 185 days mass remaining
was 73.4% and residue N was 180.2 ± 9.9% of initial N. With ample
supply and fast N 0.71, the base predicts 207.9% at activity 0.25
and 111.7% at unit activity. Retention raises these to 254.1% and
206.0%. Its effect on agreement changes sign across the two activity
assumptions. Neither activity nor ample supply is a measured history.

**Thirty-day comparison.** Initial N was 0.24, 0.38 and 0.99% for
stems, mixture and leaves, with C:N 187, 109 and 41. For 1.5 g of
residue over 150 g of soil, add 10 or 100 mg N/kg to 10.94 mg/kg
initial inorganic N. Use unit activity. Estimate remaining N as
percent dry mass remaining times final divided by initial N concentration.
These products of treatment means are approximations. The low-dose
stem concentration is 0.25% with only one replicate. The superscript
2 in Table 3.3 is a footnote.

| Material | Observed low → high | Base | Retain | Equal C:N |
| --- | ---: | ---: | ---: | ---: |
| Stem | 93.4 → 108.3 | 152.3 → 168.0 | 164.9 → 184.5 | 160.8 → 179.0 |
| Mixture | 101.9 → 144.6 | 130.3 → 152.2 | 146.3 → 169.1 | 135.8 → 171.6 |
| Leaf | 78.8 → 90.9 | 90.5 → 89.6 | 98.8 → 98.7 | 107.1 → 117.3 |

All three columns allow full access and cover 4/6 estimates within
±50%. The base overstates both stem stocks and misses the direction
of the leaf response. Equal C:N gives the correct direction on all
three treatments while overstating stem N. At 1% daily access the
base covers 5/6 but inflates the stem dose response to +54.7 points
against about +14.8. A higher hit count alone would favor this poor
treatment response. Differences include the measured mass loss for
each dose. They cannot isolate a direct fertilizer effect.

## Full hillslope histories

Pinned Forest fixtures 4c46152ccd91a7de8a55fc417b9dbc20814c527e via
replay_wq. Use annual and silage p1 with unchanged soil and sidecars,
OFE 1, 2005–07. [Results](history.csv) include cumulative N uptake,
surface fluxes, final stocks and the largest daily harvest difference
relative to base by year and Julian day. Units are kg N/ha, rounded
to six decimals. The first day breaks ties for identical runs.

| Variant | Annual harvest | Silage harvest | Annual dead N | Silage dead N |
| --- | ---: | ---: | ---: | ---: |
| Base | 12.7983 | 12.0081 | 0 | 0 |
| Retain | 12.7981 | 12.0080 | 6.9375 | 6.7441 |
| Activity access | 15.1571 | 14.0919 | 0 | 0 |
| Both | 15.1571 | 14.0919 | 4.0226 | 3.9172 |
| Fixed 10% access | 15.2885 | 14.2142 | 0 | 0 |

Under activity access annual surface immobilization on 2005 day 61
falls from 0.92846 to 0.24583 and on 2007 day 66 from 1.15303 to
0.20605. The largest annual harvest response is 2006 day 227,
1.869862 → 2.867662. Silage peaks on 2005 day 236, 4.669451 →
5.556420. Similar cumulative harvest with fixed and varying access
masks different daily acquisition. These decks have no corresponding
harvest observations. No fit to legacy harvest was attempted.

## Verification

Run from the Rust repository root with a fresh destination.

```sh
pkg=docs/work-packages/20261212_surface_retention
work=$(mktemp -d)
python3 "$pkg/run.py" ../wepp-forest "$work/results"
python3 "$pkg/check.py" "$work/results"
cmp "$pkg/assay.csv" "$work/results/assay.csv"
cmp "$pkg/history.csv" "$work/results/history.csv"
```

All 16 histories passed the existing nutrient audit and the extended
surface and soil C checks. Maximum absolute surface residual was
2.28e-13 kg/ha or less. Base daily, nutrient and soil C files matched
the previous unmodified runs byte for byte. Every original surface
column matched. Two scratch builds reproduced all 252 assay rows.
[Checks](check.py) also compare prior field and harvest results and
test the partition identities. Four original surface unit tests passed.

**Next action** Test residue-specific early microbial establishment
against the stem, mixture and leaf dose contrasts. Track soil-derived
N separately from recycled residue N and compare it with the paired
tracer evidence. Require a plausible destination and subsequent release
or burial for retained material before proposing a production change.
