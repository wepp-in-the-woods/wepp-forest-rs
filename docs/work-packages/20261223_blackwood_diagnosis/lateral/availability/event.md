# H572 and the May 19, 2005 pulse

[Interactive profiles](availability.html#soilview) · [H572 summary](h572-summary.csv) · [Event hours](h572-event.csv) · [Hourly input swaps](swaps.csv) · [All three hills](hill-periods.csv)

**The 51.55 mm transfer came from switching the calculation on a wet profile.** With the hourly rule operating since January 1980, H572 transferred 10.45 mm from layer 2 at hour 14. Changing the soil history also changed which layer supplied lateral water. The decisive wetting occurred on May 18.

## Identical soil entry, different storage

H572 has one OFE. Throughout the 720 hours from April 19 through May 18, the soil input series agreed across all four histories. It totaled 110.768 mm. Over those 30 days the original profile passed 22.743 mm net across the 200 mm boundary into layer 3. The hourly profile passed 86.282 mm. Both started April 19 with less than 10 mm of liquid above wilting across the entire column.

**All of the net transfer across 200 mm occurred on [May 18](h572-prior.csv).** Soil entry totaled 106.171 mm that day. Hours 12–14 alone supplied 91.013 mm. At the start of hour 12, both profiles held 5.45 mm above wilting in L2. By the end of hour 14 the difference in that layer alone was 23.56 mm. The large transfers warrant scrutiny even in the continuous run. The largest hourly L2 transfer across these 38 days was 35.151 mm in C10, during the previous day's pulse.

| May 18 | Soil entry, mm | D10 L2 down | C10 L2 down | D10 L2 close | C10 L2 close |
|---|---:|---:|---:|---:|---:|
| Hour 12 | 30.30 | 0.59 | 3.52 | 20.61 | 20.65 |
| Hour 13 | 30.35 | 1.22 | 16.58 | 35.76 | 31.66 |
| Hour 14 | 30.36 | 1.86 | 35.15 | 50.87 | 27.32 |

At midnight on May 19, total liquid above wilting was nearly equal, 111.11 mm in D10 and 110.79 mm in C10. The difference was where the water sat. Here are opening depths in mm above wilting at the original anisotropy.

| Layer | Capacity | D10 midnight | C10 midnight | D10 before h13 | C10 before h13 |
|---|---:|---:|---:|---:|---:|
| 1 | 56.69 | 36.58 | 10.43 | 29.59 | 10.38 |
| 2 | 56.69 | 51.33 | 13.93 | 49.04 | 13.40 |
| 3 | 126.67 | 20.27 | 17.17 | 31.94 | 12.77 |
| 4 | 126.67 | 2.92 | 21.55 | 12.27 | 13.88 |
| 5 | 126.67 | 0.01 | 24.47 | 1.07 | 15.76 |
| 6 | 126.67 | 0.01 | 23.25 | 0.01 | 54.08 |
| **Top 200 mm** | | **87.91** | **24.35** | **78.63** | **23.78** |
| **Below 200 mm** | | **23.20** | **86.44** | **45.28** | **96.50** |

Both runs had 66.74 mm of rain plus melt that day. The surface calculation responded to the soil state. At hour 13, soil entry was 34.742 mm in D10 and 38.497 mm in C10. The original rule left layer 2 full after 8.912 mm of upward redistribution, opening the shallow pathway. The hourly rule let 12.783 mm through L2, kept L2 below capacity and drew lateral water from L6. At hour 14 the original profile opened with 56.688 mm in L2. The hourly profile opened with 29.604 mm.

## Separate the opening profile from the rule

Replay the hour-13 opening stocks under each vertical rule with the same sequence of D10 soil inputs. The swap test propagates those columns through hour 23. The test ends before evaporation and root extraction. These are local tests. The four full histories use their own infiltration and feedbacks. Values are in mm.

| Opening profile | Active rule | L2 down h13 | L2 down h14 | L1 lateral h13–23 | L6 lateral h13–23 |
|---|---|---:|---:|---:|---:|
| Original | Original | 2.501 | 2.148 | 11.276 | 0 |
| Original | Hourly | 60.000 | 27.810 | 0 | 2.813 |
| Hourly | Original | 1.016 | 1.063 | 0 | 4.095 |
| Hourly | Hourly | 10.828 | 9.447 | 0 | 4.992 |

Only the original opening profile with the original vertical rule produced a shallow debit. This remained true using the C10 input sequence, including its larger pulse. The hourly rule on the inherited profile can move a large transient volume. Switching at hour 13 sent 60 mm down immediately. Switching only at hour 14 sent 51.549 mm. Applying the hourly rule to its own hour-14 profile with D10 inputs sent 10.920 mm. Using the actual C10 inputs sent 10.449 mm. The entering state explains most of the discrepancy. These simulated stocks have no independent field validation.

## Did the lateral flow cap bind?

No. The [lateral accounting](lateral-limits.csv) covers 403,248 hourly calls per OFE per history, including warm-up. In the 6,451,968 calls across H572, H90 and both OFEs of H417 there were 1,826,358 positive requests. None exceeded the drainable stock. The largest request relative to supply was 12.38% on H417 OFE 1 at ratio 25. This check is limited to those four OFEs.

At [hour 14](lateral-hours.csv) the vertical exchange and lateral withdrawal are different fluxes. The model caps the lateral request at the water above the threshold in eligible layers. The vertical rule determines which of those layers can contribute.

| H572 at hour 14 | L2 down, mm | Lateral demand, mm | Drainable stock, mm | Actual lateral, mm | Source |
|---|---:|---:|---:|---:|---|
| D10 | 2.148 | 1.809 | 43.713 | 1.809 | L1 |
| D25 | 2.148 | 4.116 | 41.050 | 4.116 | L1 |
| C10 | 10.449 | 0.392 | 47.341 | 0.392 | L6 |
| C25 | 10.449 | 0.392 | 47.341 | 0.392 | L6 |

C10 has more eligible water at this hour but much less lateral demand. It draws on a different layer with lower lateral conductivity.

## Response at the hill toe

H572's original profile is mixed. The first 130 mm of the measured horizons carry the tuned ratio. After mapping, the effective horizontal to vertical conductivity ratio in L1 and L2 changes from 6.85 to 16.60. L3–L6 retain 1. The change increases and shortens the original shallow burst. Under the hourly rule only L6 supplies lateral water on May 19. The complete C10 and C25 H572 binary passes match byte for byte across all 46 years.

| H572 | D10 | D25 | C10 | C25 |
|---|---:|---:|---:|---:|
| Hours with positive lateral flow | 7 | 4 | 24 | 24 |
| Highest hourly lateral depth, mm | 1.871 | 4.534 | 0.598 | 0.598 |
| May 19 lateral, mm | 11.276 | 15.510 | 8.943 | 8.943 |
| May 19 surface, mm | 2.791 | 2.791 | 0 | 0 |
| May 19 total delivery, mm | 14.068 | 18.302 | 8.946 | 8.946 |
| May 16–22 total delivery, mm | 22.482 | 26.572 | 68.529 | 68.529 |

This response has a strong time dependence. D10 delivered 70.66 mm over May 20–26, C10 delivered 153.48 mm. For the full scored period, average annual surface delivery fell from 18.36 to 1.18 mm, while lateral delivery rose from 1290.99 to 1327.25 mm. These local changes can affect erosion as well as discharge.

The other two hills responded differently. May 19 delivery rose from 47.39 to 58.56 mm on H90 and from 48.15 to 62.02 mm on H417 in the ratio-10 pair. C25 yielded 60.73 and 74.28 mm respectively. The H417 OFE 1 transfer is internal. H417 values here use only water exiting the last OFE divided by whole-hill area. The profile viewer shows local OFE depths. The three hills illustrate contrasting mechanisms. Use the complete routed series to assess fit.
