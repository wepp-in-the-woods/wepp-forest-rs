# Does vertical drainage take water that could leave laterally?

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Coefficient history](../kcb/README.md) · [Contact methods](../contacts/README.md)

Keep Cedar Kcb at the operator-selected 0.80. Keep Blackwood at S12 including Kcb 0.95 and precipitation ×1.20. Use source soil hydraulics, partial cells, frost, same-layer transfer and the existing snow candidate. No coefficient search or parameter changes.

Reconstruct the 26–27 October 1994 and 25 November 1999 Cedar hill 1 storms and the 1 January 1997 Blackwood hill 1 storm. Verify full histories against the coefficient archive in both hydrology modes. Separate timing, donor support and the lateral conductivity law on identical entering states. Test competition for mobile stock against a closed-form control, check conservation and sensitivity to interval length. Quantify the limit imposed by transmissivity, slope and travel distance. Check whether the inference transfers beyond hill 1 before recommending further physics. Keep experimental code outside production.

## Paired histories

Use the archived Kcb run as the reference. Change withdrawal location first (each eligible layer pays its own demand), remove the requirement for saturation below, then compute both fluxes on the same entering donor stock. Finally substitute the existing soil power exponent for the linear wetness factor with field capacity as the liquid reserve. Keep the same equation in both basins. Track mean annual and summer budgets, September deep storage, storm pathways, November 1999 and January 1997, all N5 gauge-centered windows and daily SWE. A gain in one dry event with a much larger change in wet floods, a material reduction in summer stocks or a shift in annual yield needs independent evidence before any routed qualification. No outlet score or adoption decision here.

## Follow-up after matching hourly stocks

Blackwood’s terminal lateral demand fell from 23.03 to 11.51 mm in the shared-stock calculation. Limiting each downward request by space in the receiving layer restored 22.85 mm. The discrepancy also diminished under timestep refinement. Check this numerical interaction in an additional paired history with the receiving-space bound. This follow-up was chosen after the matched test. Keep it distinct from the initial four comparisons.
