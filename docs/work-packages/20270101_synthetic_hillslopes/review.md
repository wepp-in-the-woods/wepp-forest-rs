# How to review each hillslope report

[Study plan](package.md) · [Reading order and draft text](story.md) · [Viewer instructions](../20261223_pages_viewer/package.md)

## Give readers a complete example first

Each report must work as a standalone file. Open with a specific question, show the pair and name the input that changes. Follow rain to the soil, water to the next patch and sediment to the outlet. Put the answer and the values that support it beside each figure. Finish the example before offering other storms or layouts. The default view must tell the entire story without requiring a click.

Use active sentences. Give the process a subject and a direction. For example, “Water from the rock entered the forest at 100 m” identifies the source and destination. Give the amount, time and units when the data support them. Explain a process where the reader first encounters it. Expand abbreviations in each file. Keep implementation names in methods and explain their purpose. Keep study codes, raw field names and run labels out of headings, legends and controls.

Distinguish an input, a model calculation and an interpretation. Name what changed alongside what stayed fixed. Use the actual water and sediment budgets to test an explanation. Where factors move together, identify them. Report small changes, opposite signs, zero flows and unresolved effects. Reserve field claims for field evidence.

## Build for a reader who cannot see or operate the chart

- Use one descriptive page heading, ordered sections, a skip link and visible links to the data, methods, owning package and next available report. Preserve reading order when panels stack. Describe the storm and selected landscape in text.
- Give each figure a question, units, short text answer and an adjacent accessible table with caption, row and column headers. Summarize the spatial pattern and timing, including peaks, reversals and zero transfers. Provide the plotted values in the document and as a CSV download. Keep unavailable measurements distinct from zero.
- Describe each diagram from the divide downhill. Give each section’s start and end distances, width, soil depth, cover and direction of transfer in a table. Name what stays fixed. Give each figure and its table the same descriptive name.
- Draw the divide on the left and the outlet on the right for every distance plot. Label axes, land boundaries and flow direction. Use the same ranges for paired plots. Pair color with line styles, symbols, direct labels or patterns. Show profile and plan views together. State any vertical exaggeration.
- Use labeled native controls with visible focus. Offer previous and next hour buttons and a direct hour selector. Support keyboard and touch for every action, including selecting a station, reading a value and exporting. Provide the same detail without hover or dragging. Keep motion off by default. Respect reduced motion.
- When a selection changes, update the answer, plots, units, tables and export together. Keep focus on the control and announce a concise selection summary. Give the reader a reset control. Keep the default findings and tables readable without scripts.
- Use the [shared theme](../../../tools/pages/theme.css) and [Blackwood layout](../20261222_s8_blackwood/calibration/viewer.html). Embed data, scripts and styles in the download. Include a descriptive title, study metadata, evaluated model revision, input scenario, comparison period and experiment date. Give later corrections their own revisions and links.

## Require independent review twice

For **each** of the four reports, dispatch fresh subagents with no inherited conversation and no role in writing the material. Review the actual section order, headings, lead paragraphs, definitions, captions, controls and closing claims. Run the first round on the outline and draft text before building charts. Run the second with new readers on the rendered file and its tables before linking it as complete. The planning review cannot clear a later report.

| Reader | Task | Evidence to return |
| --- | --- | --- |
| Watershed practitioner | Read the default example from top to bottom without touching controls. Explain what changed, what happened and why. | First missing step, unexplained term or distracting detour. Quote the text and propose a clearer sentence or sequence. |
| Hydrologist | Check the pathway and chronology against the model, inputs and budgets. Check the meaning of every quantity, unit and comparison. | Tie each causal claim to a simulated contrast. Identify alternative explanations, unknowns and any incorrect definition. |
| Accessibility reviewer | Follow the same question using headings, text and tables alone. Then use keyboard controls and a narrow screen. | Record where the same answer or value becomes hard to find, read or operate. Give a reproducible task and a correction. |

Record the date, artifact revision, reviewer role, passage or figure, issue, remedy and recheck in a review log for each stage. Resolve contradictory recommendations against the model and the reader's task. Revisit changed claims and navigation with independent readers. Withhold completion while a factual error, unexplained term, broken causal step or inaccessible result remains. Distinguish planning feedback from checks that require the rendered HTML.

## Verify both copies

Run the [site build and link checks](../20261223_pages_viewer/package.md#local-verification). Test the site under `/wepp-forest-rs/` and the standalone file with the network disabled. Check desktop and narrow phone widths, 200% zoom, text contrast, reduced motion, heading order, focus, reset, keyboard-only use and CSV values. Keep scrolling local to wide tables. Test a screen reader on the worked example and a changed selection. Record browser, device, assistive technology, tasks, results and any untested cases. Automated checks supplement direct use.

Ask a reader to locate the two input values, the first hour and location where the histories diverge and the outlet consequence. Have them repeat the task with a second storm and recover the original example. Compare their answers against exported rows. Check every worked example against the run records before publishing. Link each finished report alongside its methods, review log and downloadable data in the package.

For the screen reader check, locate a named section and hour, read both cases and units from the table headers and distinguish zero from an unavailable transfer. Change the storm, hear which result changed, reset and return to the original row.

## Planning review on 1 January 2027

Three fresh readers reviewed the initial structure and draft text. A fourth reviewed the revised narrative and design together. These checks cover the plan. No HTML report or simulation results exist yet.

| Reader | Problem in the draft | Change and check |
| --- | --- | --- |
| Watershed practitioner | The lower-forest question changed the middle patch. | I3 now holds rock and burn fixed and changes only lower cover. The two worked cases have the same upstream assignments. |
| Hydrologist | Station totals could imply that the solver distinguishes all pickup and settling. | I3 explains cancellation within an interval. The [run guide](../../run-files/v1/hillslope.md#distributed-hourly-model) also distinguishes the outlet and internal return schedules. |
| Accessibility reviewer | Readers needed the geometry and selected hour without a graphic. | Each figure has a named table and a text summary. The rendered review requires a screen reader task across storm changes and reset. |
| Independent recheck | The draft said the middle burn changed area and moved rock before matching soil storage. | Its widths sum to 200 m across two 50 m sections, so it retains 10,000 m². I4 now matches the mineral profile before redistributing rock. The 60 mm comparison precedes the 100 mm event. |
