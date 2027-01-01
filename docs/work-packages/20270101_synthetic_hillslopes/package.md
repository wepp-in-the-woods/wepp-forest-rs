# What does a simpler hillslope leave out?

**Roadmap · 1 January 2027 · No simulations yet** · [Work packages](../README.md) · [Experiment design](design.md) · [Draft narrative](story.md) · [Report review](review.md)

A 60 mm storm drops 1,800 m³ of rain on three hectares. How much water and sediment leave the hillslope when we replace its changing width, soil depth and vegetation with one representative value for each? Where do those assumptions change the answer?

Build four standalone HTML reports for watershed managers. Start with a map and a pair of simulations. Let the reader follow water from the divide to the outlet and check each explanation against the plotted values. Finish with the decision about forest cover below a burn. These synthetic examples test how the model responds to its inputs. They cannot establish accuracy at a field site.

## Work sequence

| Stage and planned file | Comparison | Evidence needed to advance |
| --- | --- | --- |
| I0 · Prepare inputs | Build the nine shapes, assign soils and vegetation, and pilot the storms. | Check areas, relief, storage, rainfall, timing and water and sediment balances. Freeze the input list, model revision and report examples. |
| I1 · `geometry.html` | [Width and gradient](story.md#1-how-does-a-narrowing-slope-change-the-force-of-flowing-water) on uniform soils and cover | Separate discharge from discharge per unit width. Check the effect of the model's time steps. |
| I2 · `soil.html` | [Water returning to the surface](story.md#2-where-does-water-return-to-the-surface) with one and six soil columns | Locate soil inflow, return and downstream receipt. Repeat the wet history without the final storm. |
| I3 · `cover.html` | [Rock, fire and forest](story.md#3-can-a-forest-strip-retain-water-and-sediment-from-upslope) | Check the budget across each boundary. Isolate the effect of changing only the lower cover. |
| I4 · `simplification.html` | [One hillside, progressively simpler inputs](story.md#4-what-does-a-single-hillslope-average-hide) | Trace what each assumption changes. Explain which comparisons support a decision and where effects remain entangled. |

Start I0 with the equal-width rectangle and its equivalent width-by-element file. In parallel, prepare the common figure layout and the I1 worked example. Finish the reports in order so each answers the question the preceding report leaves open. Each report needs [fresh editorial, scientific and accessibility review](review.md#require-independent-review-twice) of its draft and its rendered text. Record the evidence and close findings before advancing. Publish links here and in the index as each report clears review.

## Boundaries

Use Forest-RS `1872d074` as the starting model revision. Keep experimental changes to timing or instrumentation in scratch builds. Record the actual source and patch identities with every run. Keep the production solver, run files and default settings intact.

Use the [Blackwood geometry experiment](../20261231_wbt_variable_width_mofe/stage4a/README.md), [sediment profiles](../20261231_wbt_variable_width_mofe/stage4c/hourly/length.md) and [production timing decision](../20261231_wbt_variable_width_mofe/stage4c/hourly/closeout.md) for context. A later study could replay selected rain and melt histories after review of I4. This work leaves the optimization campaign closed, the separate sediment allocation issue on hillslope 549 open, and the deferred Blackwood work on hold.
