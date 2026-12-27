# Measuring resolution sensitivity

27 December 2026 UTC · [D5 findings](README.md) · [Plan](plan.md) · [Original qualification](../d5_sync/methods.md)

## Manual replay

The observed run directory is `/workdir/scratch/forest-d5-impact.HkVQ58`. The model, inputs and full histories stay in scratch. Use the [project Python environment](../../../python.md) with assertions enabled and the archived toolchain (rustc 1.92.0, x86-64 Linux). From the repository root run

```sh
p=docs/work-packages/20261227_subsurface_hydrology/d5_sensitivity
work=$(mktemp -d /workdir/scratch/forest-d5-impact.XXXXXX)
bash "$p/repeat.sh" "$work" /tmp/forest-d5-sensitivity.sTnmXZ
```

Omit the last argument to run without the operator’s extracted CSVs. It only enables [reproduction checks](reproduction.csv). The [recipe](repeat.sh) uses the synchronized archive at `/workdir/scratch/forest-d5-sync.s8f9PY` and 7778 sources under `/workdir/scratch/forest-drainage.OxzfJB/extra`. It writes no results to either directory. Allow space for full traces and two release builds. Keep this investigation out of routine testing.

At branch revision `03404740` the [D5 synchronized archive](../d5_sync/manifest.csv) already contained all uniform histories used here. The [main executable](../d5_sync/binaries.sha256) is the same experimental integrated driver used for that study. No new production executable or native Forest replay enters these comparisons. The [stage plan](plan.md) was recorded at `29ff306b`.

## Planes and forcing

Use the uninterrupted 80 × 160 m planes from January 1980 through December 2025 for Blackwood and December 2003 for Cedar. Retain [D5 controls](../d5_sync/methods.md), including spin-up, atmospheric forcing, surface coupling, vegetation, frost, groundwater and basal rows. One computational OFE represents one soil column. Surface strips are 0.5 m wide along the slope except in the original 2 m soil winter diagnostic, where they are 1 m. Terminal volumes in m³ divided by 12.8 give mm over the plane.

The [runner](impact_runs.py) changes only the 7778 soil deck on exactly half of the plane. The interface lies at 40 m on both grids. Up means the changed half is at the divide. Down means it is at the outlet. A step down in soil depth makes the receiver shallower. The D5 depth overlap calculation gives the deepest receiving layer any remaining donor volume. Reversing the placement reverses the order of the profiles and changes which soil controls the outlet. The comparison includes both effects.

| Plane | Original | Depth change | Soil substitution |
| --- | --- | --- | --- |
| Blackwood | Waca, 970 mm | Remove the last horizon, ending at 580 mm | Meiss-Waca-Cryumbrepts, 580 mm. Final 100 mm has source vertical conductivity 21.3038 mm/h versus 100.8 above |
| Cedar | Zygore, 1600 mm | Remove the last horizon, ending at 940 mm | Lastance, 1560 mm. Source vertical conductivity 100.8 mm/h versus 32.4 in Zygore |

Verify the source files for Blackwood 581 and Cedar 101 against the [D3 inventory](../d3/inventory.csv). Copy their first soil header and all horizons. Both retain initial saturation 0.75. The first attempt to import the donor basal rows stopped in the reader. The accepted decks use the same original basal thickness and conductivity in every column of each plane. The depth change alters storage, anchoring of the basal boundary and rooting space. The soil change also alters surface properties, anisotropy by depth and water retention. Neither isolates a single conductivity. These deterministic examples have no sampling weights or inferred frequency in nature.

The [20 runs](manifest.csv) cross two basins, two changes, two placements and two soil spacings at 8/h. The four extra runs repeat the shallower outlet at 16/h. Each used one model worker. Wall and CPU seconds include output and compete with other jobs. The observed run overlapped the winter probes and plane batches. The recipe sequences those batches for replay. Compare outputs independently of build paths and timing. An initial executable copy lacked execute permission. The corrected launch preserves it. The ordinary model and archives were unchanged.

## Checks and data reduction

[Export checks](exports.py) compare deck, clock, HBP, PASS and WAT hashes to the original manifest for the 20 uniform runs. For new profiles, check actual CELL geometry and GRID counts, the synchronized clock and rate bound, all five ledgers and the [D5 column and link balances](../d5/inspect_planes.py) on the four trace dates. Check WAT area and OFE order on every day. Confirm complete calendars, including spin-up and 2003 at Cedar. Match daily and annual fluxes on 1982–2025 and 1982–2002 respectively.

* PASS gives terminal surface, lateral and groundwater delivery (`base`). Delivery is their sum. WAT ET is area-weighted Ep + Er + Es using the existing order of addition. Year means include zeros. The [partition table](partition.csv) reports coarse minus fine in mm/year, counts of positive and negative years, the evaluation-period sum in mm, and both values on the largest absolute annual and daily differences.
* Compile the [operator’s hourly reader](hours.rs) from source against the same input contract. Check unique calendar keys, all 24 slots per event, nonnegative volumes and agreement of the hourly sum with daily PASS (relative tolerance 2 × 10⁻⁷, absolute 10⁻⁸ mm for the output precision). Fill missing non-event days with zeros. Use the largest terminal hourly volume per hour, with the first tied slot. A zero day has no physical peak time. These are hourly means. The instantaneous and five-minute peaks are outside this test.
* [Comparisons](consequences.py) check all 12 supplied annual, daily and wet-window tables for exact numerical and calendar agreement and the supplied Cedar 1 m hourly extract byte for byte. The same reader is shared. The original HBP and daily ledgers provide separate checks on the extract.
* [Event statistics](events.csv) select a day or a maximal contiguous run of days with positive surface export on either grid. Sum runoff over the run and take the largest hourly rate. Apply the inclusive 5, 10 or 20 mm cutoff on either result to both volume and peak. A run can join multiple storms. Its date is the first active day. The separate common sample uses dates with at least 10 mm on any uniform grid at 8/h, held fixed for every comparison. Report signed and absolute differences, using the finer result as denominator. Exclude zero references only from percentages and count them separately. A single clock holds time fixed. A clock pair compares the first rate to the second, using the soil spacing or pair in the grid column. No reference is exact.
* [Daily exceptions](tails.csv) include dates in the 10 mm sample above 5% in volume or peak and the November 11, 1995 check. Week differences start on that date. Output depths are mm, rates mm/h and hour numbers 1–24. Use the dated maximum in each field of the event table for the most extreme absolute and relative changes separately.
* [Physical responses](responses.csv) use changed minus uniform at each spacing. Subtract the fine response from the coarse response. Use each calendar year or the union of the four simulations’ ≥10 mm days for the given change. The sample varies by change. [Reversals](reversals.csv) require strict opposite signs. A zero on one grid is a tie, counted separately. Small changes can cross zero easily, so retain both magnitudes. For each reversal also give the four raw values and, on daily rows, the difference in seven-day totals or seven-day maximum hourly rates starting that day when a full week is available. A ranking for one soil configuration says nothing directly about disturbance effects.

[Winter trace and intervention](winter.md) · [Winter replay hashes](winter_manifest.csv)

[Extreme-day checks](context_days.py) take the largest relative daily runoff and hourly peak discrepancies in each altered Cedar plane’s 10 mm sample. [Context](context.csv) gives previous and closing WAT profile stock above the reserve over the plane and each half, the range of entering snow, maximum entering ice, range of daily liquid supply, and terminal runoff. The previous day’s stock precedes the next winter update. The evidence locates potential sources of sensitivity. It does not isolate their causal shares.

[Verification](verify.py) compares the reproduced numerical tables and manifest fields, excluding binary identity and resource consumption that can depend on build path or load. The recorded source generators reproduced the observed scratch modifications and all deck digests. An earlier observation-only February build informed the ponded-water probes. The final figures and tables use the two instrumented builds in the winter manifest. [Figures](figures.py) use the reconstructed daily exports and the hourly heat trace.
