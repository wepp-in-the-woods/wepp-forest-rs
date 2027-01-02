# Reader checks for the rectangular exchange study

1 January 2027 · [Report](../exchange.html) · [Methods](README.md) · [Review procedure](../review.md)

Three fresh readers reviewed the [draft](outline.md) before charting. Three different readers reviewed the rendered file. Identifiers below are SHA-256 prefixes.

## Draft and decision question

The original draft `b632c9f7b789` proposed a soil exchange sensitivity test. The updated decision brief `ecb0dc41fb69` restricted interpretation to the same rectangle under different schedules. We kept that brief with the draft to document the scope change.

| Reader | Issue | Change and check |
| --- | --- | --- |
| Practitioner | The introduction conflated routing and exchange. The extra hour lacked a comparator. | State the three intervals separately. Compare refining the peak hour alone with keeping the next hour. Show incoming water and the outlet response. |
| Hydrologist | Identical weather did not establish equal opening stocks. The earlier pair used different histories. | Separate the continuous and storm-only tests. Compare 06:00 stocks and specify the reference for each gap. Trace lateral outflow after surface delivery reaches zero. |
| Accessibility reader | The first difference lacked an interval. A combined table would mix daily sediment and hourly water. | Give the first intake difference in text. Split the water and sediment tables. Name all three exchange schedules. |

## Rendered file

The independent group checked `5c275a26af86` and rechecked `06229a883c58`.

| Reader | Issue | Resolution |
| --- | --- | --- |
| Practitioner | The opening omitted the flood routing caveat. The shorter storm’s runoff reversal appeared only in the detailed tables. | State the current rule and caveat up front. Show 461.16, 214.49 and 304.07 m³ together. The reader recovered the recommendation and reversal without controls. |
| Hydrologist | The 4,057 kg comparison required an hour. The 350 example could imply a lasting volume change. One pooled percentage rounded incorrectly. | Limit the sediment comparison to 09:00–10:00, give the two-hour and daily contrasts, clarify trigger timing and round 3.90491% to 3.90%. The reviewer confirmed the values and interpretation. |
| Accessibility reader | At 320 pixels the fixed row header obscured long headings. The figure’s table omitted the cumulative basis. | Wrap column headers. Label the plot, table and CSV with accumulation since 09:00. The reader traversed every header and matched all 446 CSV values to 14 tables. |

## Tasks

In Chromium 147 on Linux, follow the skip link, read the worked storm and compare 09:40 cumulative infiltration, 252.08 and 386.70 m³. Open the sediment detail with the keyboard. Check 4,714.00, 295.14 and 295.06 kg for the longer storm, then 5,104.30, 5,065.24 and 5,065.13 kg for the shorter storm. Use the arrow keys in the scrollable tables. Download the tables using Enter. There is no changing model selection or reset state.

The offline file works without JavaScript. Orca 46.1 under Xvfb announced the schedule and unit headers, both storms and the cumulative plot and table labels. We read the generated speech log with the audio service disconnected. We did not test audio quality, physical phones or other screen readers.

The standalone and locally built `/wepp-forest-rs/` copies passed in Chromium 147.0.7727.15 at 320, 375, 720 and 1440 CSS pixels with reduced motion. At 200% zoom the viewport narrowed from 1,288 to 644 pixels. Scrolling stayed inside wide tables. The skip link, keyboard disclosures, scoped headers, local site links and the embedded download worked. Both downloads contained the same 446 data records byte for byte. The data colors against the plot background have contrast ratios of 5.49 and 6.46 to one. Square and circular markers distinguish the lines independently of color.
