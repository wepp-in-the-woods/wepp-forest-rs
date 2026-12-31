# Layer drainage experiments and reproduction

27 December 2026 UTC · [Findings](README.md) · [Interactive comparison](drainage.html) · [Experiment sequence](plan.md) · [Hourly snowpack](../package.md)

## Fixed comparison

The operator retained **Cedar Kcb 0.80** as the investigation setting. Blackwood keeps S12 Kcb 0.95 and precipitation ×1.20. This supersedes the earlier [Kcb study’s suggested comparison](../kcb/README.md#recommendation). Use the source hydraulic properties in that archive, partial bottom cells, the same-layer receiver, active frost and corrected percolation. Keep the existing vegetation, RAWP, bedrock, groundwater, climate, smoothed temperature, zero-offset hourly Harder–Pomeroy and single-layer snowpack with albedo 0.50. Fire effects remain deferred. These experiments run only in scratch copies of Rust 69ba651b with the [contact observer](../contacts/observe.py) and its preceding [same-layer changes](../lateral/README.md).

The [systematic samples](../contacts/prepared.csv) cover 44 hills and 75 OFEs at Cedar (4.27% of basin area) and 31 hills and 103 OFEs at Blackwood (4.59%). The soil names and areas identify the sample. Hydraulic values come from the [source restoration](../roots/panel.py). The five [management discrepancies](../roots/exceptions.csv) remain. Histories start January 1980 and end December 2003 at Cedar and December 2025 at Blackwood. Annual summaries are calendar years 1982–2002 and 1982–2025 respectively. Full-history extrema include spin-up.

For each of two modes, 75 hills and six treatments, sum only terminal PASS volumes, then divide by total sampled area. Average soil, ET and snow stocks and fluxes over OFEs by area. Use [observed N5 peak dates](../n5/centers.csv) and the same ±3-day windows for each treatment. The gauge series in the report are the N5 [Cedar](../n5/cedar.csv) and [Blackwood](../n5/blackwood.csv) daily means. None of the displayed days carry estimated flags. Gauge uncertainty and the difference in area, timing and channel storage prevent scoring this sample as an outlet simulation. The October event was selected after inspecting previous errors.

## How the layers compete

For an ice-free layer let S, F, T and U be water above the wilting reserve, field capacity, the existing lateral threshold and upper storage limit. Define the full lateral rate in metres per hour by

```text
B = Kh × layer thickness × sin(atan(grade)) / OFE length
L = B × clamp((S − T)/(U − T), 0, 1)
```

Kh is the layer’s horizontal saturated conductivity converted to m/h, including the source multiplier. Summing B integrates transmissivity over depth. The geometric factor still depends on OFE length. This design cannot resolve routing sensitivity to subdivision.

The [percolation method](../contacts/README.md#the-critical-hour-on-27-october-1994) computes potential vertical drainage V bottom-up. The donor has received its top or lateral input. It has yet to receive drainage from the layer above. The lower layer has already had a chance to drain. At the base retain the original hourly bedrock rate and daily excess limit.

| Trial | Mechanism |
| --- | --- |
| Control | After percolation and upward redistribution, sum demand from the bottom and layers over a full liquid layer. Withdraw from eligible layers top down. |
| Local | Keep that support condition. Each donor pays its own demand, capped at its mobile stock. |
| Open | Keep local withdrawal. Remove the requirement that the layer below be full. |
| Joint | Evaluate both rates on the entering donor before redistribution. Share the mobile interval as below. |
| Power | As Joint, with L = B × min(1, S/U)^hk and reserve F. The exponent hk comes from the existing percolation calculation. |
| Room | As Joint, with downward potential capped by the available pore space immediately below. This is the follow-up to the matched-state finding. |

For steps of length dt in hours and reserve R (T except for Power), hold rates fixed for the interval. Solve the time until the shared stock is exhausted. If both rates vanish, both fluxes vanish.

```text
shared time = min(dt, max(0, S − R)/(V + L))
side        = L × shared time
down        = min(V × dt, max(0, S − F − side))
```

Vertical drainage can continue below R to F. In Room, the vertical request over dt cannot exceed the receiving layer’s current unfilled volume after its own withdrawals. No such cap applies to basal leakage. This constraint does not solve hydraulic gradients or pressure. The solver still moves excess upward. Joint, Room and Power include a change in evaluation time relative to Open, including the last hour’s evaporation and the order of redistribution and new vertical inflow. The matched comparison below separates one part of that change.

The [scratch routines](flux.rs.in) keep the experimental lateral conductivity liquid-only. With ice, percolation uses total wetness and the ice-adjusted liquid reserve. Room subtracts ice from available receiving capacity. Control retains Forest’s ice rules. Local and Open use the same liquid threshold for available and conducting water. Frozen-season differences can include this change. The selected distributed control storms were ice-free. Experimental histories can have ice even on those dates. These tests cover hourly rainfed decks without tile drainage or water-quality transport. They do not qualify the rules for production.

## Independent controls

[Column code](column.py) reconstructs all distributed event hours from the W, K, P, G and F observer records, independently projecting slope and checking post-percolation stock, closing stock, layer withdrawals, total lateral flux, surface return and seepage. It retains each hour's recorded surface debit, including negative corrections. For [matched stocks](matched.py), reset to the control before each hour and keep the control’s external input and debit. These sums measure immediate capacity and do not propagate a volume through the hillslope. In particular

- **First** gives vertical flow first access to the shared stock, with exactly the same initial rates as Joint. The difference from Joint isolates stock priority.
- **Curve** applies Power’s wetness function with reserve T to separate the reserve change.
- **Space** applies the receiving-space constraint to Control. For each internal face, counterflow is the smaller of the two opposed transfers in that hour. Summing over faces counts repeated movement. The maximum closing gap is a single-layer absolute difference in mm.
- **Ceiling** holds every layer fully conductive throughout. It bounds lateral demand under the current slopes, lengths and conductivities. It places no bound on total delivery.

[Refinement](refine.py) carries hill 1 stocks throughout each event, distributing each hour’s input uniformly, applying its signed debit at hour end and preserving observed between-hour stock updates. Blackwood OFE 2 uses the archived inflow from OFE 1 in each case. Refinement only changes the soil clock. It is a conditional test with prescribed inflows. The independent [closed-form recession](benchmark.py) has one upper layer over a full lower layer with no outlets. Its exact upper-layer loss after t hours is (S₀ − T) × (1 − exp(−Bt/(U − T))). Changing the upper vertical conductivity cannot alter that physical solution.

## Reproduction

Use the [project environment](../../../python.md) and Cargo from the repository root. The [contact archive](../contacts/README.md#reproduction) provides the scratch model source and observer executable. The [coefficient archive](../kcb/README.md#reproduction) provides the unchanged decks, controls and reductions. Recreate these first if absent.

```sh
set -eu
d=docs/work-packages/20261226_hourly_snowpack/drainage
observer=/workdir/scratch/forest-contact.4XWyOX
prior=/workdir/scratch/forest-kcb.mPK2EK
work=$(mktemp -d /workdir/scratch/forest-drainage.XXXXXX)
py=.venv/bin/python
"$py" -B "$d/trace.py" "$observer" "$prior" "$work" 40
"$py" -B "$d/build.py" "$observer" "$work"
"$py" -B "$d/histories.py" "$prior" "$work" 42
"$py" -B "$d/reduce.py" "$work" 6
"$py" -B "$d/summary_runs.py" "$prior" "$work" "$work"
"$py" -B "$d/benchmark.py" "$work"
"$py" -B "$d/matched.py" "$work" "$work"
"$py" -B "$d/refine.py" "$work" "$work"
"$py" -B "$d/report.py" "$work"
for file in "$d"/*.csv "$d/drainage.html"; do
    cmp "$file" "$work/$(basename "$file")"
done
```

The original sequence ran the first four experimental treatments together, then Room in a separate scratch copy with the additional receiving-space branch. The replay script includes all five in one build. The observer verifies 150 archived passes before comparison. The [audit](passes.csv) records every SHA-256. To regenerate only the report from tracked results run `.venv/bin/python -B "$d/report.py" "$d"`.
