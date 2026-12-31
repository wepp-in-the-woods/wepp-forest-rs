# S13 · Blackwood against wepp_260430

December 23, 2026 · [Interactive comparison](../blackwood.html) · [Operator review](../package.md#operator-review) · [S12 control definitions](../../20261223_blackwood_diagnosis/calibrated/methods.md)

**All three histories show excess winter discharge and too little spring
water.** The historical Fortran control (F, `dac3c950`) gives a larger
April–July shortfall than distributed Rust (D) or standard Rust (S),
both `fd748085`. F to S includes the whole port and the documented
[historical differences](../../20261223_blackwood_diagnosis/winter-placement/review.md).
Only S to D isolates the distributed switch. The three runs used the
same calibration, including positive precipitation ×1.20, from January
1980. All 16,071 days in 1982–2025 enter the comparison. No holdout.

## Observations and controls

| Measure | Observed | D | S | F |
|---|---:|---:|---:|---:|
| Daily mean discharge, m³/s | 1.003 | 0.979 | 0.979 | 0.981 |
| Daily NSE | — | 0.6195 | 0.6201 | 0.5462 |
| Daily KGE | — | 0.7699 | 0.7712 | 0.7683 |
| April–July volume, mm per season | 877.70 | 673.68 | 673.62 | 651.02 |
| Ward / H195 annual peak SWE, mm | 946.95 | 601.34 | 601.34 | 560.15 |
| Tahoe City Cross / H195 annual peak SWE, mm | 385.13 | 601.34 | 601.34 | 560.15 |
| January 8, 2017 outlet, mm | 64.89 | 4.37 | 4.32 | 4.78 |
| April 6–8, 2018 outlet, mm | 105.21 | 21.83 | 21.53 | 18.46 |

- **Flow.** Use [USGS 10336660 daily means](../../20261223_blackwood_diagnosis/calibrated/daily.csv),
  with modeled volumes divided by 86,400 s. Keep the eight F warning
  dates and USGS estimates. The [S12 scores](../../20261223_blackwood_diagnosis/calibrated/scores.csv)
  include sensitivity checks. F has slightly smaller absolute total bias
  (−2.21% versus D −2.42%) despite larger daily errors. On October 24,
  2021 the gauge read 6.65 m³/s against D 5.93, S 6.91 and F 49.12,
  the largest D–F daily difference. Timing matters even for identical
  climate files. On H210, October 25 P was 232.86 mm in D and 83.28
  in F. Both sum to 89,310.24 mm over the scored record.
- **Snow.** Compare [annual peaks](peaks.csv) on complete water years
  using each series' first maximum, 43 years locally and 41 at CSS Lab.
  F gives lower mean peaks on every pairing. H195's mean absolute peak
  error improves by 30.35 mm against Tahoe when moving from D to F and
  worsens by 40.34 mm against Ward. Neither point represents the basin.
  In [the storm windows](storm.csv), F and both Rust histories store
  none of the H195 precipitation in November 2002 or November 29 through
  December 1, 2014. All three retain 192.60 mm there on January 8, 2017.
  Fortran WAT lacks physical depth and density. The daily temperature
  curves use the common CLIGEN inputs.
- **Conditions.** Keep the station and D selection fixed across models,
  including the [flag, lag and week masks](../snow/methods.md).
  On all seven November–March pairings F also gains less on wet bare
  starts and loses more on dry packed days in aggregate. On the 104
  Ward/H195 bare dates outside the November–December top 20 observed
  weeks, total SWE gain was 596.90 mm observed, 169.95 D and 170.12 F.
  On 682 dry dates the respective changes were +25.40, −1,482.40 and
  −1,360.15 mm. F lacked opening snow on 40 of those dates. The report
  counts any difference in wet status or opening snow presence as an
  F mismatch. Dates remain paired even when earlier states differ.
- **Soil.** The [donor hills](soil.csv) retain the shallow–deep contrast
  of [both Rust modes](../soil/events.csv). April 7–8, 2018 F liquid was
  59.20/59.86 mm at H14/H16, soil gains 4.11/46.48 and terminal delivery
  49.26/7.55. At basin scale on April 6–8, F liquid was 126.28 mm and
  soil gain 101.83, versus 118.43 and 88.79 in D. The [basin windows](events.csv)
  include the next two days and the next seven days, which overlap.
  Actual hillslope delivery and basin liquid input remain unmeasured.

## Physical checks

[Maximum daily differences and totals](audit.csv) · [Seasonal means](means.csv) · [Snow gaps by OFE](gaps.csv)

Difference the continuous SWE and full-profile soil stocks before selecting
dates. All depths are mm over each hill or the shared 26,579,114.31 m² basin.
Use WAT areas for OFE weighting. Count only PASS surface, lateral and base
volumes at the toe. Tile, seep and soil ice are zero. Deep percolation
leaves the soil and feeds groundwater. Net routing is outlet minus terminal
delivery. The signed `unassigned` amount is liquid minus soil change, ET,
deep, surface and lateral exports. It includes unreported interception
carry, temporary storage and any other discrepancies. The F mean is
−6.51 mm/year. Do not equate this with Rust residuals after carry.
The audit uses m³/s for daily discharge and m³ for full discharge totals.
SWE stocks have no summed total.

**Keep the F snow balance discrepancy open.** Reported P minus RM minus
SWE change averages +2.23 mm/year across the basin. Of 417,846 scored
OFE-days across the seven hills, 322 exceed the combined 0.02 mm rounding
allowance of four fields printed to hundredths. H14 accounts for 114,
H16 for 183 and H417 for 25. The first and largest is June 18, 1982,
Julian day 169, H417 OFE 2. SWE fell from 317.79 to 270.34 mm while P
and RM both read 30.48 mm. The unexplained +47.45 mm on half the area
becomes +23.725 mm over H417. D there opened at 165.60 mm, received
30.48, released 52.98 and closed at 143.10 mm over the hill.

This is a discrepancy among printed quantities. The archive alone cannot
distinguish reporting from an internal transfer or loss. Retain the
published RM, flag the discrepancy and check reporting against internal
fluxes before attributing a mechanism. The 260430 outputs remain a
historical comparison. The [observation inventory](../observations.md)
and paired in-basin measurements remain priorities for review.

## Reproduce

The [manual check](../snow/methods.md) invokes [compare_forest.py](compare_forest.py)
after the Rust extracts. It checks [source hashes](sources.csv) by comparing
the regenerated manifest, verifies each PASS against the native manifest
and checks the seven climate files byte for byte. The [S12 reader](../../20261223_blackwood_diagnosis/spring/extract.py)
checks every native OFE, year and Julian day. The archive's `260430`
points to `F25/p120_t15`. Basin totals use the S12 `F.csv` assembled from
all 601 hills. Mean P, liquid, ET, deep and delivery reproduce the
[S12 totals](../../20261223_blackwood_diagnosis/calibrated/water.csv).
The following commands repeat only the extension and report after a full
check with the same scratch directory.

```sh
s=docs/work-packages/20261223_blackwood_snow
.venv/bin/python -B "$s/forest/compare_forest.py" /home/workdir/blackwood-three-TOsLHmyQ "$out"
.venv/bin/python -B "$s/render.py" "$out/snow" "$out/blackwood.html"
cmp "$s/blackwood.html" "$out/blackwood.html"
```

The scratch `forest` directory also contains four daily snow histories,
annual peaks and stocks, daily selections, spell summaries and seasonal
totals. The report joins them on the original dates, station, hill and
selection keys. The Rust-only report is preserved at `bce6e23d`.
