# D5 numerical review

27 December 2026 UTC · [Campaign](../package.md)

Use [D4](../d4/README.md) at 8 steps/h as the first routing trial. In the full histories, vary time on the 2 m soil and 1 m surface grid at 4, 8, 16, 60 and 120 steps/h. Compare 4 → 2 → 1 m soil at fixed 1 m surface, then compare 1 and 2 m surfaces separately. Read actual counts. Same hourly forcing. Use the earlier [uniform planes and events](../../20261226_hourly_snowpack/surface/README.md). Hold standard for the paired regrouping and repeat checks.

Inspect the sequence before proposing a grid. Look for contracting absolute increments in the common 20 m band summer moisture profile, mean annual ET, terminal lateral and surface export, event depths and time centroids. Use the largest band difference. Review exceptions against their balance and rounding scales. For screening, seek resolution of 0.1 mm per event component, below one quarter of the original clock artifact, and 0.1 h for a centroid of hourly values. For annual components seek 1 mm/year, smaller than repeating that event allowance once a month. These are numerical scales for detecting effects. Apply the separate 0.1% ET limit only to regrouping. A difference larger than the screen needs an explanation and a refinement trend before grid selection. If changes of consequence persist or grow, identify the cause and withhold a grid until convergence is established.

Test pure propagation independently against unit-pulse moments and the depth remap against known volumes. Same-interval transfer may pass a response through multiple cells. Look for artificial acceleration or spreading and check outstanding water at cutoff. Interpret the modeled travel of the linear response separately from observed water ages.
