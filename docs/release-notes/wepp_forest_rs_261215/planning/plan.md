# What changed when WEPP-Forest moved to Rust?

**Editorial plan for the 1.0.0 retrospective** · Forest 261210 WQbeta6 revision 2 → Rust 1.0.0, build 261215

## Open with water a reader can count

*Proposed opening.* WEPP-Forest still follows water from a hillside to a stream. We rebuilt the model in Rust so that people can inspect how those calculations work. We compared the two programs on the same hillsides, checked where water and soil went, and compared simulated streamflow with gauges. One small snowfall shows why we did all three.

![In three runs of the same 5.90 mm snowfall, Forest stored 2.95, 5.90 and 11.80 mm. Rust stored 5.90 mm each time.](snow.png)

**A denser snowpack should be shallower, with the same water inside.** On the first day of a simulated winter at McCall, Idaho, 5.90 mm fell on bare ground. All three runs stayed below freezing. WQbeta6 used the same fresh depth for light and dense snow. The Rust calculation adjusts depth to density. Melting the new snow would give back the same 5.90 mm in all three Rust runs. See entry **066**.

**What this establishes.** This is a controlled comparison of the two named programs. The test isolates storage on the first day. Getting that right gives us a reason to trust this calculation. How much water eventually reaches a stream is a different question.

**The editorial choice.** Put this figure above the fold. Follow it with a flood the model underestimates. Readers should see both results before they encounter a performance score, test count or release timeline.

## Give skimmers three reading paths

**Two minutes.** Use the snow figure, one paired gauge figure and a short box headed “What should I recheck?” on the opening spread. Include a visible link to the current release. Identify this report as a retrospective of the designated 1.0.0 build.

**Ten minutes.** Follow a storm from canopy to outlet. At each stop give the reader one old behavior, one new behavior, an example in everyday units and a decision it could change. Keep each page intelligible on its own. Aim for 16–20 illustrated pages before the appendices.

**A closer look.** Use stable entry numbers to reach the full Forest ledger, a separate Rust change register and the evidence tables. Put methods, equations and numerical details here. Each entry needs enough context for a reader who cannot access the former source.

### How to explain the development method

*Proposed text.* We started with the established Forest calculations and drew on the openWEPP project for parts that were already available in Rust. We rebuilt the model in stages, starting with a single storm, then running through seasons and connecting hillsides to streams. Each hillside keeps track of such things as water in the soil, snow on the ground and what is left after harvest. Tomorrow starts with what is there tonight.

When two runs disagreed, we went back to the first day they differed. We checked whether the programs started with the same amount of water and received the same weather. Then we tried the disputed calculation by itself. Sometimes the new program needed fixing. Sometimes the old rule failed a simple physical check. We saved examples to catch the problem if it returned.

![The method starts with the same bare ground and storm, changes only fresh snow density and checks the stored water.](method.png)

**Visual treatment.** Show this as four frames of one hillside. Label them “Start from the same ground”, “Run the same weather”, “Find the first difference” and “Check where the water went”. Use the snow example throughout. Leave implementation details for the technical appendix.

## What the old and new binaries actually did

A small release-to-release study now anchors the plan. The original Linux hillslope programs ran five original controls and three controlled snow variants from the start. These eight histories cover **19,720 matched hillslope days** on single-element slopes. The repeats of McCall test one mechanism. They are not independent sites.

![The two irrigation calendars agree on seven of eight application dates. One application moves from day 170 to day 169.](irrigation.png)

**Nearly the same amount, a different day.** In the one-year furrow test the programs applied 329.51 and 329.75 mm. The beta applied 41.00 mm on day 170. Rust applied 40.16 mm on day 169. Show what a grower would check before reusing an irrigation schedule. Neither date is a field observation.

| Original control | WQbeta6 | Rust 1.0.0 |
| --- | ---: | ---: |
| Delicate Game, 3 years of surface runoff | 0 mm | 0 mm |
| Hoytville, 5 years of tile drainage in daily mode | 396.10 mm | 393.94 mm |
| Same inputs in hourly mode, tile drainage | 2.53 mm | 257.19 mm |
| Same hourly run, surface runoff | 413.79 mm | 464.60 mm |

**Investigate before explaining the gap.** The hourly drainage difference deserves an early warning. Trace restrictive-layer settings, soil water, pipe supply and reporting, then isolate them in matched tests. Neither program is a gauge. The legacy daily tile column is rounded to 0.01 mm. Even half that increment on all 1,826 days cannot account for this gap.

Keep the original McCall input separate. Its snow file specifies 32 °C and densities of 6,243 and 15,610 kg/m³. The beta already stores 87.05 mm on day one against 5.90 mm in Rust. Show this as an input-sensitivity warning. The opening experiment instead fixes the threshold at 0 °C and settling density at 250 kg/m³.

## How closely did the model follow the gauges?

![Daily mean flow at Blackwood and Cedar. The model underestimates both selected floods and places the Blackwood maximum a day early.](floods.png)

**The model followed the rise, but missed much of the flood.** At Blackwood, the largest daily mean in this window was 20.7 m³/s on February 18. Rust reached 10.0 m³/s the day before. At Cedar both maxima fell on November 25, at 42.8 and 28.1 m³/s. These are daily averages. An instantaneous flood crest can be much higher.

| Later dates with gauge estimates | Days | Total water bias | Daily KGE | Daily NSE |
| --- | ---: | ---: | ---: | ---: |
| Blackwood Creek, USGS 10336660 | 2,464 | −5.73% | 0.700 | 0.511 |
| Cedar Creek, USGS 14139700 | 3,194 | −2.40% | 0.809 | 0.623 |

**Show the whole season beside each flood in the finished report.** The volume differences look small over several years. The daily plots reveal errors that matter to people planning for high water. Define Kling–Gupta efficiency (KGE) and Nash–Sutcliffe efficiency (NSE) in the methods note. Both reach 1 for a perfect match.

These later replays used the exact 1.0.0 Linux build and previously calibrated inputs. Simulations began in 1980. Blackwood used 1982–85 for fitting and January 1986 through September 29, 1992 for scoring. Cedar used 1982–94 and January 1995 through September 29, 2003. These periods had been examined previously. Excluding estimated gauge days gives KGE of 0.692 and 0.804, respectively.

Show the settings beside the figures. Blackwood includes 15% extra precipitation, revised channel widths and fitted sediment exchange. Cedar includes reduced bedrock conductivity, frost and the Forest source layout. Readers should never infer that these were default settings or blind forecasts.

## Can a sediment budget balance and still miss a flood?

![Blackwood Creek. The model exported 450 metric tons in the two largest event windows against 5,228 estimated at the gauge, and overpredicted export outside events.](sediment.png)

**Where the sediment went matters as much as the total.** At Blackwood the model exported 4,599 metric tons over the later scoring dates. The gauge estimate was 7,486. Five of 17 event totals were within 50% of the estimates. The two largest events carried most of the observed load. The model put much more of its load outside the events. Bars are rounded independently.

The gauge estimates suspended load. The model also includes coarse material. Show the difference in the legend and caption. This is a diagnostic comparison of timing and magnitude. Cedar has no sediment observations in this study.

### Pair this with a controlled budget

At Grand Lake the 1.0.0 example received 16,324.69 kg from the hillslopes and detached 2.87 kg of fresh channel material. About 6,442.89 kg left the outlet. Deposition minus material picked back up left about 9,884.66 kg on the bed. Draw the stored material once, with a small loop for the 18.39 kg lifted again. The reported sediment budget balanced.

**Keep the water warning alongside the figure.** The same example had a channel water residual of −279.35 m³ on day one and −280.04 m³ for the year. Later tests traced an error to how the program counted water entering each time interval. The 1.0.0 build retains that error. Agreement across computers reproduced it too.

## Storyboard for the eleven required sections

Use the established report headings in order. Put the reader question and the main visual directly under each heading. Give technical readers a route to the details without slowing the main story.

| Section and reader question | Anchor figure and evidence |
| --- | --- |
| **1 · Release in brief** — Why look again? | **Same snow, same water.** Use the controlled McCall figure on page one. Name both builds and the physical expectation. |
| **2 · Scope and change coverage** — What did I already have? | **Two tracks through time.** Mark the Forest import, WQbeta6 revision 2, Rust 1.0.0 and subsequent fixes. Show the overlap of the two development efforts. Mark beta features already present and separate historical repair counts from verified differences. |
| **3 · Scientific and numerical context** — How was the model rebuilt? | **One storm in four frames.** Show initial water, weather, individual transfers and what remains. Include a second morning to illustrate memory. Add a small comparison of 5.90 mm falling as shallow dense snow or deep light snow. |
| **4 · Detailed change account** — What can change my results? | **A cutaway from field to stream.** Number the stops and give each a worked example on the following spreads. Show a clock at the field edge and deposits on the bed. See the process list on the next page. |
| **5 · Evaluation methods** — What was tested? | **A map of comparisons.** Show which evidence comes from two programs, a physical balance, a gauge or repeated computers. Beside it, show 1,674 archived controls splitting into 1,669 original pairs, three water-only substitutions and two rejected inputs in the historical baseline. |
| **6 · Results and practical interpretation** — Where does it work? | **Seasons, floods and sediment.** Use the two gauge panels, monthly curves and Blackwood event bars. Include the paired irrigation calendar and flagged hourly drainage difference. Put mismatches on the same page as successes. |

## Storyboard for decisions and reproducibility

| Section and reader question | Anchor figure and evidence |
| --- | --- |
| **7 · Compatibility and operational guidance** — Can I reuse a project? | **Before and after run diagram.** A legacy run file becomes two named types of TOML control. Show a hill sending a new pass to the watershed, then text or Parquet reports. Point out settings that need human review. |
| **8 · Limitations and decisions** — What should I recheck? | **Two clocks at midnight.** Use the actual 1.0.0 winter timing trace and the intended 22:00–01:00 storm. Mark where the timing moved. Pair with cautions for tile drainage, channel balance, flood loads and unsupported uses. |
| **9 · Symbols, units and interfaces** — Am I comparing like with like? | **One millimeter over one hectare.** Draw the equivalent 10 m³ beside a field and show how the same volume can have two different peak rates. Separate depth, flow, mass per width and total mass. Label as an illustration. |
| **10 · Traceability and reproduction** — Can I check a result? | **Three machines, two examples.** Use a compact agreement grid, both role names, 1,095 and 365 days, with the shared Grand Lake residual visible. Provide an open example, exact inputs, expected values and checksums. |
| **11 · Document provenance** — Which evidence belongs to which version? | **A dated evidence strip.** Separate the published beta report, build 261215, later replays of that binary and later software corrections. Identify the review status and who checked each claim. |

**Appendices need visuals too.** Start the ledger with the historical count graphic and a key to the entries. Start the Rust change register with a matrix of process, default, option and support. Start the validation tables with a calendar of fit and scoring periods. Start the reproduction appendix with an input-to-output diagram.

Use short conclusion titles, direct labels, visible units and distinguishable line styles. Identify field data, simulations, experimental variants and illustrations in each caption. Use alternative text and check every page at reading size and in grayscale.

## The change account readers need

**Winter and infiltration.** Contrast the depth of snow with the water stored inside it. Then show how frozen soil accepts water, what is held back and what melts. Use 066 and the separate double-release example in 143. Explain that 143’s before and after values are for a later Forest parent and correction. The original beta entered that day with different snow storage.

**Soil water, drains and irrigation.** Draw the pipe, the boundary below it and which soil layers can contribute. Use 069, 116 and 118 as diagnostic leads. Separate event volume, peak, drainage and application date. The two named builds differ in several places, so a single patch cannot explain an entire run without an isolation test.

**Crops, ground cover, fire and roads.** Follow a harvest through the next planting. Account for what is removed, what falls to the ground, roots and water held by cover. Show a matched management calendar and a storm crossing several slope sections. Test roads, disturbed soil and burned Topanga separately before generalizing.

**Erosion and streams.** Contrast a daily total with the largest hourly mean. Follow water, return flow and five sediment sizes between slope sections and into a channel. Show where a deposit can move again. Mark when the calculation uses an assumed distribution within the hour. Include channel losses, network connections and what happens on a dry day.

**Optional water quality.** Show a crop budget with fertilizer, uptake, harvest, remaining soil nitrogen and losses. Include phosphorus and pesticide initialization. Use 109’s controlled 4.00 versus 7.014 kg/ha inventory as a historical example. Repeat it on both named builds before calling it a direct result. Separate stock, linear and experimental coupled choices. WQbeta6 already supported named chemistry files and nutrient uptake corrections 003, 004, 006 and 007.

**Interfaces and scope.** Document named run controls, pass compatibility, report formats and platforms. Distinguish calculations, changed defaults, rounding, optional studies, corrected reports and unavailable capabilities. A pond repair in the Forest history supplies no evidence of executable pond routing in Rust 1.0.0.

## Which validation belongs in the report?

Each comparison answers a different question. Keep the following evidence labels in the figure captions. The study index has 101 work packages at the 1.0.0 cut, six replay guides and six later records. These overlap and include planning, unsuccessful trials and superseded work.

| Evidence | What to show and what it supports |
| --- | --- |
| **Direct comparison** | The new pilot pairs original beta and Rust executables. It shows what users would see in these inputs. Use controlled variants for causal claims. Retain runoff, dates and full-period differences in the supplements. |
| **Development history** | At one point 1,672 paired histories covered 12,576,520 slope-section days. Three chemistry histories needed water-only substitutions. Two malformed inputs were rejected. In a later winter audit across 1,647 hourly cases, the largest single-section daily water discrepancy fell from 21.63 to 0.00155 mm. These are overlapping snapshots. |
| **Processes and networks** | Earlier checks covered 25 farm rotations with 83 harvest operations, 22 chemistry histories with 100,414 paired records, and 11 routing networks with 57,711 outlet days. Show unresolved nitrogen differences at Pullman. Four networks required input adjustments. Shared water inputs test the routers alone. |
| **On the 1.0.0 build** | Each of three operating systems passed 456 Rust tests. Three external checks were skipped. Linux passed 13 additional tool tests. A zero-runoff hill and an active channel matched on all compared fields. Include the portability problems found before qualification and the unresolved water residual. |
| **Other Forest comparisons** | The release check used Forest 48e50aa5 for the two tile tests and furrow test. Its hourly drainage was 295.73 mm, far from the beta’s printed 2.53 mm. Preserve that third result in the methods appendix. An earlier eight-history study compared against 260430. |
| **Later work using 1.0.0** | Use the two gauge series, winter timing and five-history comparison covering 25,567 slope-section days. Distinguish a rebuild from an archived executable. Verify any injected pass or changed inputs in captions. |

Show the Topanga burn and residue trials, road and contour checks, drainage and irrigation studies, network scale and output readback in a searchable evidence appendix. Include the failed sediment calibration and the decision to keep even residue release experimental. Avoid a single “percent validated” score.

## How the full ledger fits the story

**Read the comparison left to right.** The appendix follows every commit reachable from the default Forest branch from its May 2020 root through December 16, 2026. It includes merged branches and the initial Lake Tahoe tree. It excludes unrelated branch tips and external projects’ internal histories. Each unit is one patch, even if a patch fixes several failures or several patches address one failure.

![Of 234 Forest patches containing a repair, 98 are in beta ancestry and 136 came later. The chart also locates the original ledger window.](history.png)

**Which ones were new to a beta user?** Ancestry can only narrow the question. The earlier 91 repair patches and entries 001–007 are in the beta history. Some were superseded. The existing December list contributes another 135 repair patches after the beta. Entry 145 came after the Rust 1.0.0 build. Entries 114 and 115 refine precision. Keep the open breakpoint timestamp problem outside the patch count.

Each ledger entry records what could go wrong, what changed and the strength of the evidence. Preserve the original ratings only where assigned. Use a separate mapping to the Rust release with one of five outcomes for every item.

- **Already present** in the beta and still present in 1.0.0.
- **Changed and verified** in the two named builds.
- **Different treatment** in Rust, with a physical check and rationale.
- **Outside the supported path** or fixed only after the Rust release.
- **Unverified** pending a matched comparison or more evidence.

The full history is a reference for readers. The main text should concentrate on what changed their results. Keep the private provenance key with the maintainers. The reader should never need to open the closed repository to understand an example.

## What remains before drafting and approval

**1 · Finish the release comparison.** Rebuild the existing six-row change register around WQbeta6 revision 2 and 1.0.0. The current draft covers a four-commit preparation range and selected inherited features. There are 479 Rust commits through the selected source, including earlier work. Group by behavior, track dependencies, numerical and input changes, and retain a reason for each exclusion. Link every Forest entry to a Rust disposition. The history inventory starts this work. A Forest patch alone cannot establish what Rust shipped.

**2 · Extend matched testing.** Prioritize the large hourly tile difference, the first day irrigation schedules diverge and the snow case with normal densities. Add winter, crop, road, fire, multiple slope sections, sediment and chemistry controls. For water quality, start with the published Washington examples, Indian Head and the pesticide inventory. Compare crop removal and soil left behind. Keep the beta’s field results labeled as beta results until rerun.

**3 · Test the full connection.** Regenerate each build’s own passes from day one. Separately feed identical compatible passes through both routers. Include Blackwood, Cedar and a smaller active network. Record incompatible files, stop dates and different output definitions instead of silently changing the sample. Show what migration requires for each supported project type.

**4 · Give readers a migration checklist.** Preserve the originals. Convert positional run controls to TOML v1. Verify paths, soil version, hourly mode, snow settings and schedules. Regenerate passes. Rust 1.0.0 used daily 2.0 or paired hourly 2.1 passes. Check the reader, run command, report definitions, peak convention, final stores and balances. Flag ponds, watershed chemistry, unsupported irrigation modes and downstream integration. Reserve event carryover, 2.2 passes and the Cedar 298 repair for later versions.

**5 · Review independently.** Have a hydrologist, an erosion or chemistry reviewer and an implementation reviewer check the figures and numerical claims against the inputs. Ask a newcomer to explain each figure with the body hidden. Preserve the published beta report and the existing Rust proof. Return a new review draft for disclosure and owner approval. This plan authorizes no publication.

### Evidence trail

[1.0.0 source](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936) · [Native build](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49728527931) · [Later basin replays](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/5312a05e0fe0899e489864553c5b6067f28e27cc/docs/work-packages/20261216_blackwood_cedar_110) · [Earlier Forest report](https://wepp.cloud/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf)
