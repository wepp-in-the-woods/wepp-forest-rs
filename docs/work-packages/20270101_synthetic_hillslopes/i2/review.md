# Reader review of the soil report

**1 January 2027** · [Report](../soil.html) · [Methods](README.md) · [Review instructions](../review.md)

Two groups of three fresh readers reviewed the draft and the rendered file separately. Each started with no inherited discussion or role in writing the material. The identifiers below give SHA-256 prefixes.

## Draft before charts

The [draft](outline.md), `0d69325acf61`, used the wet 12-hour storm, the first uphill release and the storm omission test.

| Reader | Issue | Remedy and verification |
| --- | --- | --- |
| Watershed practitioner | The lead gave 378.57 m³ and the first comparison gave zero twice. The opening did not identify the extra control. | Name the six-column pair first. Introduce the single column as a separate uniform-soil comparison. Distinguish lateral inflow from surface supply and account for the water left on the surface. |
| Hydrologist | Whole-profile space differs from the infiltration limit. The rise near midnight needed an explanation. | Measure the hourly soil stocks and the change at evaporation. The top two layers limit surface entry. Litter contributed 13.08 m³ to each of the last two columns during the final hour. Trace both sides of midnight. |
| Accessibility reader | The source, receiving hour and outlet needed to stay together without the diagram. Earlier changes in storage could obscure the first surface flow. | Name the location and time of each first event in the week. Give a transfer table with both current and delayed water. Include separate hour and section controls, jump, reset and text for unavailable values. |

## Rendered example and controls

The second group read the standalone report `7b5848d8d9f6` and rechecked corrections in `d7147df4440c`.

| Reader | Finding | Recheck |
| --- | --- | --- |
| Watershed practitioner | Starting with 37.04 m³ of space, the first two hours added 32.69 m³ but left 12.66 m³ available. The missing step was drainage. | Net drainage reached 8.32 m³. The soil gained 24.38 m³. The reader verified the revised explanation, storm changes and 2,016 exported hourly rows after reset. |
| Hydrologist | Earlier wetting had already produced flow before 7 January. The opening needed a date. Rounding hid a 0.004152 m³ direct transfer at 23:00. | Scope the two first hours to the comparison week. State that the narrowing pair already flowed before the storm. Preserve the small transfer in the table and CSV and separate lateral from bottom drainage. All 220 selectable cases matched the production records. |
| Accessibility reader | At 375 pixels, scrolling to depth hid the column that distinguished two identical distance labels. The worked CSV had the same ambiguity. | Combine soil and distance in a sticky row header. The reader confirmed both 250–300 m depths and all 13 unique labels in the revised table and export. Charts remained legible at phone width and 200% zoom. |

## Repeat the tasks

Keep a rectangle with uniform gradient and compare six 600 mm sections with the six-section profile that thins from 900 to 300 mm. Both share the wet lead-in. The uniform soil produced zero surface outflow in both storms below.

| Storm on 7 January | First surface outflow at 300 m | First return at 200–250 m | All return over week | Surface outflow over week |
| --- | --- | --- | ---: | ---: |
| 60 mm over 12 hours | 08–09, 7.427 m³ | 16–17, 5.117 m³ | 128.453 m³ | 378.570 m³ |
| 60 mm in one hour | 06–07, 271.618 m³ | 07–08, 9.940 m³ | 197.837 m³ | 533.899 m³ |

The accessibility reader moved to the following hour and last section with the keyboard. The table and export showed 5.117 m³ of earlier return and 53.043 m³ leaving the outlet. The narrowing omission shortcut gave 1,105.264 and 72.235 m³ over the week. Reset restored the original pair and hour.

- Linux Chromium 147.0.7727.15, offline file and local site under `/wepp-forest-rs/`. Checks cover 320, 375, 720 and 1,440 CSS pixels, reduced motion, keyboard controls, jump and focus, day boundaries, reset, captions, local links, downloads and the no-script example. Independent checks included native 200% zoom. The worked export has 229 values.
- Orca 46.1 with Chromium in a virtual display. We read section space at 06:00 and 08:00 and the selected 16:00–17:00 return under both soil headers. Changing to no new rain updated the spoken weekly outflow. With one column selected on the left, Orca read “Unavailable” beside a calculated zero on the right. Reset restored the original selection and the 5.117 m³ return. We inspected Orca speech output with the audio backend disconnected.
- The worked story remains available without graphics or scripts. The interactive data use browser decompression. We did not test audio quality, physical phones, other browsers or other screen readers.
