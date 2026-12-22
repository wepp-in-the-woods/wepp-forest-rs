# Two pulses with intake and depression storage

**Keep mesh selection on hold.** A depression can keep the soil wet
between pulses after flow stops. In the short 1641 test this changes
whether the second pulse reaches the outlet. The water response is
reproducible, but the amount of mineral still riding on a shrinking
water volume is a larger uncertainty than the last mesh refinement.

[Offline comparison](pulses.html) · [Protocol](package.md) · [Methods and data](methods.md)

## Which water reaches the outlet?

Use the synthetic 4.57 m plane from 1641, 100 mm of soil room,
1.360 mm of depression storage and two 109.148 s pulses separated by
27.287 s. Each brings 1,071.514 L and 19.632 kg. At 256 strips the
first pulse leaves 181.114 L held and 69.279 L mobile at restart. Water
is moving along 2.070 m. Another 1.375 m holds water without flow.

| Change at 256 strips | Final water out (L) | Sediment out (kg) |
|---|---:|---:|
| Continue from the first pulse | 25.1045 | 13.2545 |
| Reset intake history only in strips without mobile water | 0 | 0 |
| Reset intake history everywhere | 0 | 0 |
| Extend the gap to one transit, 54.574 s | 0 | 0 |
| Remove depression storage from the start | 0 | 0 |
| Add an isolated clear patch at the start | 25.1045 | 13.2545 |

The two resets change only the Green–Ampt cumulative intake used to
compute the next infiltration rate. They preserve all water and mineral
stocks and remaining soil room. The still areas account for 426.212 L
of ongoing [intake history](exposure.csv). Resetting it increases
initial intake and eliminates outlet flow at every matched resolution,
including 512 strips and the finer clocks at 32, 128 and 256. Gaps of
one, two, four and eight transits also produced zero outflow where
tested. This brackets a response in the model. It gives no observed
threshold for a real slope.

In the [tagged histories](origins.csv) the entire initial clear patch
of 200.909 L enters the soil by the end at 256 strips. In the unpatched
512-strip run the first pulse infiltrates completely and deposits all
19.632 kg it brought in. All exported water comes from pulse two.
Of the exported sediment, 4.485 kg came in with pulse two and 8.550 kg
came from local erosion over the run. Local erosion has a single tag.

The effect depends on the operands. On the 53.5 m plane from 925,
the short gap at 256 strips gives no outflow with 100 mm of soil
room, whether storage is zero, half the plateau depth or the original
11.220 mm. Limiting room and storage each to half the plateau depth
gives 109.705 m³ of outlet water through the observation window.

## What refinement resolves

1641 with storage, short gap, nominal Courant number 0.375. Times are
seconds since the first pulse began. The second pulse ends at 245.584 s.
All the export in this table occurs after that.

| Strips | First water | Half the water | Last water | Water (L) | Sediment (kg) |
|---:|---:|---:|---:|---:|---:|
| 16 | 270.313 | 280.546 | 300.158 | 39.566 | 20.829 |
| 32 | 275.856 | 283.956 | 300.585 | 31.042 | 17.010 |
| 64 | 278.414 | 285.662 | 300.371 | 26.959 | 14.816 |
| 128 | 279.053 | 285.982 | 300.371 | 27.372 | 14.124 |
| 256 | 280.173 | 286.568 | 300.211 | 25.104 | 13.254 |
| 512 | 280.279 | 286.648 | 300.265 | 25.208 | 13.035 |

Water totals change nonmonotonically. At 256 strips reducing the
global time step by four changes 25.104 L to 25.031 L and 13.254 kg
to 13.442 kg. At 32 strips reducing it by sixteen changes 31.042 L
to 30.253 L and 17.010 kg to 17.767 kg.

At 32 strips the local test subdivided 55 full-strip drying updates.
The gross volume crossing faces in updates that emptied a strip rose
from 0.275 mL to 10.908, 11.208 and 11.212 mL with 4, 16 and 64
panels. Water at the outlet changed by just 0.39 mL. Gross internal
transfer can count water more than once. Resolving these few updates
alone cannot reproduce global refinement.

[Timing](timing.csv) records every positive transfer without a cutoff.
In 268 of 572 moving-edge runs some water still exited on the last step.
Their last times are censored. The table above has no censored exits.
Counting disconnected areas is also sensitive to tiny residuals. For
example 925 with a clear patch, 100 mm room, no storage, 128 strips and
four local panels reaches 29 separate mobile areas during the run. It
ends with one area containing only 0.378 L. The count needs a physical
interpretation before use in field comparisons.

## Where the sediment result breaks down

Compute a diagnostic ratio R by dividing estimated particle volume by
carrier water volume, using each class's specific gravity. R above one
means more solids volume than water volume. Such a mixture challenges
the assumption that mineral can travel passively with unchanged water
hydraulics. This diagnostic neither caps concentrations nor establishes
a packing limit.

| 1641 short gap at 512 strips | Water out (L) | Sediment out (kg) | Export where R > 1 (kg) |
|---|---:|---:|---:|
| Moving edge | 25.208 | 13.035 | 5.356 |
| [W06 upwind](upwind.csv) | 25.483 | 7.436 | 0.00575 |

The moving edge sends 41.1% of all exported mass in just 0.647 L
of water. Both methods exhibit high ratios. They differ in routing,
wetting and sediment exchange, so the comparison cannot identify
which is more accurate. In the [256-strip trace](trace.csv) two
observations distinguish a local spike from an outlet effect.

* Strip 201 closes at 149.492841 s with 2.140931 kg in 2.745 mL
  of mobile water, R = 299.46. The next update deposits the entire
  opening load before accepting 0.003407 kg from upstream.
* Strip 256 exports 0.724807 kg in 67.750 mL at 280.172502 s,
  R = 4.69. Across the event, 5.037 kg leaves at R above one.
  Reducing the global step by four raises that mass to 5.203 kg.
  Turning off local rill detachment at the original step still
  leaves 1.388 kg in those concentrated transfers, with identical
  water totals. Incoming suspension alone can produce the problem.

## Next decision

**22 December 2026 · Keep WEPP erosion relationships fixed.** Check the
[numerical coupling](../../requirements/distributed-hydrology-performance.md#erosion-coupling)
before attributing a change in deposition to sediment physics.

In W06, [water routing](../../../src/continuous/wave.rs) supplies the step
duration and transferred depth. [State::advance](../../../src/continuous/erosion/timed.rs)
divides transferred volume by the full step for discharge. It applies
erosion and settling, exports the outgoing fraction of mobile load once,
then accepts the upstream strip’s load. Local deposition when mobile
water vanishes is a W06 convention. Keep it fixed for this comparison.

In the [1641 timing control](../20261222_contact_settling/decision.md#one-representable-change-in-arrival-time),
moving aligned arrivals one floating-point increment early changed
40-strip deposition from 10.768 to 255.781 g. Using the known flowing
duration gave 10.768 g in both cases. This prescribed front isolates a
timing sensitivity. Routed step volume alone gives neither the duration
of flow across a face nor the wetted area over time inside a strip.

Use the [synthetic pulse trace](trace.csv) at strips 201 and 256 to check
the order of entry, storage, export and arrival against the W06 control.
Keep water transfers fixed. Change integration only where the water
history supports it. Check time refinement, shear threshold crossings,
deposition, export and balances by source and class. Where timing remains
unresolved, report the sensitivity. Keep [recovery and sorting](../../backlog/20261222-sediment-recovery.md)
outside this decision.

Mesh selection remains held. Retain the [conservation and runtime targets](../../requirements/distributed-hydrology-performance.md).
Independent toe timing and P11 cost remain open. A06 and held decks stay closed.
