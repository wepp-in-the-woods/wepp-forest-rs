# Blackwood Creek sediment supply in the 1986 floods

**Investigated.** Replacing current hillslope peaks with April 2026 peaks
in erosion increased delivery by only **9.77 t** across the two floods,
from 384.01 to 393.78 t. That is 2.5% of reference hillslope delivery.
The missing outlet mass is 4,755 t. A change in how winter water reaches
the soil has a much larger effect. Peak sensitivity on the
[Disturbed matrix](../20261214_disturbed_equifinality/package.md)
does not by itself explain these floods.

![Observed and simulated daily discharge and sediment. The modeled peaks are one day early and strongly underestimate the March flood.](floods.png)

## Fixed windows and corrected Bieger geometry

All runs use the [calibrated](../20261214_blackwood_hydrology/package.md)
Kcb of 0.65, 0.04/day baseflow, archived frost flags, [corrected
widths](../20261214_blackwood_widths/package.md) and 19 Pa channel shear.
Rock25 is the KGE fit. K65 restores the original bedrock conductivities.
K65M1 then changes the rain–snow threshold from 0 to −1 °C starting in
1980. This changes both entering storage and storm partitioning.

| 1986 event and run | Liquid input (mm) | Surface runoff (mm) | Flow volume vs gauge | Hills (t) | Channels (t) | Outlet (t) | Gauge suspended load (t) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 13–22 Feb, rock25 | 131.3 | 35.2 | 35.3% | 249.2 | 56.2 | 305.4 | 2,373.8 |
| Feb, k65 | 131.3 | 34.4 | 35.0% | 246.5 | 55.9 | 302.4 | 2,373.8 |
| Feb, k65M1 | 274.6 | 113.2 | 93.5% | 738.5 | 164.5 | 903.0 | 2,373.8 |
| 6–11 Mar, rock25 | 109.6 | 31.9 | 36.7% | 134.8 | 32.5 | 167.3 | 2,853.9 |
| Mar, k65 | 109.6 | 31.6 | 36.5% | 134.0 | 32.5 | 166.4 | 2,853.9 |
| Mar, k65M1 | 162.3 | 55.5 | 64.0% | 307.2 | 78.4 | 385.6 | 2,853.9 |

In February, 621.7 mm fell and modeled snow water equivalent increased
490.4 mm in rock25. In March those quantities were 242.5 and 132.9 mm.
Liquid input includes rain and melt. Storage changes describe net accumulation.
At −1 °C, February flow volume approaches observed volume but sediment
reaches only 38%. Effective event concentration is 161 versus 395 mg/L.
In March it is 135 versus 637 mg/L. The comparison uses WEPP total load
and USGS 10336660 suspended load. There are no estimated discharge days
in either scoring window.

On 8 March the gauge recorded 26.05 m³/s daily mean and a
[46.44 m³/s instantaneous peak](../20261214_blackwood_hydrology/peaks.csv).
Rock25 routed 3.55 and 6.77 m³/s and k65M1 routed 6.01 and 9.24 m³/s.
Only two of 586 hills supplied sediment in rock25 that day, exporting
89 kg. The observed suspended load was 2,458 t. All three models peaked
one day early in each window by daily mean flow and daily sediment.
Prioritize winter precipitation phase and subdaily runoff timing before
changing erodibility. The gauge cannot isolate the source of missing sediment.

## Evidence and replay

[Daily components](daily.csv) and [window totals](events.csv) use kg,
m³, m³/s and area-weighted hillslope depths in mm. The three corrected
network runs consume their original 1980–1992 pass histories. All
4,749 outlet days reproduce the reference or the observed scratch build
byte for byte. There was no modeled channel deposition in the windows.
Maximum absolute daily routing mass residual was 0.84 kg. Direct
rock25 delivery and the pass totals differ by at most 0.003 kg/day in
February and March. The [largest historical hillslope changes](largest.csv)
use OFE 1, April ELEMENT versus Rust daily reports.

The [Disturbed probe](../20261214_disturbed_equifinality/probe.patch)
recomputes erosion on rock25 with the corresponding April hillslope peak
and current volume. Eligible days covered 93.5% of February and 99.9%
of March hillslope load. Other days retain current delivery. Hillslope
mass rose from 249.20 to 257.51 t and from 134.82 to 136.27 t. This
diagnostic stops at the channel entrance. No alternate routing is implied.

Run [run.sh](run.sh) from the Rust repository with the hydrology workspace's
full directory, the width study's rust/t19 directory and the completed
Disturbed workspace. Use Rust 20c1661b8a0c6e6513a010e713e9131e36616aa5
and the SHA-verified wepp_260430_hill in the Disturbed replay. The channel
observer comes from the [budget package](../20261214_blackwood_channel/package.md).
