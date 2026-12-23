# S13 · Did water go missing from the snow ledger?

[Blackwood study](../package.md) · [S12 controls](../../20261223_blackwood_diagnosis/calibrated/methods.md) · [Inputs](../../../../tests/fixtures/snow.md)

**December 23, 2026.** The largest full-history imbalance on any of the
seven hills was 0.000070 mm or less in distributed (D) and 0.00620 mm or
less in standard (S). Water can stay in the pack during a warm storm even as
snow depth falls. Neither an omission nor a reporting discrepancy accounts
for the large differences from Ward Creek.

## Retention during warm storms

[Daily comparisons](retention.csv) give opening and closing states in both
modes. On H195 the CLIGEN minima on December 29–31, 1996 were 0.8, 2.4 and
2.4 °C. No precipitation crossed midnight on those dates. For January 8,
2017 the minimum was 0.8 °C. Each of these days had an existing pack.
Both modes gave the following values at the precision shown.

| H195 interval | Received P (mm) | RM (mm) | SWE (mm) | Depth (m) | Bulk density (kg/m³) |
|---|---:|---:|---:|---:|---:|
| Dec 29–31, 1996 | 212.28 | 0 | 344.40 → 556.68 | 1.875 → 1.698 | 183.71 → 327.87 |
| Jan 1, 1997 | 212.40 | 231.51 | 556.68 → 537.57 | 1.698 → 1.536 | 327.87 → 350.00 |
| Jan 8, 2017 | 192.60 | 0 | 257.90 → 450.50 | 1.616 → 1.554 | 159.56 → 289.96 |

**Interpretation.** In [the winter routine](../../../../src/continuous/winter.rs#L212-L299)
the modeled melt potential depends on radiation, air, wind and rain heat.
When the daily midpoint permits melt, the pack can shorten while holding
the water in a denser pack. Rain also fits into the remaining capacity below
350 kg/m³. At that density additional liquid can escape. RM measures the
actual release plus through-rain before interception. December 29–31 and
January 8 show net retention of all incoming water. January 1 released
19.11 mm more than arrived. Even on December 31, H14 and H16 reached
350 kg/m³ and released 17.75 and 20.96 mm respectively. Daily outputs
identify net retention and release but do not resolve hourly potential
melt, separate fresh snow from retained rain, or measure liquid fraction.
These histories establish the state change only. Its physical validity
requires independent phase and drainage observations.

## Clock and balance checks

Read January 1, 1980 through December 31, 2025 continuously, including
spin-up. These are the archived S12 runs of `fd74808543b620dd1bed8b90b78678e1c182919e`
at the calibrated ×1.20 forcing. Match 16,802 dates by calendar year and
Julian day, with 26 OFEs in each mode. Check each OFE before aggregating
depths by WAT area. The [ledger](totals.csv) covers the full history,
separate from the 1982–2025 observation period.

- Reconstruct the receiving day independently from CLIGEN source depth
  and duration, [generated start](../../../../src/continuous/solar.rs#L210-L242),
  [winter dispatch](../../../../src/continuous/driver.rs#L628-L638) and
  [midnight split](../../../../src/continuous/winter.rs#L94-L140).
  Received P equals the part delivered today plus any tail from yesterday.
  All 873,704 OFE-days matched WAT P exactly at its binary32 precision.
  Between 253 and 273 dates per hill sent water into the next day, none
  at the end of 2025. H195 on February 17, 1986 received 161.227 mm from
  175.080 mm generated plus 108.703 mm incoming less 122.556 mm deferred.
  Every positive storm exceeded the 0.1 mm source threshold (minimum
  0.24 mm). Even a smaller tail from an accepted source counts. Omitted
  precipitation was therefore zero.
- Difference WAT SWE from the preceding close on each OFE, initialized
  bare. The signed residual is opening SWE + received P − omitted P − RM
  − closing SWE. Irrigation and WAT frozen soil water are zero throughout.
  Never include soil ice in SWE. The largest absolute hill residual divided
  by total received P over 46 years is below 6.96 × 10⁻¹⁰ in D and 8.34 × 10⁻⁸
  in S. These are bounds on signed totals. The ledger also gives the sum
  of absolute daily hill residuals. Individual days can exceed 10⁻⁷ relative
  error. For example, S H210 OFE 1 on May 11, 2017 closed at 2,534.340576
  mm from 2,534.342773 mm with zero P and RM. This 0.002197 mm residual
  spans nine binary32 steps at that stock. S updates the pack in binary32,
  D in binary64. Both publish daily WAT water components through binary32.
- Decode [HBP 2.2 states](../../../../src/continuous/hbp.rs#L94-L163),
  skipping common-year padding. Field 200 depth in m times field 201
  density in kg/m³ gives SWE in mm. For the hill bulk density, divide
  area-weighted HBP SWE by area-weighted depth, blank on bare days. D
  narrows depth, density and WAT SWE separately to binary32. S calculates
  WAT SWE using a product and two unit conversions in binary32. For unit
  roundoff *u* = 2⁻²⁴, allow three roundings plus half a depth quantum,
  `WAT × ((1 − u)⁻³ − 1) + density × 0.5 × 10⁻⁹ m`. Every HBP product
  agreed within that bound. No unexplained clock or state mismatch emerged.

[OFE extremes](extremes.csv) retain signed errors and operands. The largest
absolute daily residual in D was 0.000229 mm (H210 OFE 2, June 11, 1995).
The largest HBP minus WAT difference was +0.000345 mm (D H210 OFE 2,
April 26, 2017, 2,496.471537 vs 2,496.471191 mm).
[Paired hill maxima](paired.csv) show no difference in whether P, SWE
or RM was positive. The largest SWE difference was on H210 on April 22,
1993 (D 1,640.00336 vs S 1,640.01129 mm). The largest RM difference was
there on April 13, 1993 (2.44554 vs 2.43618 mm).

## Reproduce from the retained archive

Use the [analysis environment](../../../python.md). The script checks both
modes against S12 pass hashes and the distributed WAT hashes against the
fixture manifest. It uses the [S8 binary index layout](../../20261222_s8_blackwood/calibration/turnover.py).
The portable WAT extracts alone lack HBP depth and density and the standard
histories. Point the first argument to the archived `P25/full` directory
containing `distributed/hills` and `standard/hills`.

```sh
study=docs/work-packages/20261223_blackwood_snow/balance
out=$(mktemp -d)
.venv/bin/python -B "$study/extract.py" /home/workdir/blackwood-three-TOsLHmyQ/P25/full "$out"
for name in totals extremes paired retention; do cmp "$study/$name.csv" "$out/$name.csv"; done
```

The same command writes the 14 daily hill series (`D195.csv`, `S195.csv`,
etc.) to scratch for the observation comparisons. Depth is in m, density
in kg/m³, temperatures in °C and water in mm. In the event file `tail`
is outgoing and `p` is received.
