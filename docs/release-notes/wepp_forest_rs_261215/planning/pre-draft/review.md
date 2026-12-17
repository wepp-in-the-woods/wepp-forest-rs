# Review of the 1.0.0 release comparison

**December 17, 2026 UTC · Working evidence for the writer.** Three AI reviewers examined the preparation at `643f617`. The comparison uses 261210 WQbeta6 revision 2 and Rust build 261215 from `122577e`. The [updated figures](evidence.pdf), [results](README.md) and [reproduction instructions](methods.md#follow-up-checks) incorporate their findings. The [earlier draft review](../../publication-review.md) remains separate.

**Decision for drafting.** Keep the gauge totals beside the missed floods. Show the postharvest soil results alongside the harvest. State which settings and dates were used. Include the zero-height input warning in the migration guidance. The checks support those comparisons. They leave several scientific explanations open.

## Who checked what

The reviewers worked separately from the author of the comparison. They had contributed to earlier portions of the historical ledger. The new calculations used original outputs and separate analysis scripts. That gives the figures a second computational check. Independent human review and release approval are still pending.

| Reviewer and scope | Evidence checked | Result and action |
| --- | --- | --- |
| Hydrology, erosion and implementation reviewer, pages 1–4 | Linux program identities, archived inputs and gauges, hourly and daily water reports, 1,102 irrigation histories, 14 outlet histories, nine gauge scores, 17 sediment events, pass headers and five sediment classes. Traced ledger entries 066, 069, 076, 109, 110, 116 and 145 to the relevant source versions. | [Independent calculations](hydro_audit.py) reproduced the results. Corrected the Cedar setting and Grand Lake description. Separated estimated gauge dates, fitting dates and scoring dates. Clarified the two hourly pass layouts. |
| Crop and chemistry reviewer, pages 5–6 | Washington study references, printed layers, crop operations, inventory boundaries, 1,638 field rows, 770 chemistry rows and 363 Wilke dates. | [Independent extraction](crop_audit.py) confirmed the corrected quantities. Removed 40 wheat bushel conversions for pea harvests. Corrected the label on 77 opening inventories. Added the daily nitrate history. |
| Same reviewer, all six figures | Read the figures before the explanatory prose. Checked each revised page again. | Distinguished observations, estimates and simulations. Clarified the soil depths, Pullman treatments, Indian Head year and reporting precision. The revised Wilke plot shows the May maximum and the decline through harvest. |
| Historical implementation reviewer | Revisited the Forest changes and their dependencies for the nine mixed records, then inspected their Rust counterparts at the release cut. | Separated individual operations and identified two input and storage risks. Follow-up tests by the author appear below. |

## Scientific findings that affect the wording

### Water and erosion

- **Snow, tile and irrigation.** The 5.90 mm snowfall stays constant as density changes in Rust. The five-year Hoytville test shows identical hourly beta files across four bed settings. Before the first clear tile difference on day 147, the programs already held 529.11 and 555.20 mm of soil water. The furrow sweep located the trigger on day 169 within each version. These tests do not isolate every cause of the later differences.
- **Basin controls.** Blackwood precipitation was raised by 15% in 587 climate files. All 865 Cedar climate files matched the controls. Cedar's −2 °C setting is the threshold between rain and snow. The largest daily volume differences from changing routers on identical passes occurred during fitting, 15,415.10 m³ at Blackwood on October 25, 1982 and 3,460.12 m³ at Cedar on February 20, 1982. The corresponding maxima across the later scoring dates were 2,756.75 and 1,616.23 m³.
- **Gauges.** With estimated dates included, cumulative volumes in the two comparisons were within 6% of the gauge totals. [Omitting estimates](data/gauge_unflagged.csv) removed 322 of 2,464 Blackwood dates and 145 of 3,194 Cedar dates. The respective beta and Rust biases became −6.90% and −7.23% at Blackwood, −2.93% and −2.92% at Cedar. Both highlighted floods remain in the smaller samples.
- **Soil loss.** The three Grand Lake hillsides varied soil parameters with common weather, management and initial cover. At McMinnville the final section was 43.105 m wide. On day 321 of 2015 the beta reported 3.1 kg/m in the event file and 3.069 kg/m in ELEMENT. Rust gave 0.8473 kg/m. Retain the finer report for this comparison. At Blackwood the measured estimate covers suspended load. The models report total sediment. The paired run also changes channel exchange settings.

### Pass files and the small storm

The Rust 1.0.0 paired HBP 2.1 pass has 24 hourly water volumes, one hourly distribution of total sediment mass and five daily class concentrations. All classes share those hourly fractions. The channel distributes each hour over six ten-minute steps. A matching version number alone cannot establish that a beta file contains these fields. See [migration guidance](migration.md).

The independent decoder recovered 3,352.211792 m³ and 46.415893 m³ in the first two hours of the Grand Lake pass and zero thereafter. Treating mean rates as endpoints loses half a ten-minute step at the first rate and gains half at the last. Multiplying the last minus first hourly volume by 300/3,600 predicts −279.350983 m³ on day one. The reported difference was −279.350586 m³, with −280.040218 m³ for the year. This supports the [later diagnosis](../../../../work-packages/20261216_grand_lake_balance/package.md). The original release retains the error.

The pass supplied 16,324.685988 kg of sediment. Summing 52,560 outlet intervals yielded 334.416, 1,463.383, 2,247.099, 1,109.514 and 1,288.483 kg in class order. Across 1,825 daily class records, the largest imbalance by class and source was 1.59 × 10⁻¹² kg. The separate bed balance closed within 1.96 × 10⁻¹³ kg. The total balances when channel erosion is included. The hillslope supplied 16,324.686 kg and the channel supplied 2.869 kg. Of that total, 6,442.894 kg left the outlet and 9,884.661 kg remained on the bed. Closing this balance does not establish the accuracy of the predicted yield.

### Crop and soil nitrogen

The field reference is the [December 10 report, revision 1.0, pages 18–19](https://wepp.cloud/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf). The comparison executable is revision 2. Preserve that distinction and label field measurements, estimates and regional ranges separately.

At Wilke the sampled depth was 1,219.2 mm. The [daily series](data/wilke_daily.csv) covers all 1,800 mm. Both programs reached about 146 kg N/ha in early May after fertilizer was applied on April 20. The full-depth nitrate difference grew from 0.84 kg N/ha on August 15 at harvest to 12.44 on September 15, 18.68 on November 15 and 19.35 the following April 15. Neither budget showed nitrate leaving the bottom. The beta reported zero burial and no separate surface stock. The two [nitrogen budgets](data/wilke.csv) close within 0.000033 kg N/ha under their respective accounting rules.

The beta places remaining plant nitrogen in the top fresh pool at harvest. Rust assigns roots to soil and shoots to surface residue. That difference merits a controlled test. The budgets alone cannot separate residue placement, mineralization, immobilization and uptake. Pullman also varies fertilizer and crop growth settings within one rotation. At Indian Head the yield difference falls below the beta's print precision. Report both as about 1,900 kg/ha.

## Historical records

The [crosswalk](forest-crosswalk.csv) preserves all 275 [ledger](../ledger.csv) IDs. Nine patches combined changes with different outcomes. The [component table](components.csv) gives each operation a Forest inspection cue, the corresponding Rust location where available, a disposition and its basis. Of 87 operations, 45 were retained, 33 handled differently, seven outside the compared scope and two demonstrated differences on controlled inputs. Eighty-two rows include Rust source locations. These counts describe behavior and cannot be added to the patch count.

| ID | Operations | Finding to carry into the appendix |
| --- | ---: | --- |
| H036 | 6 | Iteration and segment bounds remain. Deposition and maximum crop height require separate descriptions. The [barley trial](data/crop_height.csv) confirms the validation difference. |
| H040 | 16 | Both limit the freezing front. Cell geometry, thermal resistance and checks during thaw differ. Matching bounds give no guarantee of equal heat transfer. |
| H041 | 12 | Both protect several routing and deposition divisions. The handling of small flows, widths and spacing differs. Watershed phosphorus is outside the Rust release. |
| H046 | 4 | Storm duration is bounded in both. Local slope correction, low-volume handling and peak scaling differ. |
| H055 | 5 | The earlier surplus-row handling was superseded. The [soil trials](data/soil.csv) show different input limits. Precision and capacity changes have separate rows. |
| H062 | 7 | Initial groundwater and partial routing intervals agree in intent. A [direct withdrawal test](#hourly-withdrawals) exposes a difference in layer availability checks. |
| H067 | 6 | Return flow and root-zone water calculations retain the relevant operations. Numeric peak output replaces the earlier fixed-width report. |
| H080 | 27 | [Five route combinations](data/calendar.csv) preserve storm dates through leap year. Soil, harvest, chemical and report changes are evaluated individually. |
| N001 | 4 | Both respond below the former minimum bed conductivity. The original 2020 horizon-thickness failure has no recovered test profile. Preserve the historical rating of **possible**. |

### Targeted comparisons on the release binaries

**Maximum crop height.** In the Palouse conventional barley input, changing only field eight on line 24 of `p2.man` from 1 m to zero or −1 m caused the beta to reject the crop before daily output. It returned status zero in each case. Rust finished the zero-height year. Runoff fell from 6.9348062 to 0 mm, including a fall from 6.0023737 to 0 mm on day 349. At −1 m Rust wrote 346 days before stopping on negative cover during day 347. The [migration checklist](migration.md) now calls for a positive maximum height and a complete output calendar.

**Input horizons and seepage.** The V7778 alfalfa test subdivided the final 1,040–1,600 mm horizon without changing its properties. Both programs completed 1,826 days with 4, 22 and 23 horizons. At 24 the beta rejected the input and Rust completed. In a separate four-horizon trial, changing only the restrictive-bed conductivity from 0.000005 through 0.00001 to 0.00002 mm/h gave about 0.0001224, 0.0002448 and 0.0004896 mm of seepage on day one in both programs. The response rules out a floor at the old minimum in these two executables.

**Calendar.** The synthetic Grand Lake run imposed 80 mm storms on January 1, 2003, January 2, February 29 and December 31, 2004, and January 3, 2005. Four combinations of the Forest-compatible producer and router plus the paired Rust run each returned 1,096 days. In every run the five largest daily peaks coincided with the five days of surface input. This checks the transition after a common year and retention of day 366. It cannot establish subdaily timing.

### Hourly withdrawals

In a scratch build of Rust 1.0.0 the [direct soil test](withdrawal_check.py) set the top two layers to 0.1 and 1.0 mm of liquid, with no ice or deeper liquid. A 0.4 mm withdrawal left **−0.1 mm in the first layer and 0.8 mm in the second**. The combined amount was correct while the first layer went negative. A 1.2 mm demand also exceeded the entire 1.1 mm available. See [all five demands](data/withdrawal.csv). The beta source checks donor availability. This exercise directly called only the Rust routine.

The diagnostic then logged negative inputs at the hourly hillside call in `src/continuous/mod.rs`. **None occurred across 168 paired histories covering 438,992 section-days.** Daily CSVs matched the original release byte for byte. This is an isolated risk in the historical routine. There is no evidence from these runs that it explains a field or basin discrepancy. The screen excludes daily and channel paths and later releases.

## Remaining human review

- Have a hydrologist and a crop or erosion specialist review the interpretation, particularly missed floods, the tile comparison and nitrogen after harvest. Ask a maintainer to confirm the historical mappings and the migration checklist using an existing project and its reader.
- Show each page to a first-time reader with the surrounding text hidden. Ask which values were measured, what changed, what remains uncertain and which project setting deserves a check. Record misunderstandings and retest revised figures.
- Review source disclosure, study and observation reuse, accessibility, author credit and links against the [authoring guide](../../../AUTHORING.md). Keep the private Forest revision key and original inputs separate. Reconcile the report register and manifest against the actual draft before owner approval.

This record leaves the prior reports, release binaries and deployment unchanged.
