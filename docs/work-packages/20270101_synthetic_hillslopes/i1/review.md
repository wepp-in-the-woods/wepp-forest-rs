# Width and gradient report review

**1 January 2027** · [Report](../geometry.html) · [Methods and data](README.md) · [Review tasks](../review.md)

Two independent groups read the material. Each group included a watershed practitioner, a hydrologist and an accessibility reviewer. Each started with a fresh context and no authorship role. The earlier planning review covered the series separately.

## Before charts

Draft SHA-256 prefix `6b57afbea042`. The [outline](outline.md) follows the two burned slopes through the storm.

| Reader | Passage and problem | Change and check |
| --- | --- | --- |
| Practitioner | The opening omitted the actual widths. The rain paragraph jumped straight to discharge. | Name 100 m and 150 to 50 m in the opening. Follow ground input, infiltration and the first 50 m transfer. Explain why runoff continues after 07:00. |
| Hydrologist | The first-hour gains at the foot of the hill reverse in the next hour. The draft left that reversal unresolved. | Add the incoming mass, gain, loss, capacity and exported mass for both hours. Check 954 of 971 kg already at 250 m. Limit the timing claim to these simulations. |
| Accessibility reader | The first difference in total flow occurs before the difference per meter. Readers needed both locations and units without the plots. | Give 50 m and 100 m in the narrative. Use matching captions and tables, a selected section link, zero and unavailable values and reset. Check with both storms below. |

## Rendered review

First HTML `66bb30794c60`. The readers revisited the revised file `1065ccbad39c`. In `31249dcc6b00` readers verified the water depth label and coordinates for individual rows. The final standalone file `966c4e338098` keeps two decimals for the sediment difference and puts the selection link target in the static markup so the site checker can resolve it.

| Reader | Finding | Remedy and recheck |
| --- | --- | --- |
| Practitioner | The first reading explained the reversal but skipped water in motion after rain. The selection export gave liters under cubic meters and copied the selected position into the first-difference row. | Explain the 3.57 m³ infiltration difference in the second hour. Expand the model name. Export the actual boundary, time and m³. The reader located 50 m in both storms, navigated to the wet hour and recovered an identical dry export on reset. |
| Hydrologist | Local soil return precedes receipt in the next section. The original discharge included it too soon. Outlet stress fell to 7.25 Pa. Rill depth could suggest incision. | Use incoming water in the next section for an internal crossing. For intact forest on the flattening narrowing slope, 10.335 m³ emerged at 250 m during 12–13 and crossed in 13–14 at 2.871 L/s. The reader verified this example, the wet lead-in, the matched comparisons and all production totals against I0. Name water depth and distinguish it from channel incision. |
| Accessibility reader | Three desktop columns separated a figure and table. Button focus and select borders lacked contrast. Small tick labels clipped. | Use two columns, stack on narrow screens, darken focus and borders, widen the axis margin. The reader repeated the task at 375 and 1,440 pixels and native 200% zoom. Focus contrast reached 6.95 to 1 and borders 4.28 to 1. The small labels fit. |

## Reader task and verification

Both cases use a uniform gradient, severe burn and usual intervals. The narrowing hillside starts 150 m wide and ends 50 m wide. The rectangle stays 100 m wide. The first-difference search compares hourly volumes to the nearest liter from midnight on 7 January. Hourly values in the report use local time.

| Storm | First difference | Rectangle and narrowing at 50 m (m³) | Outlet water (m³) | Outlet sediment (kg) |
| --- | --- | ---: | ---: | ---: |
| Dry, one hour | 06–07 | 110.015 and 165.023 | 547.798 and 551.371 | 6,485.624 and 7,457.068 |
| Wet, six hours | 09–10 | 64.306 and 96.459 | 302.368 and 835.508 | 3,960.754 and 4,496.082 |

The accessibility reader selected 09–10 in the wet six-hour event, the first section and 49.5 m. The station loads reached 35.718 and 53.577 kg. Previous and next hour, keyboard jump, download and reset worked. The no-script view retains 11 tables and eight figures. The worked CSV includes 211 values.

On Linux, Orca 46.1 read the discharge table with both case headers and 138.397 and 133.324 L/s at 300 m. We changed the storm to wet six hours and then no new rain. The live region announced the selected hour, section, both cases and weekly deliveries. In the hour without new rain the table distinguished zero runoff from unavailable water depth. Reset restored the dry one-hour storm and the original values. We checked Orca’s speech output log in a virtual display with Chromium, keyboard events and the audio backend disconnected. We did not assess synthesized audio quality, other screen readers or physical phones.

The browser checks cover Chromium 147.0.7727.15 on Linux, the local site under `/wepp-forest-rs/` and the standalone file offline. At 320, 375, 720 and 1,440 CSS pixels we check document width, figure and table names, keyboard navigation and reset, local links, both storm exports, day boundaries and reduced motion. At desktop width we also compare all 216 six-section case and schedule totals against the embedded records. The phone-width check includes a separate run with scripting disabled. The site build and local link check use the [viewer commands](../../20261223_pages_viewer/package.md#local-verification).
