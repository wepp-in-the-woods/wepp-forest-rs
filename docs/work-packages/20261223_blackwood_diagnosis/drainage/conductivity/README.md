# Blackwood · What happens at 200 mm?

December 23, 2026 · [Interactive comparison](conductivity.html) · [Methods and reproduction](methods.md) · [Winter lateral flow](../README.md) · [S12](../../package.md)

**The 200 mm step has little effect on the winter excess through vertical
drainage alone.** Lowering lateral conductivity as well changes the
timing and the amount of runoff at the surface. The November 2002
storm illustrates the delay. The full record shows why that event
alone would give misleading calibration guidance.

## How the break enters the soil file

Every one of the 2,335 OFEs starts with the same material on either
side of the generated 200 mm split. **Cover-specific soil preparation
creates the conductivity step.** It assigns the lookup's surface
effective conductivity to the upper 200 mm and retains the generated
soil conductivity below. The [source audit](methods.md#identify-the-source-of-the-step)
matches all calibrated rows to their upstream files. The boundary itself
protects deeper properties from the reader's surface adjustment.

In the [calibrated inputs](inputs.csv), **2,276 OFEs covering 97.82%
of the modeled basin** have higher vertical conductivity below 200 mm.
On 51 it drops and on eight it is unchanged. The step exists before
the 10 to 25 anisotropy calibration. The same ratio applies immediately
above and below each split, so the lateral contrast at that boundary
scales with the vertical one in the source rows.

For example, the dominant Ellispeak component on H417 has one Bw
horizon across the split. Its generated value is 450 mm/h on both
sides. On OFE 2 the forest lookup sets the upper value to 60 mm/h.
At a ratio of 25 that creates a lateral jump from 1,500 to 11,250 mm/h.

## What the experiment changed

Use [distributed Rust S12](../../calibrated/methods.md) at `fd748085`
with the original calibration. Lower conductivity below the split on
180 shallow hills with zero bed conductivity (31.31% of the basin) and
one deep comparison hill, H572. Keep the upper 200 mm unchanged.
The [three controls](methods.md#isolate-the-two-directions) separate
vertical and lateral conductivity by adjusting the input ratio where
needed. Each changes 1,153 source rows on 737 OFEs, including H572.
Each watershed uses the other 420 original hillslope passes.

| Case | H417 OFE 2 vertical below 200 mm, mm/h | Lateral below 200 mm, mm/h |
| --- | ---: | ---: |
| Reference | 450 | 11,250 |
| Vertical only | 60 | 11,250 |
| Lateral only | 450 | 1,500 |
| Both | 60 | 1,500 |

The comparison tests sensitivity to extending the smaller surface
value downward. It leaves open the effect of restoring the original
upper conductivity. Neither direction of change establishes a physically
correct profile.

## H417 during the November 2002 storm

[Hourly accounting summed by day](trace.csv) · [Water delivered at the toe](delivery.csv)

Volumes are lateral export from the final OFE in m³. The November 8
column is one day within the first week. The next 21 days run from
November 13 through December 3.

| Case | November 8 | November 6–12 | Following 21 days |
| --- | ---: | ---: | ---: |
| Reference | 19,462 | 45,354 | 1,077 |
| Vertical only | 18,584 | 44,573 | 1,848 |
| Lateral only | 4,265 | 23,871 | 20,789 |
| Both | 4,162 | 23,720 | 20,952 |

The lateral-only run delivered 21,484 m³ less during the storm week
and 19,712 m³ more during the following three weeks. This offset is
consistent with delayed drainage. The window also includes later
inputs. On November 8 the bottom-layer contribution on OFE 2 fell
from 100.03 to 1.75 mm, and the contribution from all layers above it
fell from 136.38 to 50.06 mm. The change in upslope delivery affects
the second OFE's input too. Local depths cannot be added across OFEs.

## How much reaches the channels?

[Window totals](delivery.csv) · [Paired hillslope changes](pairs.csv)

The 180 shallow hills deliver the following volumes in million m³.
The November–December split uses 128 dates in the 20 largest observed
flood weeks and 2,556 dates outside those weeks. All years from 1982
through 2025 contribute. H572 is excluded from this table.

| Case | Outside lateral | Outside surface | Outside total | Flood-week total | All Nov–Dec |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reference | 66.858 | 2.102 | 68.959 | 28.970 | 97.930 |
| Vertical only | 66.890 | 2.061 | 68.951 | 28.756 | 97.707 |
| Lateral only | 64.703 | 6.033 | 70.736 | 23.870 | 94.605 |
| Both | 64.500 | 6.048 | 70.548 | 23.924 | 94.471 |

Changing vertical conductivity alone reduced outside delivery by just
7,854 m³ (0.011%). It can still affect individual days. The largest
absolute daily change across these hills was a reduction of 48,545 m³
on October 26, 1991.

With lower lateral conductivity, outside surface export increased
by 3.931 million m³, more than offsetting the 2.155 million m³ drop
in lateral export. Total delivery increased on 138 of the 180 hills
over those dates. During the observed flood weeks the same change
reduced total delivery by 5.101 million m³. The seasonal total conceals
these opposing responses.

During April–July the lateral-only test cut lateral delivery by
68.233 million m³ and raised surface delivery by 67.793 million m³.
The net reduction was just 0.15%. Across **all** scored dates,
surface export replaced 84.4% of the reduction in lateral export
and ET rose by 16.646 million m³. These are cumulative fluxes.
The two runoff pathways have different delivery times and implications
for erosion.

On H572 the May 19, 2005 lateral export was 142.8 m³ in the reference,
134.3 m³ with the vertical change, 92.0 m³ with the lateral change and
86.6 m³ with both. Its bed allows deep drainage and its deeper source
ratio is 1. A single hill cannot establish how all deeper soils respond.

## What reached USGS 10336660?

[Outlet scores](scores.csv) · [Event records](events.csv) · [Top 20 floods](floods.csv) · [Budget checks](budgets.csv)

Daily scores use the entire 1982–2025 record. Winter excess is the net
outlet volume above observations on November–December dates outside the
20 observed flood weeks, in million m³. The last two columns use the
20 largest observed events across all months. Peak means the maximum
daily mean within one day of the observed date.

| Case | NSE | KGE | Winter excess | Peak bias | Seven-day bias |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reference | 0.6195 | 0.7699 | 74.93 | −38.0% | −26.5% |
| Vertical only | 0.6202 | 0.7693 | 74.95 | −38.2% | −26.9% |
| Lateral only | 0.6355 | 0.7515 | 76.74 | −42.5% | −33.2% |
| Both | 0.6349 | 0.7517 | 76.55 | −42.4% | −33.2% |

The lateral change improved November–December NSE from 0.199 to 0.399.
On November 8, 2002 it reduced daily outlet flow from 10.41 to
5.45 m³/s against 0.49 observed. The following 21 days delivered
0.689 million m³ more than the reference, erasing most of the week’s
0.885 million m³ reduction. Across the whole winter window the volume
bias remained +99.7%.

April–July NSE declined from 0.632 to 0.600. Over the full record
the simulated-to-observed standard deviation ratio fell from 0.900 to
0.858. The lower variability and greater volume deficit reduced KGE
despite the improvement in NSE. The runoff partition also matters for
sediment. The lateral-only run raised modeled outlet export from 4,279
to 4,800 tonnes over the scored period. That is a sensitivity result.
No sediment parameters were fitted and there is no matching full-period
observed load comparison.

## Decision

Retain the 200 mm split and the current production inputs. Extending
the surface value downward did little to correct the winter volume
excess through vertical drainage. The lateral change spread some pulses
in time and shifted water to the surface. It worsened the large-event
volume deficit. A poor fit on a selected storm cannot establish that
the split is a defect.

The [surface-referenced curve](curve.md) is a separate two-hill
experiment. It changes the entire lateral profile. Its integrated
effect varies by soil, so a comparison at matched transmissivity
would help distinguish a depth effect from an overall reduction
in lateral conductivity.
