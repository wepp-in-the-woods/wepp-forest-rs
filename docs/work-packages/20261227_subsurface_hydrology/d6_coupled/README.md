# D6 · Discharge reconstruction on variable slopes

27 December 2026 UTC · [Interactive comparison](../d6/lateral-flow.html#faces) · [Campaign decision](../package.md#current-handoff) · [Face equations](../d6_face/methods.md) · [Original OFEs](../d6/README.md)

**Retain discharge reconstruction for investigation.** It supports varying grades without a slope tolerance. In all five full-history pairs it reduced the magnitude of the signed mean annual spacing difference in delivery and ET. It also increased the largest daily runoff difference on Blackwood 101 and the annual lateral difference on both short Cedar hills. Keep the local analytical fallback. The field evidence does not justify adopting the method yet.

See the [subsequent diagnostic follow-up](../d6_diagnostic/README.md) for the January 2 storm maximum, crossed profiles, shorter grid increments and the Blackwood 61 reader test.

## What varies across a face

The [scratch driver](compile.py) inserts the [tested face](../d6_face/face.rs) from 0a429a26 into the synchronized 22a06dae experiment. Each column uses its own actual grade, area, activation storage, lateral rate and capacity. The method compares **volumetric discharge** at three simultaneous openings and projects differences back to equivalent mobile depth at the center. Neighbor travel times set the spatial weight. Only the central analytical calculation can debit water. It still competes with vertical drainage and receives already accepted upstream supply. A gradient in water depth at constant discharge gives zero correction. This distinction matters even at constant slope if conductivity varies.

There is no slope bin, ratio cutoff or change to conductivity. The comparison arm requires identical layer layout, area and layer rate tuple and restricts the local correction to kₕ Δt ≤ ½. In the discharge arm the bound on the relative correction decreases continuously above ½ and becomes zero at one. The analytical cascade also handles an edge, differing depth layouts or a zero transport rate. Limiting can give zero correction at a local extremum. Neither arm stops the whole hillslope at a fast face. Retain the [original failures](../d6/plan.md) separately. A new nonlinear conductivity law would need its own derivative bounds.

The [first-hour screen](../d6_face/README.md) found 70,349 eligible positions among 71,485. That statistic describes the opening sample only. The coupled runs also encounter dry hours, frost and changing receiver space. Their measured outcomes are the relevant comparison.

## Coupled evidence

The [run inventory](records.csv) covers 40 complete distributed histories on five selected hills plus two separately labeled 1980 checks on Blackwood 61. The five include two high-rate Blackwood cases, a lower-rate flood case and two short Cedar profiles with relatively cheap additional refinement. This is a diagnostic sample. Preserve the source profiles, all climate and management controls, partial soil, source hydraulics, common surface thaw and identical forcing from January 1980. Score 1982–2025 at Blackwood and 1982–2002 at Cedar. Calendar years 1980–1981 and Cedar 2003 still enter the [complete-history extremes](changes.csv).

The following [mean annual changes](means.csv) are discharge reconstruction minus equality, both at 1 m target and 8 intervals/hour, in mm/year. Delivery sums surface, lateral and groundwater exports. Basal leakage is an internal transfer to groundwater.

| Hill | Surface | Lateral | Groundwater | Delivery | ET |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blackwood 101 | −0.010 | +3.898 | −0.094 | +3.795 | −3.843 |
| Blackwood 161 | +0.365 | −0.231 | 0 | +0.134 | −0.134 |
| Blackwood 561 | +7.876 | −7.614 | 0 | +0.262 | −0.264 |
| Cedar 381 | 0 | +12.396 | −11.264 | +1.131 | −1.490 |
| Cedar 681 | 0 | +4.623 | −3.129 | +1.494 | −1.292 |

### Does the grid matter less?

[Spatial increments](refinement.csv) subtract the half-spacing result from its parent at fixed surface count and clock. Each entry below gives equality followed by discharge at 8/h. The largest daily surface differences use absolute values. The finer result is another approximation. Two grids alone cannot establish convergence or bias against observations.

| Hill | Mean annual delivery (mm/year) | Mean annual lateral (mm/year) | Largest daily surface gap (mm) |
| --- | ---: | ---: | ---: |
| Blackwood 101 | −2.590 → −1.203 | −2.618 → −1.217 | 0.748 → 1.726 |
| Blackwood 161 | −0.094 → +0.039 | +0.162 → −0.070 | 0.780 → 0.340 |
| Blackwood 561 | −0.164 → −0.028 | +5.237 → +3.424 | 1.376 → 0.830 |
| Cedar 381 | −1.248 → −1.010 | −26.176 → −30.795 | 0 → 0 |
| Cedar 681 | −2.138 → −1.984 | −6.803 → −7.329 | 0 → 0 |

- **Blackwood 101, January 1, 1997.** The [event table](windows.csv) gives previous day’s closing soil water (liquid plus ice) of 380.768 and 379.855 mm at 1 and 0.5 m, daily surface export of 13.068 and 14.794 mm and hourly peaks of 2.375 and 2.989 mm/h in hour 10. The coarser peak is 20.5% lower. The volume gap persists at 16/h (1.728 mm). The maximum rate times interval at 1 m was just 0.067. High-rate fallback cannot explain this difference. Test opening storage exchange and infiltration on this hill before attributing the response to the face alone.
- **Blackwood 161 and 561.** At 0.5 m the maxima reached 1.167 and 1.115. At 16/h they fall below one. The annual surface increment on 161 changes from +0.109 to −0.076 mm/year. Clock and spacing interact here.
- **Cedar.** Neither 1 nor 0.5 m generates surface export during evaluation. The smaller net changes mask transfers between lateral and groundwater delivery. At 16/h, keeping the finer surface grid fixed, the lateral difference contracts from −30.80 to −20.21 mm/year at 381 and −7.34 to −4.70 at 681 across successive halvings. At quarter spacing 381 generates 0.169 mm of surface runoff on April 3, 1993. These two hills cannot establish Cedar flood performance.

### Controls and audit

The [variants](run.py) split each source reach into the nearest whole number of equal cells and then halve or quarter each mapped cell, retaining knots. The 1 m and half trials have matching surface counts. For the Cedar quarter comparison the 16/h strip trials use 20 and 24 strips on 381 and 681. At 381 even the original 0.5 m target assigns one strip to each quarter cell, giving the same 20 strips. Repeating the two Cedar controls reproduced the WAT, pass and HBP bytes. Inserting a collinear point in every mapped slope record changed daily lateral export by at most 0.00000510 mm. This is a serialization test. It does not cover changing the location of an original management boundary.

The scratch [sweep tests](sweep_tests.rs) compare the in-place update against stored simultaneous openings with unequal areas, rates, thresholds, caps and a sealed neighbor at 8, 16, 32 and 120/h. All three tests passed, including the unchanged 32 receiver cases for frost and partial depths. All 42 accepted outputs passed five daily water ledgers and the original hourly reader. Worst absolute daily residual was below 3.21 × 10⁻¹⁰ m³. [Independent layer checks](closure.csv) on the ten 1 m comparison histories covered 1,318,176 sampled layer-hours. Maximum liquid residual was 2.78 × 10⁻¹⁶ m and maximum link mismatch was 8.53 × 10⁻¹⁴ m³. The [hourly](timeline.csv) and [column](selected.csv) tables retain selected dates. [Yearly totals](annual.csv) distinguish startup from evaluation.

### Blackwood 61 remains excluded from long-history comparisons

Both 46-year attempts stopped in a relative Wave-1 sediment check on subnormal masses. The [first failures](guard.csv) were 1980 day 14, minute 1330, column 325 for equality and 1981 day 317, minute 1280, column 299 for discharge. An isolated [diagnostic replay](underflow.py) added an absolute rounding allowance only to this assertion. It uses the existing operation count and unit roundoff in the relative bound, multiplied by the smallest normal binary64 number and the larger of one and the width in metres to cover conversion from mass per width. Every extra acceptance was logged. The largest gap was 4.60 × 10⁻³²² kg against an allowance of 2.04 × 10⁻³¹⁹ kg. No flux or stored value was changed.

Both [two-year daily histories](startup.csv) completed and passed the water checks. Their common 1980 daily values exactly match separate one-year runs. The unmodified hourly reader accepted both one-year runs and the two-year equality record. It rejected the two-year discharge HBP with HbpE015. A [print-only reader](diagnose.py) localized it to December 21, 1981, hour index 1 (second hour). The interval mass sum was 3.2320956 × 10⁻³¹⁴ kg and the hourly total 3.23209564 × 10⁻³¹⁴ kg. The relative allowance rounds to zero. No hourly values from that record enter the comparison. Resolve the producer and reader precision contract separately. These are experimental paths and provide no sediment qualification. Each two-year replay used about 7.8 million KiB peak RSS and 329–353 CPU seconds.

## Replay

Use the [original input prerequisites](../d6/README.md) and local D5 thaw archive. Existing outputs are under `/workdir/scratch/forest-coupled.JQmX9iGq`. The published tables and HTML stand alone. Fresh manual replays require substantial memory and scratch space. Run from the repository root. The two expected 61 failures are checked by the guard script. For a reduction alone on existing scratch, begin with compare.py. The diagnosis creates a new reader directory and should be run only once per scratch copy.

```sh
c=docs/work-packages/20261227_subsurface_hydrology/d6_coupled
py=.venv/bin/python
work=$(mktemp -d /workdir/scratch/forest-coupled.XXXXXXXX)
"$py" -B "$c/compile.py" "$work"
bash "$c/tests.sh" "$work"
"$py" -B "$c/run.py" "$work"
"$py" -B "$c/underflow.py" "$work"
"$py" -B "$c/first_year.py" "$work" 1
"$py" -B "$c/first_year.py" "$work" 2
"$py" -B "$c/compare.py" "$work"
"$py" -B "$c/refinement.py" "$work"
"$py" -B "$c/guard.py" "$work"
"$py" -B "$c/diagnose.py" "$work"
```

The compiled scratch sources have SHA-256 digests `13c64a510cc0fdb5d9094728308bde37dc74b99913010e19ba1e7d1bcc4780ff` for coupled_soil.rs and `56fafb7a7de3e56cf10aee852ee0579814a9067c29378ddc8db1c8516b736e07` for scheduled.rs. The local release executable digest was `5d20f230f4f96168e70c8361cd1ec16f2d5cdb3103f3405099426558cd73fdfc`. Execution times and binary hashes can depend on the host and build path.
