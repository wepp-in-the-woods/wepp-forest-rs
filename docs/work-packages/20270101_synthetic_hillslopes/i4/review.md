# Independent review of the simplification report

[Report](../simplification.html) · [Methods](README.md) · [Study](../package.md) · [Review tasks](../review.md)

On 1 January 2027 three independent readers reviewed the [outline](outline.md) before chart construction. Three new readers reviewed the rendered report and rechecked their findings. Identifiers below give SHA-256 prefixes.

| Revision and reader | Finding | Change and verification |
| --- | --- | --- |
| Draft e68276d63112 · practitioner | The two rectangles lacked distinct names and a clear reason for the first change. | Name them by what they keep. Show the 240 m³ reduction in rain on rock. Distinguish the 317 kg the lower forest added from the 9,501 kg the lower burn added. |
| Draft · hydrologist | The rounded difference, burn grade and attribution of storage needed correction. | Subtract before rounding to 1,733 kg, compute the length average of 35.3%, and show both pore capacity and opening water. Keep the timing control alongside deposition. |
| Draft · accessibility | Readers needed definitions of pickup and return and keyboard equivalents for the plots. | Define the processes in the worked example. Pair figures with named tables, give hour controls and export the values. The next group checked the HTML. |
| Render e3f6f756d3bf · practitioner | The weekly comparison skipped the first storm hour. | Add 782 vs 775 m³ entering the burn and 2,930 vs 3,655 kg of pickup in the first burned section. The reader recovered both storms and reset, checked the CSV and distinguished the 1 January soil flow from the 7 January storm. |
| Render · hydrologist | Opening water alone cannot identify drainage. Management includes erodibility. The 08:00 outlet mass came from the final section. | Give actual stocks, 20.27 vs 23.62 Pa shear stress, the joint cover changes and zero crossing at 250 m. The reviewer verified all three first-hour rows, the 0.82 kg source and the timestamp in the no-storm control. |
| Render · accessibility | At 320 pixels the units selector lost focus when its parent hid. Two references remained when scripts were off. | Keep the selector visible. Reveal the explorer link with the controls and point to the profiles CSV. The reviewer retained focus through three changes, checked all nine static tables and followed the active page links without scripts. |

All three readers cleared revision `91e5f6f7620e`. Earlier reports retain their original model revisions.

## Browser and data checks

We tested Chromium 147.0.7727.15 on Linux offline and under `/wepp-forest-rs/` in the staged site. At 320, 375, 720 and 1440 CSS pixels the document fit the viewport. Wide tables scrolled within their regions. The checks included 200% page scaling, reduced motion, keyboard hour changes and endpoints, interval rows, both CSV downloads, the no-rain control, timing and geometry changes, and reset. Reset reproduced the original selection export byte for byte. With scripts disabled the worked story and nine tables remained available. A separate check decoded all 312 embedded histories and compared hourly outflow, peak flow, delivered sediment and both spatial sums against the saved totals.

Orca 46.1 on a virtual Linux display navigated the first-hour table, announced both selected plans and read the 08:00 surface and soil water rows. It distinguished “Unavailable” at the divide from zero infiltration and reported 73.627 m³ entering the first forest section. On reset it announced both 06:00 results and read 781.839 m³ entering the first burn on the map. We inspected Orca’s speech log without audio playback. We did not test a physical phone, other browser engines or other screen readers.
