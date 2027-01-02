# What does a simpler hillslope leave out?

**Complete · Four original reports and a paired rock storage replay · 1 January 2027** · [Work packages](../README.md) · [Experiment design](design.md) · [Draft narrative](story.md) · [Report review](review.md)

A 60 mm storm drops 1,800 m³ of rain on three hectares. How much water and sediment leave the hillslope when we replace its changing width, soil depth and vegetation with one representative value for each? Where do those assumptions change the answer?

## Revised results with rock fragments in soil storage

[How much water can rocky soil hold?](porosity.html) revisits all four studies on the integrated D6 model at `b9e97ca5`. The report pairs the earlier and corrected storage calculations under the same soil exchange rule. It keeps the original published results in a third row. Use the corrected runs for the current distributed default.

The distinction matters most in the six-hour example on a rectangle with exposed rock, a burn and a lower forest. The original cover report gave 4,714 kg of sediment. Updating the exchange rule gave 295 kg. Accounting for the space rock fragments occupy in soil raised delivery to 6,861 kg. The same storm with a lower burn delivered 17,144 kg under the corrected rule.

[Methods and replay](porosity/README.md) · [All four comparisons](porosity/comparisons.csv) · [Full-year changes](porosity/annual.csv) · [Hourly transfers](porosity/hourly.csv) · [Reader checks](porosity/review.md) · [Run-file migration](../../run-files/v1/README.md#distributed-hydrology-migration)

## Original studies

The reports and results below retain their original model revisions and earlier storage calculation. Follow the water through [width and gradient](geometry.html), [soil storage and return](soil.html) and [rock, fire and forest](cover.html). The [fourth report](simplification.html) brings those processes together. Each report works offline.

## Simplifying one hillside

[What does a single hillslope average hide?](simplification.html) starts with a narrowing hillside that steepens downhill. In the week of the 60 mm storm the map delivered 6,879 kg. Keeping patch distances reduced rock area and delivery fell to 5,147 kg. Keeping areas moved the burn onto steeper ground and delivery rose to 7,714 kg. Fixing the soil exchange interval at ten minutes changed each result by less than 0.1 kg.

All three plans let a manager compare burned and intact forest below the burn. With one land cover the model loses that distinction. In the longer storm the first forest section collected 1,377 kg in one hour. The next hour the forest contributed another 323 kg to the flow.

[Methods and replay](i4/README.md) · [All 312 results](i4/totals.csv) · [Spatial profiles](i4/profiles.csv) · [Independent reviews](i4/review.md)

## Production adoption

[Forest-RS `5c75d64c` adopted extended exchange](adoption/README.md) for connected rectangular hillsides. It matched the experimental results on five Blackwood rectangles and 312 synthetic histories. All mapped and single-section checks retained their previous outputs. The integrated rule used 8.4% more CPU than hourly exchange on the Blackwood rectangles. Regenerate the affected passes from day one. The reports below retain their original model revisions.

[Production replays](adoption/benchmark.csv) · [Full totals and largest daily changes](adoption/changes.csv) · [Run contract](../../run-files/v1/hillslope.md#distributed-hourly-model)

## When can a rectangle return to hourly exchange?

[Follow the two runoff spikes](transition.html). When the model switched back to hourly soil exchange, the surface could no longer use space that drainage freed within the hour. On 581, delaying the switch one hour moved the spike one hour. **Keep ten-minute exchange while any section with soil still sheds direct runoff. Honor pending exchanges across midnight.** This extension reduced the hourly volume gap from the 30-second calculation on all five rectangles. The pooled gap fell from 2.99% to 1.26%. Fixed ten minutes gave 1.23%. Daily deposition capture reached 87.97%.

[Methods and replay](transition/README.md) · [Review](transition/review.md) · [Storm hours](transition/events.csv) · [Infiltration and storage](transition/intervals.csv) · [Pooled results](transition/summary.csv) · [Individual hillsides](transition/scores.csv) · [Synthetic checks](transition/synthetic.csv) · [Timing](transition/benchmark.csv)

## Should connected rectangles exchange water more often?

[Read the soil exchange study](exchange.html). The first study proposed adaptive ten-minute exchange with one extra hour on connected rectangles. The switch tests above refine that recommendation. On five Blackwood rectangles, it reproduced 87.88% of daily deposition in the 30-second comparison, up from 70.29% with hourly exchange. It cost 8.3% more CPU. Daily runoff and sediment delivery moved closer on all five. Hourly runoff moved farther away on 350 and 581. The adoption above supersedes this initial proposal.

[Methods](exchange/README.md) · [Review](exchange/review.md) · [Synthetic cases](exchange/totals.csv) · [Blackwood scores](exchange/blackwood.csv) · [Switch hours](exchange/transitions.csv) · [Release costs](exchange/benchmark.csv)

## Rock, fire and forest

[Follow runoff and sediment across the burn](cover.html). Under 60 mm of rain in one hour, keeping forest on the final hectare reduced delivery from 10,560 to 5,104 kg. Water picked up less soil there. Neither hillside showed net deposition in any half-meter interval. The longer storm produced deposition in both lower strips. Changing soil exchanges from hourly to ten-minute intervals cut delivery with forest from 4,714 to 295 kg. Both calculations used hourly erosion.

[Methods and timing sensitivity](i3/README.md) · [Reader checks](i3/review.md) · [Case totals](i3/totals.csv) · [Section budgets](i3/sections.csv) · [Worked hours](i3/hourly.csv) · [Half-meter profiles](i3/profiles.csv) · [Daily water](i3/daily.csv) · [Sediment classes](i3/classes.csv) · [Largest differences](i3/differences.csv) · [Balances](i3/balances.csv) · [Run resources](i3/timing.csv)

## Soil storage and return

[Follow soil water back to the surface](soil.html). In a 12-hour storm on wet forest, uniform 600 mm soil produced no surface outflow from the rectangular hillside. Soil that thinned downhill produced 378.57 m³. Direct runoff reached the outlet during 08:00–09:00. The first soil return of the week occurred uphill at 200–250 m during 16:00–17:00. Removing the storm left no surface outflow on that rectangle but 72.23 m³ on a narrowing hillside.

[Methods and replay](i2/README.md) · [Reader checks](i2/review.md) · [All cases](i2/totals.csv) · [Worked hours](i2/hourly.csv) · [Soil layers](i2/layers.csv) · [Daily budgets](i2/daily.csv) · [Balances](i2/balances.csv) · [Run resources](i2/timing.csv)

## Width and gradient

[Open the first report](geometry.html) to follow the rain, discharge, force on the soil and sediment load from the divide to the outlet. Under a 60 mm one-hour storm the narrowing burned slope delivered 971 kg more sediment than the rectangle. Of that difference, 954 kg had already crossed the 250 m boundary. Matching the soil calculation intervals preserved the contrast.

[Methods and replay](i1/README.md) · [Review log](i1/review.md) · [Outlet totals](i1/totals.csv) · [Daily water](i1/daily.csv) · [Active hours](i1/hourly.csv) · [Half-meter loads](i1/stations.csv) · [Balances](i1/balances.csv) · [Run resources](i1/timing.csv)

## Pilot results

The [I0 pilot](i0/README.md) verified 768 one-year histories across 128 profiles. All 36 shared-width and explicit-width rectangle pairs reproduced the same ten output files. The wet 12-hour storm produced 128.45 m³ of soil return on the forest slope with shallower soil downhill. Removing that storm left zero return during the seven-day comparison. The [input manifest](i0/manifest.json) and [worked examples](i0/README.md#freeze-the-report-examples) now define the report cases.

## Work sequence

| Stage and report | Comparison | Evidence needed to advance |
| --- | --- | --- |
| I0 · [Inputs and checks](i0/README.md) | Nine shapes, single-column and landscape controls, six weather histories | Complete. [Section inputs](i0/profiles.csv) · [Case results](i0/checks.csv) · [Replay](i0/README.md#reproduction) |
| I1 · [Width and gradient](geometry.html) | [Width and gradient](story.md#1-how-does-a-narrowing-slope-change-the-force-of-flowing-water) on uniform soils and cover | Complete. [Matched calculations and water budgets](i1/README.md) · [Independent reviews](i1/review.md) |
| I2 · [Soil storage and return](soil.html) | [Water returning to the surface](story.md#2-where-does-water-return-to-the-surface) with one and six soil columns | Complete. [Transfer timing and controls](i2/README.md) · [Independent reviews](i2/review.md) |
| I3 · [Rock, fire and forest](cover.html) | [Rock, fire and forest](story.md#3-can-a-forest-strip-retain-water-and-sediment-from-upslope) | Complete. [Pathways and timing](i3/README.md) · [Independent reviews](i3/review.md) |
| I4 · [Simplifying one hillside](simplification.html) | [One hillside, progressively simpler inputs](story.md#4-what-does-a-single-hillslope-average-hide) | Complete. [Step comparisons and timing](i4/README.md) · [Independent reviews](i4/review.md) |

The six weather histories include zero responses and a reversal in how a rectangle changes sediment delivery. They answer the illustrative question. Additional synthetic storms would not establish field accuracy. A separate validation study would need measured storm inputs, runoff and sediment.

## Boundaries

I0–I3 used Forest-RS `1872d074` as the starting model revision. Preserve those histories. Keep experimental changes to timing or instrumentation in scratch builds. Record the actual source and patch identities with every run. Keep any timing overrides out of production and the run files.

Use the [Blackwood geometry experiment](../20261231_wbt_variable_width_mofe/stage4a/README.md), [sediment profiles](../20261231_wbt_variable_width_mofe/stage4c/hourly/length.md) and [production timing decision](../20261231_wbt_variable_width_mofe/stage4c/hourly/closeout.md) for context. This work leaves the optimization campaign closed, the separate sediment allocation issue on hillslope 549 open, and the deferred Blackwood work on hold.
