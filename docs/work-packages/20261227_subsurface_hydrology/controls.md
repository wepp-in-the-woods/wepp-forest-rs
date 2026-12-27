# Controls and evidence for D1–D8

27 December 2026 UTC · [Subsurface hydrology roadmap](package.md) · [Previous handoff](../20261226_hourly_snowpack/surface/README.md)

## First checks

D1 establishes what the executable does today and what the earlier experimental solver did. Keep separate manifests for the following references.

| Reference | Purpose |
| --- | --- |
| Unmodified Rust at the recorded branch revision | Establish current behavior, including input transformations, vertical update order, donor support, withdrawal and receiver placement. Pin native Forest for direct translation checks. |
| [Matched drainage Control and Room](../20261226_hourly_snowpack/drainage/methods.md) | Reconstruct Rust `69ba651b` with its documented scratch changes. Control already includes same-layer receipt. Room adds competing requests and a receiving-space limit. Neither is the unmodified executable. |
| [N5 combined and legacy cases](../20261226_hourly_snowpack/n5/README.md) | Preserve the watershed comparison and its original settings. Keep the hill 180 numerical sensitivity labeled. |
| [Blackwood S12](../20261223_blackwood_diagnosis/calibrated/methods.md) | Preserve the historical `wepp_260430` reference under its own forcing and executable. |

1. Record source and executable revisions, scratch patches, input and pass hashes, deck paths, soil versions, sidecars, hydrology modes, dates and observation masks. Follow the [surface reproduction sequence](../20261226_hourly_snowpack/surface/README.md#audit-and-reproduction) back to the underlying archives. Verify archived passes first. Rebuild only missing or changed cases. Record the first mismatch with both quantities, date, OFE and units.
2. Reproduce the [two-layer probe](../20261226_hourly_snowpack/surface/boundary.csv). With the same donor, the one-hour transfer changes from 0.162152 to 2.309841 mm at 95% of the receiving layer limit. Verify below, at and above the boundary. Reproduce the [October clock sweep](../20261226_hourly_snowpack/surface/clock.csv) and [Blackwood antecedent ledger](../20261226_hourly_snowpack/surface/antecedent.csv). These are historical checkpoints for the experimental reference only.
3. Build the event ledger from entering water and ice through intake, percolation, withdrawal, transfer, redistribution, ET and closing stocks. Identify the exact point where each routine reads or mutates state. Close the [observed scratch fluxes](../20261226_hourly_snowpack/surface/hourly.csv) against terminal pass volumes before introducing a candidate.

**First D2 test.** Hold Room’s other rules fixed. Separate the two 95% triggers on identical entering states, then replay from 1980 with each alternative to measure accumulated effects. Check the October 26–27, 1994 Cedar response, November 25, 1999 on Cedar hills 341, 601 and 421, and the December 1996 water balance preceding the January 1, 1997 Blackwood flood. Repeat the uniform planes and inspect the wet Blackwood hills 421, 501 and 581. Compare storm-day changes against September and December closing water. Do not infer an outlet response from these hills.

## Development panel

- Use distributed hydrology first and standard for paired verification. Preserve the [fixed experiment](../20261226_hourly_snowpack/drainage/methods.md#fixed-comparison) with Cedar Kcb 0.80, Blackwood Kcb 0.95 and Blackwood S12 precipitation ×1.20. Hold climate files, smoothed temperature, hourly Harder–Pomeroy at zero offset, single-layer snow at albedo 0.50, active frost, ET and vegetation settings fixed.
- Retain source horizon hydraulics, partial bottom cells and the 200 mm surface treatment boundary. Preserve bedrock, infiltration, groundwater and channel settings. Audit the [five management discrepancies](../20261226_hourly_snowpack/roots/exceptions.csv), winter dispatch and standard rounding separately. Defer fire and disturbed specialization.
- Use the [44 Cedar and 31 Blackwood hills](../20261226_hourly_snowpack/contacts/prepared.csv) before routed runs. Start in January 1980 and finish December 2003 and December 2025 respectively. Compare annual and July–September budgets for calendar years 1982–2002 and 1982–2025. Retain spin-up for state and full-history differences. Include failed runs, first divergence, largest daily difference and total change. Match year, Julian day and OFE or exact area overlap where grids differ.
- Archive inputs and outputs separately for each stage. Record resource costs, build commands, deterministic repeats and independent checks. Use the [project Python environment](../../python.md) and Cargo. Keep long runs manual and opt-in.

## Numerical and physical checks

| Test | Required evidence |
| --- | --- |
| Conservation | In consistent units, opening stock plus inputs equals closing stock plus exports and sinks. Cancel internal transfers by volume. Include pending surface, transit, ice, basal and groundwater stores at their respective boundaries. Track signed drift and worst residual. A dry cell cannot supply water. |
| Vertical exchange | Test a dry receiver, a full receiver with and without an outlet, a sealed base, freely draining and restrictive contacts, freeze–thaw, and a partial last layer. A full receiver may pass water if simultaneous outflow makes room. Record gross and net movement. |
| Coupled fluxes | Compare vertical-only, lateral-only and shared loss against exact limits. Check zero supply, recharge, competing demands, horizontal isotropy, a flat plane, depth contrasts and missing downstream depth. Record unavailable demand explicitly. |
| Equivalent regrouping | On an unchanged physical grid, repeat [equal and unequal subdivisions](../20261226_hourly_snowpack/invariance/README.md). Target roundoff. Use 0.1% maximum relative change in area-weighted ET for the full history, evaluation period, each year and each July–September total. A zero reference requires zero. Verify layer stocks, timing and export independently. |
| Physical refinement | Reuse the 80 m plane. Compare 4, 2 and 1 m columns with 1 m surface strips. Vary surface spacing separately where geometry permits. Otherwise keep the distributed 2 m target. Check actual strip counts. Refine time independently, including the 60–30 second transition. Compare identical physical strips and periods. Establish convergence and runtime tradeoffs before choosing resolution. |

The ET regrouping check applies only where the same physical states and properties are represented. A resolved soil moisture gradient can change uptake. Set separate error budgets for numerical convergence and observational acceptance, with units and justification.

## Watershed qualification

Before D7, use the [N5 masks and event windows](../20261226_hourly_snowpack/n5/methods.md) and [Blackwood protection protocol](../20261226_hourly_snowpack/qualification.md#shared-melt-physics-and-blackwood-protection). Define meaningful regression limits in physical units before examining candidate scores. Compare against a fresh matched control wherever Kcb, source hydraulics or geometry differ from N5. Attribute those differences separately. Retain the original N5 results.

Score Blackwood USGS 10336660 over 1982–2025. Separate Cedar USGS 14139700 in 1982–94 from January 1995 through September 29, 2003. Preserve gaps, estimate flags, area checks, event selection and uncertainty. Show seasonal volumes, spring timing, low flows, flood peaks, arrival, recession, seven-day volumes, ET, root-zone depletion, lateral export, groundwater, liquid release, ASO SWE and depth, and SNOTEL accumulation and melt-out. Distinguish observed quantities from modeled diagnostics. Report NSE and KGE with their components alongside the physical evidence.

Use [the watershed inventory](../20261212_watershed_validation/networks.csv) to identify independent D8 candidates, including a snow-dominated basin. Freeze site selection, data availability, baselines, masks and exclusions before scoring. Retain unsuccessful comparisons. No pooled improvement compensates for a meaningful Blackwood regression.
