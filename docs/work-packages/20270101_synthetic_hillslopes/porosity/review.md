# Independent review of the paired storage report

[Report](../porosity.html) · [Methods](README.md) · [Study](../package.md) · [Review protocol](../review.md)

Six independent readers reviewed the study on 1 January 2027. The first three reviewed the [draft](outline.md) before chart production. Three new readers reviewed the rendered file. Revisions use SHA-256 prefixes.

| Revision and role | Issue | Change and recheck |
| --- | --- | --- |
| Draft 1ef6af44090e · practitioner | The opening example stopped before the reader could trace the sediment. | Start with the six-hour storm. Follow flow across the burn and both forest sections. Define retention as entering minus leaving. |
| Draft · hydrologist | The 295 kg result used the current exchange rule. The historical report gave 4,714 kg. | Label the three calculations separately. Explain that equal exchange rules can produce different exchange hours. |
| Draft · accessibility | Two similar rounded outflows obscured the width comparison. | Name both shapes and storage rules, use two decimals and tabulate both returning sections with hour and distance. |
| Render ac5ef7ce1d67 · practitioner | The first local difference before the outlet was hard to trace. | Identify the midnight soil transfer and the first two storm hours. The reader changed storms, checked exported values and recovered the opening example. |
| Render · hydrologist | Connect the drop in settling to direct outflow and state when peak flow occurred. | Add 12.78 and 1,067.84 m³ of direct outflow and the 06:00 peak. Check the connected exchange wording against both geometries. |
| Render · accessibility | Scrolling hid storage labels, and the CSV repeated keys. Readers needed hourly controls. | Combine storage and distance in row headers and CSV keys. Add a time selector and previous and next hour buttons for the worked histories. |

On revision `fe2aba034c73` the readers verified both the opening and changed selection, including 295.14 and 5,507.58 kg in the 09:00 hour. The accessibility reviewer checked all 228 worked export keys and 268 per selected example for uniqueness, keyboard focus at 320 and 1440 pixels and reset. The hydrologist checked the final timing clarification on `c773c9fda022`.

Chromium 147.0.7727.15 on Linux exercised the standalone file offline. Tests covered all 868 combinations, widths of 320, 375, 720 and 1440 pixels, reduced motion, no-script tables, keyboard controls and both exports. Orca 46.1 on a virtual display read both forest rows and units, the changed map result of 11,193.71 kg and the reset values of 295.14 and 6,860.54 kg. We inspected the speech log without audio playback. We did not test other engines, screen readers or a physical phone.

The staged site under `/wepp-forest-rs/` passed the same browser tests and both downloads. Browser zoom at 200% reduced a 1,288 pixel viewport to 644 pixels with local table scrolling. The final methods edit changed only the sentence on when the next exchange begins.
