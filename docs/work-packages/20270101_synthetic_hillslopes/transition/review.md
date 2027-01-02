# Review of the switch back to hourly soil exchange

1 January 2027 · [Report](../transition.html) · [Methods](README.md) · [Procedure](../review.md)

Three independent readers reviewed the draft before charting. Three fresh readers checked the rendered preview. The identifiers below give the first twelve characters of the SHA-256 digest.

## Draft 1317eb25b41a

| Reader | Finding | Change |
| --- | --- | --- |
| Watershed practitioner | The title implied that rain eased. “Permission to infiltrate” obscured the mechanism. | Name the change in exchange interval. Describe the delayed use of space that drainage freed. |
| Hydrologist | The text inferred a forcing history from flow. A one-hour intervention and a longer trigger could sound identical. | Describe the declining fixed-ten outlet discharge. State which hour changed and separate the full-history policies. |
| Accessibility reader | The hour labels, line identities and scores needed definitions before the figures. | State interval starts in text, name each line, vary markers and dashes, and give the data in a captioned table. Define both deposition measures. |

## Rendered preview ab81f31a04e0

The preview contained one measured timing block. The final report uses four.

| Reader | Finding | Change |
| --- | --- | --- |
| Watershed practitioner | “Improved” could suggest field validation. The exchange definition came late. | Name the finer simulation, define exchange first and place peak timing with the water comparison. |
| Hydrologist | All sections changed at once. The last section’s intake alone could not explain the outlet volume. | Give inflow, uptake and storage changes on both hillsides. Distinguish hourly return timing from its volume. |
| Accessibility reader | Four tables needed horizontal scrolling at 320 pixels. Keyboard navigation worked. | Explain scrolling and keyboard access before the first table. Specify the timing repetitions. |

## Final report a3d948e3a8f4

The three preview readers rechecked the revised artifact. The practitioner confirmed the order and interpretation, the hydrologist reconciled the storm budgets and four timing repetitions, and the accessibility reader verified the narrow layout and keyboard instructions. They reported no outstanding findings.

Chromium 147 opened the standalone file offline and the generated page under `/wepp-forest-rs/` at 320, 375, 720 and 1440 pixels. We checked the skip link, keyboard scrolling in all five table regions, heading cells, matching chart and table captions, links on the built site and the download. Both versions exported identical CSV bytes. The data remained available with scripts disabled. The keyboard check uses the right arrow for horizontal scrolling. End did not reliably move the table horizontally. We did not run a screen reader.
