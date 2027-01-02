# Reader review of the rock, fire and forest report

**1 January 2027** · [Report](../cover.html) · [Methods](README.md) · [Review procedure](../review.md)

Six fresh readers reviewed the work in two independent rounds. Revision identifiers below are SHA-256 prefixes of the standalone artifacts.

## Draft before charts

The first group read the [draft](outline.md), `26772d08a8b9`.

| Reader | Passage or task | Correction and verification |
| --- | --- | --- |
| Watershed practitioner | “Across 200 m” obscured the boundary. The transition from rock runoff to sediment lacked a source. | Follow rain into the middle burn and count water and soil where they enter the last hectare at 200 m. Define stress, capacity and changes in moving load at first use. The second reader recovered the outlet result from this sequence. |
| Hydrologist | Fixed upstream inputs did not guarantee identical inflow. Less surface water might look like permanent storage. | Show the first underground difference, opening soil stocks, first storm inflow and both exit routes. Check the small incoming mass difference and the 5.38 m³ combined outflow difference against the budgets. |
| Accessibility reader | The first differing stock and the first storm transfer need separate times. The longer storm needed a table with explicit hours, rain, transfers and both covers. | Give each row an hour and cover. Keep water and mass units visible. Add direct hour, section and interval selectors, navigation, exports and reset. The rendered review exercised these paths. |

## Rendered report

The second group examined `85ae542ce32e` and independently rechecked `9a3df36dfcdc`. The hydrologist also checked the final two wording refinements in `83099781cdeb`.

| Reader | Finding | Resolution and recheck |
| --- | --- | --- |
| Watershed practitioner | Explain interception on outcrop and label the first soil flows. The 10:00–11:00 row lacked outlet water. | Specify 5% canopy, name the receiving cover and add outflow at 300 m. The reader confirmed the water and sediment sequence, including 88.51 versus zero m³ at the outlet, and followed the new timing comparison. |
| Hydrologist | The six-hour delivery depended strongly on soil exchange timing. The wet narrowing control delivered soil return alone. Canopy and residue both intercept rain. Two adjacent deposition values almost tied. | Add the weekly and peak-hour timing tables, name the source of the 350 m³, correct interception and describe the broad maximum. The reviewer reconciled all 348 embedded histories and checked every timing row, the hourly exchange wording and the sole delivery hour. |
| Accessibility reviewer | Native keyboard reset could leave stale plots, controls and downloads. Two zeros displayed a minus sign. Disclosure labels repeated. | Rebuild after the browser resets the form. Normalize zero and distinguish all six labels. At 320 × 640 and 1366 × 768 the reviewer restored the longer storm and common-canopy cases with Enter and Space. Focus stayed on reset. Both downloads matched the original bytes. |

## Repeat the checks

1. Read the example without touching controls. The two surface conductivity inputs are 15 and 60 mm/h. The first different soil flow at 200 m occurred on 1 January at 00:00, 10.964 versus 11.306 m³. On 7 January at 06:00 the lower strips received 698.744 and 698.742 m³ over the surface. Weekly delivery was 10,560 versus 5,104 kg.
2. Use the longer storm button. At 08:00 the first half of the lower strip received and deposited 771.59 kg in both cases. At 10:00 the lower burn exported 970.902 kg and the forest exported zero. The forest sections deposited 260.455 and 370.419 kg. Check these against [the hourly records](hourly.csv) and download both profiles. Reset, then repeat from the common-canopy test with the first section selected.
3. In desktop Chromium 147 on Linux we used Orca over AT-SPI with keyboard events in Xvfb. We inspected the speech output log with the audio service disconnected. Orca read the worked 06:00 row with 20.57 and 6.23 Pa, announced the change to 08:00, read both 200–250 m case headers, 0 m³ out and unavailable stress, and returned to the 06:00 table after reset. We tested speech generation, not audio quality. Other screen readers and physical mobile devices remain untested.

## Standalone and site checks

We built the site from the staged files under `/wepp-forest-rs/`. The checker verified 111,351 internal links and 103 report payloads. Chromium 147.0.7727.15 loaded the site and the network-disabled standalone file at 320, 375, 720 and 1440 CSS pixels with reduced motion. At 200% browser zoom the viewport shrank from 1,288 to 644 CSS pixels. Both copies kept scrolling inside wide tables. The smallest measured contrast of the two data colors against the plot background was 5.49 to 1.

Both copies exposed all 348 landscape and weather combinations. We checked figure and table names, scoped headers, keyboard steps at both ends of the week, jump links, selection focus, reset, downloads and the 12 worked tables with scripts off. For both storms the 2,016 hourly records per comparison matched the worked-hour data. The 1,260 distance rows per comparison matched weekly station changes and hourly section sums at both resolutions, including the conversions to mass per length and area.
