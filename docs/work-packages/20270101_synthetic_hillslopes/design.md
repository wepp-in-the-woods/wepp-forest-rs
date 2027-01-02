# Compare representations of one hillslope

[Study plan](package.md) · [Report narrative](story.md) · [Review](review.md)

The [I0 pilot](i0/README.md) fixes the inputs and worked examples. The tables below describe the experimental design. Use the same physical units and the same distance from the divide in every report.

## I0. Construct the hillsides and weather

Use a 300 m hillslope with 90 m of relief, three hectares of plan area and a mean gradient of 30%. Use either one overland flow element (OFE), a section with its own water and soil calculations, or six connected 50 m elements. Keep the 2 m target spacing for surface calculations. Preserve the longitudinal profile when combining elements.

| Width across each successive 50 m section | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Equal (m) | 100 | 100 | 100 | 100 | 100 | 100 |
| Converging (m) | 150 | 130 | 110 | 90 | 70 | 50 |
| Diverging (m) | 50 | 70 | 90 | 110 | 130 | 150 |

Cross each width pattern with uniform 30% gradient, concave 50% to 10% and convex 10% to 50%. Vary gradient linearly with distance in the latter two. Check the integrated fall, section widths, areas and elevation at every boundary from the files the solver reads. Compare a conventional rectangle and an explicit list of six identical widths. Require equivalent parsed geometry and outputs before using them as one control.

Use a warm synthetic 366-day calendar with explicit rainfall breakpoints. Follow the [earlier weather design](../20261231_wbt_variable_width_mofe/stage4a/README.md#design-and-evidence) with daily maximum and minimum temperatures of 20 and 10 °C and dew point 7 °C. Fix radiation, wind, aspect and other forcing across histories. Verify that snow, melt, frozen soil and irrigation contribute no water.

Begin with the same specified fraction of soil storage in every comparable layer. Record the actual water volume and unfilled pore space by section at initialization and immediately before the storm. Run every history from day one. Use day seven at 06:00 local model time for the test storm. Keep the following seven days dry. Compare days 7–13 inclusive and report remaining storage and water in transit at the end. Keep the next dry day for checking late transfers.

| History | Days 2–5 | Day 7 | What it tests |
| --- | --- | --- | --- |
| C1 | Dry | 60 mm over 12 h | Slow input and absorption of runon |
| C2 | Dry | 60 mm over 1 h | Same rain volume at higher intensity |
| C3 | 50 mm over 12 h each day | 60 mm over 12 h | Storage and return |
| C4 | Same wet sequence | 60 mm over 1 h | Rapid input after wetting |
| C5 | Same wet sequence | Dry | Water released without the last storm |
| C6 | Same wet sequence | 5, 10, 20, 50, 10, 5 mm in consecutive hours | Rising flow, peak and recession |

Use constant rates within each listed block. Keep day one and day six dry. Check 1,800 m³ of gross storm rain in C1–C4 and 3,000 m³ in C6. Check identical histories and opening stocks in C3–C6 for each deck. If the pilot produces no soil return, retain that result and add a wet pair with 100 mm per day on days 2–5, with and without the last storm. Record any added cases before the main runs. Keep zero responses in the data.

Freeze the case list, deck hashes, climate, management and soil sources, initial conditions, code revision, requested outputs and example pairs before the comparison. Use release builds and record wall time, CPU time and peak resident memory per worker. Keep diagnostics separate and check their ordinary outputs against production.

## I1. Isolate width and gradient

Run all nine shapes with the same 600 mm mineral profile. Use intact forest throughout, then a uniform disturbed forest throughout. Begin the example with C2 on a uniform gradient. Compare the equal and converging widths first. Compare gradients at fixed width and then examine combinations. Keep the rectangular single-OFE counterpart for each profile and cover.

Use [distributed hourly hydrology](../../run-files/v1/hillslope.md#distributed-hourly-model). D6 is the model's layered soil drainage calculation. In connected runs the surface advances every ten minutes and erosion every hour. Equal widths exchange water with soil hourly. Unequal widths trigger ten-minute exchange when input or outflow rises, with an extra hour. A single element also changes surface and erosion timing.

Keep production contrasts. Repeat the worked width pairs with the same fixed ten-minute exchange and internal soil steps in a diagnostic build. Compare both geometries with their own production schedules. For a one-versus-six comparison, match surface, soil and erosion timing where the implementation permits. Label remaining differences as combined effects of representation and calculation timing. Keep numerical experiments out of production settings.

## I2. Isolate soil storage and return

Use intact forest, no exposed rock and a common sandy loam. Start with the uniform rectangle. For each pair of successive elements, assign the following depths in order from the divide.

| Soil arrangement | Upper (mm) | Middle (mm) | Lower (mm) |
| --- | ---: | ---: | ---: |
| Uniform | 600 | 600 | 600 |
| Shallow downhill | 900 | 600 | 300 |
| Deep downhill | 300 | 600 | 900 |

First split the same uniform soil into six columns. Then change depths with six columns. Repeat across shapes using C1–C5. Use C3 and C5 for the opening example. Add a freely draining lower boundary alongside the restrictive boundary on the worked pair. Keep the overlying layers unchanged.

Start with the forest surface conductivity of 60 mm/h and the 25-to-1 ratio of horizontal to vertical saturated conductivity from the shallow Blackwood 548 soil as design references. Keep surface infiltration, layer conductivity and drainage through the bottom distinct. Document the actual layered profile, prepared depths, contact properties, erosion parameters and any synthetic extensions. Reuse the same material per unit depth for the depth comparison. Calculate available storage from mineral area, prepared layers and opening water. Equal mean depth alone cannot establish equal storage. For unequal widths include a uniform profile matched to integrated pore capacity and report any residual opening deficit difference.

## I3. Locate runoff sources and sediment sinks

Use [soil v2](../../run-files/v1/soil.md#soil-v2) for exposed rock. Give full outcrop no mineral column. Distinguish it from coarse fragments within soil. Use existing intact forest and high-severity fire management inputs and their matching surface properties. Report what each management change does to cover, interception, infiltration and erodibility. Keep the underlying mineral profile fixed in cover pairs.

| Upper third | Middle third | Lower third | Purpose |
| --- | --- | --- | --- |
| Forest | Forest | Forest | Intact control |
| Burned | Burned | Burned | Disturbed control |
| Rock | Forest | Forest | Absorption below rock |
| Rock | Burned | Forest | Runoff, soil pickup and settling |
| Rock | Burned | Burned | Change lower cover alone |
| Forest | Burned | Rock | Reverse the sequence |

Use the rectangular C4 pair with a burned middle and either intact or burned lower cover first. Add C6 for the sediment profiles. Compare all six covers on the nine shapes for C1–C6, reusing identical earlier runs. Use rectangles or equal patch areas for reversal. Name the changes in soil location and storage that accompany moving exposed rock. Compare concentrated and uniformly distributed exposure under common vegetation, holding rock area and mineral properties fixed.

Separate distance and area effects. At a fixed 100 m rock boundary the converging, rectangular and diverging slopes receive 840, 600 and 360 m³ of rain on rock in a 60 mm storm. For a second comparison keep the first two widths at 100 m and use 160, 120, 80, 40 m or the reverse for the receiving forest. Keep the lower 200 m homogeneous for this pair. That holds rock area and boundary distance fixed while varying the receiving widths. Check the volume entering the forest directly.

## I4. Simplify one map in steps

Start with the convex converging rock–burn–forest case and C4, the 60 mm storm on wet ground. Use C6 as a second worked event to trace the response through six hours. Compare two rectangles. The fixed-distance version keeps boundaries at 100 and 200 m. The area-preserving version gives each original element a length equal to its area divided by 100 m. Its six lengths are 75, 65, 55, 45, 35 and 25 m. Land boundaries move to 140 and 240 m. Sample the same longitudinal curve at the new boundaries. Report that lengths and local gradients change with this choice.

Carry the original assignments to the area-preserving rectangle. Start with no soil under rock, 600 mm under the burn and 300 mm under intact forest. Simplify one input at a time.

1. Give all mineral ground one profile with the same total pore capacity. With uniform pore volume per unit depth the mean mineral depth is 487.5 mm. Check the prepared profile.
2. Give the burned and intact patches the same forest management. Keep outcrop in place. Record all surface properties that change with management.
3. Spread 1.4 ha of exposed rock evenly across all elements. Give every mineral fraction the common profile, including ground formerly under rock. Match vegetation across the slope in the rock-placement control. Track any changes in canopy interception, pore volume and opening water separately.
4. Merge the six columns into one with the same exposed fraction, profile, land use and longitudinal curve. Compare this result with a dominant-cover approximation that also omits outcrop, and report how much mineral area this adds.

For each step show the preceding case and the original. Repeat the lower-cover test wherever the map can distinguish that patch. Repeat on a concave widening slope and compare the dry and wet storms. Attribute stepwise differences to this order of simplification. Interactions can change the answer in another order.

## What to save and check

- Save section-level inputs and daily and hourly water balances. Track rain reaching the ground, infiltration, runoff, lateral flow, bottom drainage, soil return, evapotranspiration, surface and soil stocks, transfers in transit and outlet volume. Check nonnegative stocks, receiving hours and conserved boundary volumes. Separate internal return from water leaving the hill.
- Report hourly mean discharge, peak hour and volume per second per meter of local width. Pair them with flow depth, gradient, shear stress, critical stress and sediment transport capacity. Compare time and distance on common axes.
- Preserve all five sediment particle classes. Reconstruct changes in moving sediment between the 101 calculation points per element before summing positive and negative changes separately across time. Show kg, kg per meter along the slope and kg per square meter using local widths. Check incoming mass plus gains against losses, outgoing mass and any change in transit. Follow the [station accounting limits](../../user-guide.md) and [Blackwood method](../20261231_wbt_variable_width_mofe/stage4c/hourly/length.md#method-and-verification). Use total deposition across the hill for capture comparisons. Show location separately.
- Keep every case and exception. Investigate failed balances, class deficits and schedule sensitivity before interpreting differences. Publish the input manifest, reproducible methods, numerical tolerances, paired results, largest differences with times and locations, and verification records alongside each report.
