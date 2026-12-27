# Did a restrictive soil horizon suppress Cedar’s October stormflow?

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Plan](plan.md) · [Interflow review](../interflow/README.md) · [Donor tests](../donor/README.md) · [Reproduction](#reproduction)

**Cedar hill 1 briefly fills a soil layer above unsaturated soil, but the signal depends on the hourly calculation.** The 200–400 mm cell filled after receiving water it could only drain on the next pass. At 15-minute steps and finer it stayed below capacity throughout the two-day storm. Refinement reduced lateral export from 0.263 to 0.064 mm. Cedar needs more early delivery to explain the observed flood.

**Keep the current physics and calibration for now.** The [research review](../interflow/README.md) predicted accumulation above a restrictive, leaky horizon. None of the 75 sampled Cedar OFEs has a downward step in saturated vertical conductivity between retained source horizons. Soil preparation introduces a contrast at 200 mm on much of the sample. Investigate the origin and physical meaning of that treatment before changing donor eligibility. These results concern the model inputs. They cannot rule out perching in the field.

## Which boundaries are physical?

We checked the hashes of 22 project soil files against the [earlier inventory](../conductivity/inputs.csv), matched the [retained horizons](../storage/source.csv) and inspected each OFE in the experimental partial-depth decks. Percentages use the first day's modeled OFE areas within each systematic sample. The samples cover 4.27% of Cedar and 4.59% of Blackwood. The screen counts any decrease in vertical saturated conductivity within the soil. It excludes the basal boundary.

| Sample | [Before land-cover preparation](materials.csv) | [Prepared profiles](prepared.csv) |
| --- | --- | --- |
| Cedar, 44 hills | 0 of 75 OFEs | 51 of 75, 72.76% of area. All at 200 mm |
| Blackwood, 31 hills | 36 of 103 OFEs, 28.08% of area | 5 of 103, 1.77% of area. All at 480 mm on hill 581 |

On Cedar hill 1 the retained Zygore horizons end at 330, 940 and 1,600 mm. All supply 32.4 mm/h. The [surface treatment](../storage/horizons.md) sets the upper 200 mm to 100 mm/h. The solver’s 200–400 mm cell straddles the first horizon boundary. At 400 mm its vertical conductivity matches the next cell. Horizontal conductivity changes from 1,000 to 221.94 to 32.4 mm/h across the upper 200, 200–400 and 400–600 mm intervals. The effective base drains at up to 0.04771 mm/h during the storm.

Both Blackwood hill 1 OFEs use Waca with 100.8 mm/h throughout the source profile. Preparation lowers the top 200 mm to 60 mm/h. Effective basal conductivity is only 0.000773 mm/h at 970 mm. Elsewhere, preparation removes the shallow Ellispeak contrasts. On hill 581 the Meiss decrease from 100.8 to 21.30 mm/h sits inside the final 400–580 mm solver cell. Its [source audit](../storage/README.md) also flags incomplete horizon data. A mapped change within a cell need not create a distinct hydraulic boundary in the solver.

## The critical hour on 27 October 1994

Hours count from 1. Stocks and fluxes are mm of water above the wilting-point reference or mm transferred over the hour. Distributed hydrology is primary. In the [hourly ledger](contacts.csv), the first full cell above an unfilled neighbor was 100–200 mm in hour 2. It returned 0.336 mm upward. The signal moved one cell deeper in hour 3.

| Hour | 200–400 opening | In from above | Out below | After percolation | Up to 100–200 | Closing | 400–600 closing |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 46.464 | 30.063 | 0.736 | 75.791 | 0 | 75.791 | 48.352 |
| 3 | 75.791 | 45.431 | 8.187 | 113.035 | 12.813 | 100.222 | 55.188 |
| 4 | 100.222 | 31.424 | 32.400 | 99.246 | 0 | 99.246 | 85.386 |

The [soil routine](../../../../src/continuous/soil.rs) distributes the surface supply over two 100 mm cells. Percolation visits cells from the bottom up. Each drains before it receives water from above. The rate depends on the donor conductivity and wetness. Either neighbor reaching 95% of capacity gives the full rate. Otherwise the donor's relative stock raised to its drainage exponent applies, floored at 0.002. The receiving conductivity does not cap the flux. The basal contact retains the daily excess limit spread over 24 hours.

In hour 3 the 200–400 mm cell drained at 25.27% of its saturated rate. It then received 45.431 mm. Upward redistribution removed the 12.813 mm above capacity. The next cell held 55.188 of 114.307 mm, so the full cell itself could supply no lateral water under the support rule. Its fullness allowed the 100–200 mm cell to supply 0.200 mm. The remaining 0.063 mm of two-day lateral export came from the bottom. Standard reproduced the sequence with 14.522 mm redistributed upward in hour 3 and another 2.997 mm in hour 4. The full-cell indicator measures numerical storage at the instant before lateral withdrawal. No pressure head was measured or solved.

## What changes with the clock?

The [continuous diagnostic](refine.csv) starts on 26 October at the stock from the full distributed history. Carry state through 48 hours, partition each hour's actual soil supply evenly over substeps, retain bottom-up drainage and scale all rates to elapsed time. Preserve the hourly surface debit and between-hour stock adjustments. Only the soil column is stepped more often.

| Step, min | Peak stock as % of 200–400 capacity | Hours full over unfilled neighbor | Up across 200 mm | Net down across 200 mm | Lateral export |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 60 | 100 | 1 | 12.813 | 227.150 | 0.263 |
| 30 | 100 | 0.5 | 2.805 | 226.951 | 0.073 |
| 15 | 92.79 | 0 | 0 | 226.756 | 0.064 |
| 5 | 91.71 | 0 | 0 | 226.616 | 0.064 |
| 1 | 91.34 | 0 | 0 | 226.558 | 0.064 |
| 0.5 | 91.29 | 0 | 0 | 226.551 | 0.064 |

At one hour, 223.878 mm entered the column. The net credit of 4.154 mm includes 5.235 mm of unused residue interception returned to soil by the [evaporation calculation](../../../../src/continuous/uptake.rs), less the intervening stock debit. Storage rose 225.479 mm, seepage totaled 2.290 mm, lateral export 0.263 mm and surface return zero. The budget ends after hour 24 drainage, before the final day's plant uptake. Compare this column balance separately from the [sample-wide liquid and channel delivery](../donor/README.md).

Three sensitivity checks keep the hourly inputs fixed.

* **Initial stock.** Independently [restarting hour 3](starts.csv) at the original opening stock gave only 89.07% peak fill at one-minute resolution. Resetting every hour to the archived stock instead produced 77.561 mm of gross upward transfer. Hour 4 began full and cycled 100.0 mm down and 67.6 mm back up across 200 mm. Hour 5 added 9.961 mm upward. Reset runs diagnose individual updates. Summing them cannot yield a continuous water balance.
* **Order and timing.** A top-down sweep allows newly received water to cross several cells in one step. With uniform supply it removed the hour-3 overflow even at hourly resolution. At one minute both orders gave 0.064 mm lateral export with uniform input. Delivering each hour's entire supply in its first or last minute still gave no overflow in bottom-up order. In top-down order those extreme pulses cycled about 50 mm upward and gave 0.117 mm lateral export. Subhourly supply is unknown. The agreement under uniform forcing does not prove a unique physical solution.
* **Conductivity.** At one minute, assigning 32.4 mm/h to the upper two vertical conductivities gave 0.405 mm lateral export. Capping each internal vertical conductivity by the smaller neighboring saturated conductivity gave 0.321 mm. Both held horizontal conductivity fixed. The 100–200 mm cell filled over an unfilled neighbor for about 2.3 hours. The 200–400 cell never did. Both tests perturb internal redistribution with fixed incoming supply. Changing the surface treatment in a coupled run also changes infiltration and antecedent wetness.

## Other storms and Blackwood protection

Continuous diagnostics with uniform supply and the prepared deck, in mm. Each pair gives the hourly result followed by the one-minute result.

| Date, hill 1 | Net down at 200 mm | Lateral withdrawal | Surface return |
| --- | ---: | ---: | ---: |
| Cedar, 25 Nov 1999 | 140.95 → 139.42 | 1.441 → 1.414 | 0 → 0 |
| Blackwood, 1 Jan 1997, OFE 1 | 88.22 → 88.13 | 82.42 → 77.58 | 0 → 0 |
| Blackwood, 1 Jan 1997, OFE 2 | −15.23 → −15.23 | 26.46 → 26.44 | 55.91 → 55.93 |

Neither storm showed the isolated full 200–400 mm cell. In Blackwood OFE 1, gross upward redistribution rose from 578 to 959 mm with refinement while net downward transfer changed by less than 0.1 mm. Repeated internal movement can dwarf the storm input. Lateral withdrawal changed by 4.84 mm and reached 77.56 mm at 30-second steps. OFE 2 retained its archived incoming water for the sensitivity test. **Do not add these columns to predict channel delivery.** A connected replay would propagate the change in OFE 1 through OFE 2.

These are conditional event tests after complete reference histories. No revised history, routed hydrograph, sediment, ASO or station outcome follows from them. Apply the [shared Blackwood protection criteria](../qualification.md#shared-melt-physics-and-blackwood-protection) before advancing a change. Retain the [N5 observations and historical comparison](../n5/README.md).

## Two independent numerical controls

### Competing losses

The [linear store](competition.csv) obeys `dS/dt = r − (kv + kl) S`. With constant recharge and `k = kv + kl > 0`, the change over time `t` is `(r − k S₀)(1 − exp(−kt))/k`. Allocate the lost volume `rt − ΔS` in proportion to the rates. At zero total rate retain all recharge. The eight cases include dry storage, pure retention, each outlet alone, equal and unequal rates and recession.

Start at 5 mm with 8 mm/h recharge and vertical and lateral rates of 1 and 0.5 per hour. In one hour the exact solution stores 5.259 mm, leaks 5.161 mm and exports 2.580 mm laterally. Adding the recharge up front and draining sequentially gives 1.882 mm laterally with vertical drainage first and 5.115 mm in reverse order. Both close the water budget. At 120 steps the two lateral estimates reach 2.578 and 2.600 mm. The simultaneous solution agrees under subdivision within 1e−11 mm. This provides a check on numerical bias for a prescribed linear law. The experiment supplies no field estimate of either rate.

### Distance and OFE count

The [transport reference](routing.csv) moves a 2.4 m³ tagged pulse over an 80 m strip of unit width with a conservative upwind scheme. Cells span 4, 2, 1 or 0.5 m. Group cells into 1, 2, 4 or 10 OFEs for separate water and tracer audits. Keep cell faces and time steps fixed within a grid. There is no extra travel delay at an OFE boundary.

The illustrative velocity is `v = K sin(arctan(slope)) / yield` with K = 0.0324 m/h and yield 0.2. A uniform slope of 0.2 sets the clock. Background discharge is one eighth of full 1.6 m profile capacity. Add three times that discharge for the time needed to travel 20 m. The concave case changes slope from 0.3 to 0.1 at 40 m. The shallow case reduces depth from 1.6 to 0.4 m at 60 m and spills excess water with its mixed tracer fraction.

* Grouping leaves the result identical by construction. Maximum segment imbalance was below 7e−16 m³ and whole-run imbalance below 3e−13 m³. With no spill, both centroids match the sum of distance divided by speed, 2,518 h on the plane and 3,341 h on the concave slope. These synthetic times have no calibration to Cedar.
* Physical spacing matters. On the plane the excess peak rose from 0.00272 to 0.00381 m³/h between the coarsest and finest grids. In the shallow case total return rose from 0.885 to 1.386 m³. Tagged return rose from 0.590 to 1.016 m³. The rest of the spill displaced background water. In the sharp-front limit the downstream capacity is twice background against four times background arriving, giving 1.6 m³ total spill. Even the finest grid spreads the pulse.
* This separates a numerical resolution test from the [Forest subdivision experiment](../lateral/README.md). Forest also changes the lengths used to calculate drainage and the timing of uptake. The reference cannot establish which effect dominates those histories.

**Follow-up.** The [summer root and storage analysis](../roots/README.md) tests the seasonal deficit and the effect of restoring the project source hydraulics.

## Next decision

1. Check how the 200 mm disturbed treatment maps to vertical and horizontal flow under intact Cedar forest. Keep the treatment boundary separate from an assertion of a geologic discontinuity. Seek independent depth-resolved wetness, storage and conductivity evidence, including soil–bedrock connectivity.
2. Trace the late-summer dry-down and first autumn recharge under fixed physical resolution and varying OFE groupings. Compare the entering deficit by depth, uptake, infiltration and export before interpreting a storm response. Keep the [standard precision finding](../donor/README.md#standard-mode-numerical-finding) separate.
3. Use Blackwood hill 581 as a sensitivity check on a mapped contrast inside a cell, after verifying the lower horizon. Any proposed numerical change needs connected histories in both basins, including November 1999 Cedar and January 1997 Blackwood. Defer new process switches and calibration parameters.

## Reproduction

Start with the [same-layer archive](../lateral/README.md#reproduction) from Rust `69ba651b` plus the N5 observer, partial depths, active frost, corrected percolation and the experimental same-layer receiver. Use the [frozen N5 Both settings](../n5/methods.md), smoothed temperature, hourly Harder–Pomeroy at zero offset, single-layer snow, albedo 0.50 and unchanged calibration including Blackwood precipitation ×1.20. Run from the repository root with Cargo and the [project Python environment](../../../python.md). The archived run folders and source soils under `/wc1/runs` are required. The two synthetic controls need only Python with NumPy and pandas.

```sh
set -eu
c=docs/work-packages/20261226_hourly_snowpack/contacts
prior=/workdir/scratch/forest-link.074jg3
work=$(mktemp -d /workdir/scratch/forest-contact.XXXXXX)
py=.venv/bin/python
"$py" -B "$c/observe.py" "$prior" "$work"
"$py" -B "$c/columns.py" "$work" "$work"
"$py" -B "$c/materials.py" "$prior" "$work"
"$py" -B "$c/reference.py" "$work"
for file in "$c"/*.csv; do cmp "$file" "$work/$(basename "$file")"; done
```

[Observation](observe.py) rebuilds only in scratch. Four complete hill 1 passes matched archived HBP bytes, both distributed and standard in Cedar (1980–2003) and Blackwood (1980–2025). [Column reconstruction](columns.py) uses successive stock differences to recover both faces independently of its rate calculation. All 1,872 layer-hours were ice free. Maximum discrepancy across stocks and fluxes was below 1e−7 mm distributed and 2.67e−5 mm standard using double precision to reconstruct both. The largest absolute continuous budget residual was below 2e−12 mm. [Soil screening](materials.py) reads the original files and the actual prepared experimental decks. [Analytical and routing checks](reference.py) run independently of the model.

In the ledger, `ks`, `k` and `kh` are soil saturated vertical, effective vertical and lateral conductivities in mm/h. `capacity` is potential vertical transfer for that hour before the stock cap. `down` crosses the lower face and `up` the upper face. `received` is external to that column, including prescribed lateral input. `surface_debit` is signed. The layer identity is opening plus received, from above and from below, less down, up, surface debit and lateral withdrawal, equals closing. Small negative reconstructed transfers can arise from subtraction at trace precision. In the refinement table, `up200` crosses the top of the 200–400 mm cell, while `perched400_h` counts time that cell is full with its neighbor below unfilled. Only continuous rows have a whole-window budget.
