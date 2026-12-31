# R5 · Which parts of the Cedar rock experiment should advance?

29 December 2026 · [Interactive decision report](decision.html) · [Campaign](../package.md) · [R4 outlet experiment](../r4/README.md) · [R4d performance](../r4d/README.md)

**Recommend the D0 design for implementation review, with a separate decision on the soil-bearing remainder.** Stop inventing soil properties for bedrock. Preserve the existing canopy, estimate rock area within each overland flow element (OFE), and let incoming subsurface water enter the remaining soil. Limit mandatory resurfacing to receivers with no mineral soil. Carry the compact reader into R8. This is a recommendation for R6–R10. No production behavior changed.

## Decisions for the operator

| Choice | Recommendation | Evidence and limit |
| --- | --- | --- |
| Geological classification | Correct before texture defaults, depth extension or Rosetta. Stop the mineral profile at confirmed consolidated rock. Keep hydraulic restriction detection for soil. | All five [outcrop components](results/survey.csv) have a surface lithic contact, an R horizon and missing conductivity. The [historical 61829 profile](../r0/README.md#survey-audit) acquired 1,520 mm of permeable material and about 632 mm of pore space. A contact depth alone cannot establish fracture conductivity. |
| OFE assignment | Carry the local representative soil and the component-weighted exposure separately. Preserve the existing geometry, management and provenance. | The [R1 cohort](../r1/README.md) gained delivery on 25 hills and lost it on 34. Spatial assignment alone reduced autumn gauge volume by 11.94 mm. It improves spatial fidelity without demonstrating better outlet volume. Keep ties and missing components explicit. |
| Mineral remainder | Prefer a documented, valid soil-bearing component of the mapped mixture. Flag unresolved material and require an explicit, traceable source before generating a substitute profile. | Aschoff accounts for 4% of 61829, rubble 30% and rock 55%. The neighboring 61825 Aschoff profile was a sensitivity. Do not make it a general fallback or call rubble exposed rock. |
| Fractional hydraulics | Advance D0 under fixed vegetation. Apply soil storage, intake, roots, drainage and erodible area once to the soil share. Local post-interception liquid on intact rock joins the existing return at hour close. | The [68 hills](results/contacts.csv) and [routed basin](results/windows.csv) respond in the same direction. Transfer to the OFE toe assumes no fracture leakage or unresolved detention. Cedar tests up to 55% exposure. |
| Lateral flow | Preserve depth-aware receipt on the mineral share. When mineral area is zero, bypass the depth lookup and credit the rejected volume once to surface return. Preserve subsequent infiltration and terminal delivery. | D1 forced all lateral arrivals to resurface at 71 selected contacts. Autumn volume fell relative to D0. Survey fractions cannot identify connected flowpaths. Keep D1 as a diagnostic. |
| Armor and land use | Suppress fresh mineral detachment on intact rock. Permit transport and deposition of incoming sediment. Preserve canopy, manual assignments and existing Armored Bare selections. | [R3](../r3/README.md) found zero automatic selections among 1,904 OFEs and no active interrill delivery under the tested roughness. Leave natural Bare expansion, fines supply, fire effects and runon partition deferred. |
| Pass storage | Carry the [R4d reader](../r4d/candidate.patch) into R8 with its legacy admission checks. Preserve annual reads, compression, HBP 3.0 and every routed water pulse. | Peak process memory fell 51.5% on identical D0 inputs. Zero exported hill sediment can coincide with detachment, deposition and channel export. Reserve [wire changes](../../../requirements/hbp-recharge.md#next-hbp-revision--zero-sediment-export) for the next independently required revision. |

For R6, the main unresolved decision is how to represent **the non-outcrop share when the survey gives no defensible mineral analogue**. An unresolved mixture should identify the map unit, affected area and missing evidence. Retain individual component percentages even when the archived cache is incomplete. Explicitly distinguish a zero measurement, missing data, a weathered contact and exposed rock. Preserve existing projects and keep the experimental alternatives out of user calibration controls.

## What the gauge can distinguish

We reconstructed all 100 observation-centered seven-day windows and checked all six histories against the archived [R4 event table](../r4/results/floods.csv). The 23 autumn windows cover 161 distinct days. Basin depths below sum **only** those weeks. C is excluded because it was tested on hills only. Historical wepp_260430 differs in inputs and physics and supplies context.

| Change | Gauge volume change, mm | Hill sediment change, t/year | Interpretation |
| --- | ---: | ---: | --- |
| A → B | −11.94 | +1.69 | Replace historical hill assignments with OFE assignments where available. |
| B → M | −11.37 | −11.90 | Change the mineral profile on 22 OFEs. |
| M → D0 | +232.23 | −4.09 | Apply the estimated intact fraction under existing vegetation. |
| D0 → D1 | −39.38 | +2.99 | Divert all lateral arrivals at selected contacts. |

The sequence holds other inputs fixed at each step. It cannot separate all interactions. In particular, the exposure response is conditional on M. D0 minus A combines three changes.

### More volume, little additional recession

The gauge recorded 4,218.35 mm across the autumn weeks. A delivered 2,336.75 mm and D0 delivered 2,545.66 mm. Of the 208.91 mm gain, 130.14 mm arrived before the observed peak, 70.86 on the peak day and 7.91 after it. Volume improved on 22 weeks and daily absolute error improved on 17. Shape improved on five. The number of peaks aligned to the day fell from 11 to nine. D0 still misses October 1994 and November 1999. Its peak-day bias is −55.6% and recession bias is −51.6%.

The direction persists in both parts of the record. D0 reduces autumn volume bias from −49.6% to −43.8% in 1982–1994 and from −40.0% to −35.7% in the later observation period. Removing the entire week centered on 28 November 1995 removes the seven estimated autumn observations. Recovery then rises to 11.37%. [Omitting each represented peak year](results/omit_year.csv) in turn gives 10.72–11.43% recovery. D0 exceeds M and D1 stays below D0 in every subset. These are sensitivity checks on a fixed sample, without independent validation or a probability model for survey or gauge errors.

### Where the apparent agreement comes from

| Matched days | Observed mm | A minus observed mm | D0 minus observed mm | D0 minus A mm |
| --- | ---: | ---: | ---: | ---: |
| 700 days in the 100 windows | 18,951.53 | −3,665.53 | −3,198.74 | +466.78 |
| 7,242 other days | 45,350.61 | +4,979.55 | +5,009.10 | +29.55 |
| All 7,942 days | 64,302.14 | +1,314.02 | +1,810.36 | +496.33 |

The windows account for **94.0% of the net D0 increase**. Both cases underestimate flood delivery and overestimate discharge on the remaining days. The latter include unselected storms and portions of longer events. They cannot be interpreted as pure baseflow. Full-record bias grows from +2.04% to +2.82% even as daily NSE and KGE improve. [Removing individual estimated days](results/budget.csv) gives the same opposing signs. A good total can obscure both errors.

Across 22 complete simulated years, D0 sends 122.12 mm/year more surface runoff, 67.20 less lateral flow and 30.44 less bottom recharge than A. Outlet delivery increases by 24.48 mm/year while ET falls by 24.67. September storage decreases by 39.53 mm. Lower stock in a smaller reservoir cannot establish plant stress. Summer bias remains +30.5% and the matched low week averages 0.440 m³/s against 0.238 observed. Basin mean SWE stays close to 90.36 mm. [Local differences](../r4/README.md#experimental-design) in growth and winter timing remain possible under fixed management and forcing. These results leave the summer storage and multi-basin questions open.

### Why connectivity and armor need separate decisions

The survey locates map units, not outcrops within each unit. Applying the survey mixture gives about 154 ha of outcrop on 641 hills. [Matched cover evidence](../cover.md) shows substantial overstory even on rock-dominated forest hills. Replacing forest with Armored Bare would change interception and vegetation along with surface properties.

In [R2](../r2/README.md), C assigned no mineral storage to all 14 OFEs led by 61829 in the transition cohort. That is useful for testing a missing receiver. It overstates the exposed share if applied to every such OFE. At the opposite extreme, keeping invented mineral properties hides the restriction. D0 accommodates a mixture without extra routing domains.

D1 diverted 56.97 mm over the autumn weeks and its profiles gained 38.92 mm more water than D0 during those weeks. Their preceding histories already differed. On [hill 149](results/paths.csv), 100% of November 1999 diversion reached the toe by day seven. On hill 793 only 25.1% did, with 333.83 m³ taken up downslope. Neither diverted volume nor the fraction reaching the toe establishes incremental gauge discharge.

The proxy covers 1.19% of basin area. On the [24-year hill ledger](results/sediment_by_hill.csv) hills 143 and 790 together account for 63.1% of the net B-to-M supply decline. The 22-year mean comparison separately shows D0 delivering 4.09 t/year less hill sediment than M but 0.53 t/year more at the gauge. Channel detachment and bed storage change with the hydraulics. The channel share of outlet mass rises from 43.3% in A to 53.5% in D0 over the full history.

Across 68 transition hills, [annual sediment supply](results/armor.csv) under D0 ranged from 12.15 t on intact rock through 12.61 t with protected fines to 16.67 t with loose fines. Only intact rock was routed in D0. Cedar has no matched sediment observations for this comparison. A decline from 57 to 47 simulated outlet episodes above the historical threshold cannot qualify the sediment model.

## Handoff and limits

- [R4d](../r4d/README.md) measured +13.62% hill time in one pair and +4.51% median routing time over five pairs against frozen A. The hill result exceeds the proposed 5% screen and has no repeatability estimate. The operator closed performance work for this campaign. No new runs, timing or profiles were performed.
- [R4 checks](../r4/README.md#conservation-and-interfaces) cover stocks, area transfers, five-class sediment accounting, generation receipts and management regrouping on a fixed mesh. Across five cases the largest basin residual was 0.0932 m³ and the largest network sediment residual was below 2.70 × 10⁻⁹ kg. [Residuals by case](results/audit.csv) retain the archived precision.
- The R4 sidecars specify fractional area for flux replay. The mineral-area snapshots alone cannot restore the physical footprint. R6 must specify area basis, identity and zero-soil behavior before implementation. Require a restart test with the correct inputs and rejection of mismatched identities. A separate supported-control restart check passed in R4d.
- Keep Blackwood protection, independent basin verification and climate comparisons in their planned later stages. No Cedar result establishes portability. Stop for operator review before R6.

## Reproduction

From the repository root, use the [project Python environment](../../../python.md). The [reduction](synthesize.py) verifies the eight previous stage manifests and the R0–R4 nested result manifests. It then checks the survey, reconstructs the observation masks, reruns the archived scoring functions on daily flows and verifies the new reductions. The [generator](report.py) embeds every CSV, the shared theme and the controls. No raw decks or network requests are needed.

```sh
K=docs/work-packages/20261229_rock_outcrop
F=$K/r5
PY=$PWD/.venv/bin/python
T=$(mktemp -d)
(cd "$K" && sha256sum --quiet --check r5/results/inputs.sha256)
(cd "$F" && sha256sum --quiet --check evidence.sha256)
"$PY" -B "$F/synthesize.py" "$T"
diff -qr "$T" "$F/results"
"$PY" -B "$F/report.py" "$T" "$T/decision.html"
cmp "$T/decision.html" "$F/decision.html"
```

The [browser check](browser.py) takes a Chromium executable, standalone file and optional local Pages URL. It checks all groups and cases, keyboard and pointer selection, flagged days, responsive layout, links and all 14 CSV exports.

### Data definitions

- Cedar Map uses gridMET ×1.00, distributed D6, eight soil intervals per hour, hourly Harder–Pomeroy with zero offset and single-layer pack, frost, albedo 0.50, Kcb 0.80 and unchanged groundwater and channel settings. [R4](../r4/README.md#experimental-design) documents the exact run design. The experimental hill base was babcf255, the router was GW8 831319f3 and R4d used e6593dd4 with the compact-reader patch. The study date is 29 December 2026.
- [Hydrographs](results/hydrographs.csv) contain daily means in m³/s. The [USGS 14139700 comparison](../r4/README.md#observations-and-comparisons) spans 1 January 1982 through 29 September 2003. There are 304 flagged estimates. The inherited pool names denote the first 50 and second 50 windows, with no new fitting. [Event volumes](results/events.csv) use m³. [Grouped results](results/windows.csv) convert to mm using 19,258,143.32 m². Recovery is 100 × (D0 − A) / (observed − A) from signed summed volumes. Omit all weeks centered in one year together without reselecting events.
- [Cases](results/cases.csv) average 1982–2003 annual stocks and fluxes in mm and sediment in tonnes. Episode counts and durations use uninterrupted days above 1.8304 t/day, A’s post-initialization 99th percentile. Source shares use 1980–2003, including initialization. [Hill changes](results/sediment_by_hill.csv) are in kg over those same 24 years. [Contacts](results/contacts.csv) cover only the 68 transition hills. The [cost table](results/costs.csv) gives measured seconds, peak MiB and paired ratios. The [input manifest](results/inputs.sha256) pins every contributing table and stage manifest.
