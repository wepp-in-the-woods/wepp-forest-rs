# Blackwood Creek channel calibration

**Keep the reference channel erodibility K = 10⁻⁶ and critical shear of 19 Pa for comparisons.** The best daily fit to the 1982–85 joint objective used K = 5.512 × 10⁻⁸ and 10 Pa. It greatly reduced excess channel sediment between events. It also left **11 of 17 validation events too low** under both daily and hourly routing. None of the tested changes justifies replacing the project defaults.

## How well did it transfer?

A hit means simulated event mass was within ±50% of observed. All quantities after the training column refer to 1 January 1986 through 29 September 1992. “No surface runoff” counts only the 1,730 days outside observed events with zero modeled hillslope surface runoff. There can still be substantial streamflow from lateral drainage and groundwater. Masses are metric tonnes.

| Routing and channel parameters | Training hits | Later hits | Low / high | No surface runoff | 17 events | All days | All-day bias |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| USGS suspended load | — | — | — | 177 | 6,655 | 7,486 | — |
| Daily reference | 5/19 | 7/17 | 6 / 4 | 1,463 | 2,254 | 9,474 | +26.6% |
| Daily joint fit | 6/19 | 5/17 | 11 / 1 | 138 | 1,502 | 4,411 | −41.1% |
| Daily event-only fit, 10⁻⁷ at 50 Pa | 6/19 | 5/17 | 11 / 1 | 23 | 1,470 | 3,976 | −46.9% |
| Hourly reference | 6/19 | 9/17 | 4 / 4 | 2,331 | 2,472 | 11,349 | +51.6% |
| Hourly with the daily joint fit | 6/19 | 5/17 | 11 / 1 | 185 | 1,513 | 4,289 | −42.7% |
| Hourly with the daily event-only fit | 7/19 | 5/17 | 11 / 1 | 55 | 1,432 | 3,693 | −50.7% |
| Hourly K fitted at 19 Pa, 5.7904 × 10⁻⁸ | 6/19 | 5/17 | 11 / 1 | 135 | 1,490 | 4,109 | −45.1% |

The joint score gives equal weight to typical event error, total export error and export error on the no-surface-runoff days outside events. Lower is better. The daily joint score improved from 1.300 to 0.267 in training and from 1.009 to 0.679 in validation. Most of the validation gain came from correcting export on days without surface runoff. Median absolute log error across events **worsened from 0.681 to 1.254**. Event bias fell from −66.1% to −77.4%. The two largest floods accounted for 79% of observed event sediment. The joint fit produced 522 t against 5,228 t for those two, and 979 t against 1,427 t for the other 15.

[Daily scores](daily_scores.csv) · [Daily events](daily_events.csv) · [Hourly scores](hourly_scores.csv) · [Hourly events](hourly_events.csv)

![The settings that match export on no-runoff days miss most validation events. The two largest floods are underpredicted even at reference erodibility.](calibration.png)

### What the event totals hide

The daily joint fit recovered three overpredicted events starting 21 April 1986, 14 May 1986 and 4 May 1989. It lost five previously good predictions starting 25 April and 8 May 1987, 27 March 1989 and 6 and 22 May 1991. Transferring the daily joint fit to hourly routing also lost two additional hits in January 1986 and April 1992. All three hourly alternatives hit the same five events. The figure compares the daily joint pair in both routing modes.

Four validation events stayed outside the band across all [104 Rust cases](ranges.csv). No single setting attains all the individual maxima.

| Event start | Modeled water as % of gauge¹ | Hillslope supply (t) | Gauge sediment (t) | Simulated sediment as % of gauge |
| --- | ---: | ---: | ---: | ---: |
| 13 Feb 1986 | 35.6% | 342.0 | 2,373.8 | 14.0–20.6% |
| 6 Mar 1986 | 36.3% | 174.2 | 2,853.9 | 6.1–9.0% |
| 6 Mar 1989 | 8.9% | 22.2 | 146.5 | 10.4–27.3% |
| 9 Apr 1989 | 75.0% | 80.7 | 22.8 | 354–684% |

¹ Water ratios use the archived widths. The range table includes both water histories. The first three events warrant a forcing and runoff check. In April 1989, incoming hillslope mass already exceeded observed suspended load more than threefold. The [earlier flood study](../20261214_blackwood_floods/package.md) provides the winter partitioning context. Its hillslope passes predate this study.

![Each line shows the range of simulated sediment across all tested runs for one event, alongside the water volume ratio.](events.png)

## Where can channel calibration help?

The [daily partition](partition.csv) separates dates outside the 17 event windows. Reducing K largely corrected the first row. Most remaining excess occurred on days when the hillslopes supplied sediment.

| Outside events | Days | Gauge (t) | Hillslope input (t) | Reference outlet (t) | Joint fit outlet (t) |
| --- | ---: | ---: | ---: | ---: | ---: |
| No surface runoff | 1,730 | 177 | 0 | 1,463 | 138 |
| Surface runoff without sediment | 275 | 145 | 0 | 640 | 52 |
| Hillslope sediment present | 370 | 509 | 2,541 | 5,118 | 2,719 |
| Total | 2,375 | 831 | 2,541 | 7,221 | 2,909 |

**1 May 1987** illustrates channel detachment. No surface water or sediment came from the hills and there was no local runoff. Lateral drainage contributed 116,531 m³ and groundwater 281 m³. The [network trace](may1.csv) shows 242 reaches detaching at the reference and 265 with the joint fit. Lower shear activated more reaches while reduced K cut gross detachment from 7,647 to 542 kg. Reach 739 led both runs, contributing 589 and 36.8 kg over 1,241 m at a slope of 0.252. The joint fit overshot the correction on this day. Observed suspended load was 1,361 kg. Hourly export changed from 10,124 to 656 kg. The 900 m depth parameter left substantial bed available throughout. These fluxes cannot establish the actual erodible inventory.

**Five bare hillslopes** on the volcanic rock outcrop soil class supplied 1,946 t or 76.6% of the mass entering channels outside validation events, with 5.9% of the surface water. They cover 0.326 km², or 1.22% of the modeled hillslope area calculated from slope files. H334 and H535 alone supplied 972 and 679 t. These are five of the twelve volcanic outcrop hillslopes. The five also supplied 57.9% of the corresponding mass in training. [Source groups](supply.csv) · [Leading hillslopes](hills.csv) · [Largest days outside events](outside.csv)

With K set to zero at 19 Pa, daily routing still delivered 2,541 t outside events against 831 t observed. In a separate [source removal test](removal.csv), we suppressed just the five bare hillslopes’ sediment classes every day starting in 1980, preserving all water. Joint-fit export outside validation events dropped from 2,909 to 963 t. Export in the two floods fell from 522 to 361 t and in the other events from 979 to 276 t. This diagnostic measures source influence. It does not establish that the mapped sites should produce zero sediment.

![Loads from the five bare hillslopes and response to suppressing only their sediment. Event underprediction worsens as excess outside the windows shrinks.](sources.png)

## Width, shear and downstream armoring

We repeated all 31 daily settings with [corrected Bieger widths](../20261214_blackwood_widths/package.md), including the outlet change from 0.5 to 5.4 m, and added 20 high-shear cases. The same joint pair won. Validation remained at 5/17 with −41.1% total bias and 137.3 t on days without surface runoff outside events. Only five of 51 cases reached at least 7/17. The lowest corresponding export on those days was **760 t**, at K = 10⁻⁶ and 30 Pa. Its apparently good +3.6% overall bias combines 5,678 t outside events against 831 t observed with a 68.8% event deficit. The two cases reaching 9/17 had +53.8% and +55.6% overall bias. These are retrospective comparisons. [Corrected scores](widths_scores.csv) · [Events](widths_events.csv) · [Histories](widths_histories.csv)

**Width sensitivity depends on shear.** At the joint fit the [largest daily change](geometry.csv) was 5.04 kg. At the event-only pair, export on [25 October 1991](october.csv) rose from 44.93 to 141.06 t. Gross detachment remained about 99 kg while deposition fell from 96.26 to 0.12 t. [Reach 768](oct25.csv) alone went from 53.37 t deposited to zero as its input width changed from 0.5 to 4.1 m. Its peak went from 0.934 to 0.945 m³/s. The maximum section width in the sediment calculation went from 1.64 to 13.45 ft at 50 Pa. At the joint fit that section reached about 4.2 ft with either geometry. The [section solver](../../../src/channel.rs) can derive width from shear or use the bed width. Flow and upstream load also changed, so this comparison does not isolate a width-only effect within that reach.

On 25 October the five hills supplied 140.51 of 141.08 t. Summing 25–26 October still gives 207.74 t for the daily joint fit against 1.23 t observed. Modeled water was 150,082 m³ against 53,825 m³ gauged. A one-day timing shift cannot reconcile this pulse.

**Downstream armoring** used [corrected upstream area](armoring_coefficients.csv) on all 306 reaches, extending the [K](../20261214_blackwood_erodibility/package.md) and [shear](../20261214_blackwood_shear/package.md) experiments. With x the log of area scaled from 0 at the smallest to 1 at the largest reach, K was constant or proportional to 10⁻ˣ. Critical shear was constant or rose as τ₀(50/τ₀)ˣ from 10, 19 or 30 Pa. Excluding uniform pairs gave nine patterns. Each started at length-weighted mean K = 10⁻⁶. We then multiplied every reach K in each pattern by that pattern’s observed-to-modeled training ratio on the no-surface-runoff days outside events and reran the history.

All nine rescaled patterns matched the training target of 105.95 t within 0.02 t. Every one scored 5/17 in validation, with 126–138 t on the analogous days and only 522–529 t during the two floods. The best training pattern kept 10 Pa and decreased K from 1.673 × 10⁻⁷ to 1.673 × 10⁻⁸. Its validation bias was −40.8%. The two unscaled patterns reaching 7/17 exported 1,108 and 1,154 t on the no-surface-runoff days. The tested gradients do not resolve the tradeoff or establish local bed conditions. [Scores](armoring_scores.csv) · [Events](armoring_events.csv)

## Design and limits

* The [interval study](../20261215_interval_channel/package.md) provides the hourly HBP 2.1 inputs and reference results. All 586 files matched a fresh release build byte for byte. We replayed all 4,749 days from January 1980 through December 1992 for every case. The first two years warmed up the model. The first 19 [observed windows](../20261215_interval_channel/events.csv) in 1982–85 determined the parameter ranking. Validation covers 17 later windows and 2,464 days. The previous studies already examined those years, and the original event threshold uses the whole scored period. Treat these results as retrospective validation.
* We compared total outlet export at element 892 to [USGS 10336660 suspended sediment](../20261214_blackwood_hydrology/observed.csv). The model covers 26.696 km² versus 29.01 km² gauged. We made no bedload or area adjustment. The 36 windows use the 95th percentile of daily observed sediment with one day of padding on either side and overlaps merged. There are no within-day observations here to validate the timing of modeled sediment.
* We fixed the [rock25 hydrology](../20261214_blackwood_hydrology/package.md) at Kcb 0.65, 0.25 times the archived hillslope bedrock conductivity, 0 °C rain–snow threshold and groundwater recession 0.04/day. Hourly PM used 584 V9002 hills with frost off and two developed V7778 hills (233 and 372) with frost on. The source audit corrects the previously reported soil-version split. Channel soil was V7778 with a 900 m depth parameter and 0.0001 m side depth. No ponds. The water solver used MC4 at 600 s. Only channel K and critical shear changed within each geometry, in both `pw0.chn` and `pw0.sol`. Daily and hourly here refer to channel sediment. Hourly uses HBP mass timing on the 600 s grid.
* We used K in the original channel input convention. Trial names give the multiplier on 10⁻⁶ followed by critical shear in Pa. The original [grid](route.py) used multipliers 0.1, 0.25, 0.5, 1 and 2 with 10, 19, 30, 40 and 50 Pa plus a K = 0 control at 19 Pa. The shear endpoints span [previous Tahoe settings](../20261214_blackwood_hydrology/tahoe/README.md). The corrected-width extension combined the five positive multipliers with 70, 100, 130 and 170 Pa. These bracket coarse-bed examples in WEPPpy `32d8efa320e54a017a879e7b6a1c09d670e8b478`, `wepppy/weppcloud/routes/usersum/weppcloud/weppcloud-calibration-guidance.md`. There is no local D50 constraint in this experiment.
* At each original shear we [estimated a multiplier](refine.py) by dividing observed mass by modeled mass at reference K on the 849 training days outside events with no hillslope surface runoff. The target was 105.95 t. Each estimate got a new full-history replay. We compared the same 31 pairs across widths. For hourly we replayed the reference, both daily selections and a separate K estimate at 19 Pa using the hourly training reference. This tests transfer and a single hourly recalibration. The four runs do not search for a global hourly optimum.
* The [joint objective](score.py) is the equally weighted mean of three absolute natural-log errors in simulated-to-observed mass ratios. The terms are median error across event totals, error of the all-day total and error of the aggregate no-surface-runoff total outside events. A zero ratio has infinite error. Ties favor more hits, then proximity to the reference by summed absolute log parameter ratios. The event-only ranking maximizes hits, then minimizes median event error and distance. Seventeen of the original 31 cases tied at 6/19 hits, including K = 0. The event-only ranking even selected zero at corrected widths. It is a diagnostic control.
* [Omitting one training year](stability.csv) at a time from the original positive grid selected 2.5 × 10⁻⁷ at 40 Pa without 1982, 10⁻⁷ at 19 Pa without 1983 or 1984, and 5 × 10⁻⁷ at 50 Pa without 1985. All four improved their held-year joint score, together reaching 6/19 hits versus 5/19. [Reconstructing windows from the training years alone](windows.csv) yielded 16 events and favored 10⁻⁷ at 19 Pa when rescoring the existing positive trials. The precise 10 Pa fit sits on the grid boundary and depends on the training sample and objective.

## Water, sediment and native checks

For every fixed geometry, the two channel water files matched byte for byte and every daily volume and peak agreed across K and shear. The [geometry comparison](geometry.csv) records the largest daily change and both totals over all 13 years. Corrected widths increased total water from 305,619,617.56 to 305,623,517.78 m³. On 14 November 1988 the peak rose from 1.3934 to 2.7621 m³/s. Changing sediment parameters leaves existing [MC4 water residuals](../20261215_interval_channel/package.md) unchanged.

* The hills supplied 15,419.36 t over 13 years. [Daily routing](daily_histories.csv) exported 29,417.77 t at reference K and shear and 16,465.90 t at the joint fit. The largest change occurred on 18 June 1982, from 311,001 to 268,744 kg. A [scratch observer](observe.py) reproduced the production outputs byte for byte. The [joint network budget](network.csv) recorded 1,046.57 t detached and less than 1 g deposited. Hillslope input plus detachment less deposition and export left 24.17 kg over the full history, at most 0.82 kg in one day. Accounting for rounded inter-reach transfers left −0.11 kg cumulative and at most 0.13 kg in one day.
* [Hourly histories](hourly_histories.csv) exported 34,051.76 t at reference parameters, 16,320.34 t with the daily joint fit and 15,865.00 t with K fitted at 19 Pa. All 683,856 outlet discharge means were identical across the four runs. The five sediment classes summed to daily export. The maximum absolute daily network residual was 8.15 × 10⁻¹⁰ kg, and the maximum class discrepancy was 3.96 × 10⁻⁹ kg.
* [Native Forest](parity.csv) used the same 586 Rust passes and the three daily decks on archived widths. All [108 hit classifications](parity_events.csv) agree. The largest daily sediment differences were −2.64 kg at reference settings, +2.05 kg with the joint fit and +69.41 kg with the event-only fit (Rust minus Forest). On 27 October 1981 the latter values were 116,157.35 versus 116,087.94 kg. Full-period joint exports were 16,465,903.49 versus 16,465,860.03 kg. The largest daily differences in water volume and peak were +26.964 m³ and +0.0003307 m³/s on 9 April 1985. Native Forest prints volume and sediment to two decimal places and peak to five. The comparison does not establish native parity for interval sediment or independent hillslope production.
* Rust outlet volume and peak originate as f32, sediment totals as f64. Evidence tables use 12 significant digits and the spatial parameter table uses 16. The [independent check](check.py) groups days by event ID, recomputes scores, checks paired inputs and checks classifications. These checks distinguish numerical closure from agreement with the gauge.

## Reproduction

Rust `40e05881407afc022f2aca1a78ad83be73ce9c7a` includes the interval implementation at `2253390f9bca47c7867ddfce1b04148e03235908`. Release SHA-256 was `87806bf9107455f6725d15027849e5a5f5e57980d9bf245c72582114945a4e2e`. We reused the [previous hourly reference](../20261215_interval_channel/package.md) from the development binary `03427e0dafa0c943e0c83dc0bdb651cb2a81629a51c520d8aefd0e8f0d6734e1`. The daily reference reproduced the previous run. We restarted interrupted jobs from January 1980 and verified the retained partial hourly outputs against the completed histories byte for byte. Forest `a5f02931ca89433b8d3fd4cb1b79784edaabffb1` used its WQ-enabled pair builder, which extracts WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` from the local repository. Rebuilding from a pinned source archive reproduced both native comparison tables exactly.

Run from the Rust checkout with Cargo, the WEPPpy Python environment, the mounted `/wc1/runs/th/throbbing-sylvan` archive, and local Forest and WEPP-WQ repositories containing the revisions above. The [runner](run.sh) builds in scratch for diagnostic substitutions and native Forest. Set `FOREST_ROOT`, `WQ_ROOT`, `PYTHON` or `WORK_ROOT` to override paths. An optional argument gives a completed interval study scratch directory with `bw` and `runs/hourly`. Supplying `FOREST_BIN` skips the native build. The runner preserves full histories in scratch and compares the resulting CSV tables with this package.

```sh
bash docs/work-packages/20261215_blackwood_calibration/run.sh
```

**Next action.** Use corrected Bieger widths and retain the original channel settings as controls. Audit H334 and H535 first, including their bare cover, erodible soil supply and the forcing on 25–26 October 1991. Trace the February and March 1986 water deficits separately. A local bed-material constraint or independent source data would help distinguish channel settings that look similar at the gauge.
