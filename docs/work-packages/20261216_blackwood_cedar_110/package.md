# Blackwood and Cedar after midnight rollover

**16 December 2026 · Complete for the two archived calibrations.** The two releases delivered nearly identical total water volumes. They delivered that water on different dates. Cedar gained daily flow skill with the same settings. Blackwood lost skill during winter floods. The clearest opportunity is Blackwood’s rain–snow partition. Cedar has a smaller, more consistent opportunity in bedrock conductivity.

These are exploratory basin fits. Keep the existing project settings until snow, storm timing and low flows can be checked against independent observations. The [1.1.1 repair](cedar-298.md) completes the previously blocked crop coefficient trial. Keep the sediment comparison open. This analysis changes no model defaults, live decks or approved release records.

## How close are the releases?

Daily Kling–Gupta efficiency (KGE) and Nash–Sutcliffe efficiency (NSE) both have a perfect score of 1. The tables use daily mean discharge against the gauge. Positive bias means too much water. Each trial below ranked first by **training KGE** in its basin. The later dates have been studied before and informed which sensitivities to try.

| Basin and settings | Training KGE | Later KGE | Later NSE | Later volume bias |
| --- | ---: | ---: | ---: | ---: |
| Blackwood 1.0.0 | 0.605 | 0.700 | 0.511 | −5.73% |
| Blackwood 1.1.0 | 0.522 | 0.612 | 0.320 | −6.02% |
| Blackwood 1.1.0 at −1.5 °C and +20% precipitation | 0.679 | 0.846 | 0.690 | +0.94% |
| Cedar 1.0.0 | 0.688 | 0.809 | 0.623 | −2.40% |
| Cedar 1.1.0 | 0.699 | 0.828 | 0.686 | −2.20% |
| Cedar 1.1.0 at 0.0625 times original bedrock conductivity | 0.739 | 0.845 | 0.692 | −2.83% |

![Monthly flow and individual floods at both gauges. The Blackwood trial moves water from early summer into winter. The Cedar trial still misses much of the November 1999 flood.](flows.png)

Across the [complete histories](differences.csv), including warm-up and dates after scoring, Blackwood water fell from 372.375 to 371.926 million m³ (−0.121%) and sediment from 13,964 to 13,680 metric tons (−2.04%). Cedar water fell from 1,252.971 to 1,251.813 million m³ (−0.092%) and sediment from 2,332 to 2,313 t (−0.81%). Summing absolute daily changes before dividing by 1.0.0 volume gives 18.65% at Blackwood and 11.18% at Cedar. Opposite daily changes cancel in the totals.

The largest daily flow changes were 9.99 to 0.78 m³/s at Blackwood on 17 February 1986 and 3.58 to 20.86 m³/s at Cedar on 19 February 1981, during warm-up. Routing the original 1.0.0 passes through 1.1.0 gave later KGE of 0.702 at Blackwood and 0.822 at Cedar. The Blackwood loss appeared when the hillslope passes were regenerated. That comparison includes both the hillslope calculations and the change in pass timing resolution.

## Blackwood needs a better winter partition

During [14–20 February 1986](windows.csv), 1.0.0 added 502 mm to hillslope snow water and supplied 147 mm of liquid input. Version 1.1.0 added 621 mm to snow and supplied 35 mm of liquid. Surface runoff fell from 57 to 4 mm. Area-weighted precipitation reaching the hillslopes in this window differed by only 7 mm. Over all later dates both received 8,739 mm. The revised timing retains more winter water for melt. During the rainless first ten days of July 1984, liquid input rose from 72.5 to 144.7 mm as the larger snowpack melted.

![Area-weighted snow, liquid water, outlet discharge and sediment with precipitation fixed at +15%. Lowering the threshold increases liquid water during both 1986 floods and can overpredict February.](blackwood.png)

**Start with −1 °C at the existing +15% precipitation** if the aim is a modest, single-parameter change. It raises later KGE to 0.788 and NSE to 0.702. February 18 rises from 1.96 to 17.83 m³/s against 20.73 measured. Test −1.5 °C alongside it with snow observations. At +15% this gives KGE 0.841 and NSE 0.710. Increasing precipitation alone to +20% at 0 °C gives KGE 0.613 and NSE 0.264.

The highest scoring combination, −1.5 °C and +20%, masks three problems.

* [Winter volume](seasons.csv) runs 80% high while spring is 20% low. Summer bias improves from +75% to +4%. Autumn remains 116% high. The −1 °C and +15% trial cuts winter excess to 32% and leaves summer 23% high.
* February 18 reaches 28.05 m³/s and March 8 reaches only 12.80 against 26.05 observed. The [water-year peak](peaks.csv) looks accurate at 46.15 versus 46.44 m³/s, but falls on 18 February instead of 8 March. The October 1982 simulated peak of 89.99 m³/s also exceeds the observed maximum of 19.45 for that entire water year.
* [Omitting 1986](omit.csv) leaves later KGE of 0.811 for 1.0.0, 0.800 for 1.1.0 and 0.828 for the top trial. The −1 °C and +15% trial reaches 0.844 on those same dates. The top trial beats 1.0.0 in all seven omissions, but the size of the gain depends heavily on the flood year.

### Sediment remains a separate problem

The gauge estimates suspended load. Modeled export includes coarse material. The [fixed event windows](events.csv) distinguish missing flood load from persistent excess outside storms. All values below are metric tons on later dates.

| Case | Two largest floods | Other 15 events | Outside events | Total | Events within ±50% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gauge | 5,228 | 1,427 | 831 | 7,486 | — |
| 1.0.0 | 450 | 552 | 3,596 | 4,599 | 5 |
| 1.1.0 | 60 | 542 | 3,649 | 4,252 | 5 |
| 1.1.0 at −1 °C and +15% | 800 | 690 | 3,394 | 4,883 | 6 |
| 1.1.0 at −1.5 °C and +20% | 1,768 | 895 | 3,556 | 6,219 | 5 |

At the unchanged 1.1.0 water settings, none of the six [channel changes](sediment.csv) improved the combined training score. Reducing settling exposure from 0.1 to 0.01 raised later hits to nine, but sent 7,829 t outside events. Resolve the water timing and investigate sediment sources during the two floods before fitting exchange again.

## Cedar has a smaller gain

The original calibration used one quarter of the archived hillslope bedrock conductivity. Reducing that to one eighth raises later KGE to 0.842 and NSE to 0.690. **One eighth is a useful first trial.** Summer volume bias moves from +17.1% to +0.5%, and simulated sediment rises 13.6% over the full history. One sixteenth gains only another 0.003 KGE, reverses summer bias to −7.8% and raises sediment 21.5%. No Cedar sediment observations entered the study.

One sixteenth wins every training comparison with one calendar year omitted. Its later KGE advantage over the 1.1.0 reference ranges from 0.009 to 0.030 across nine omissions. The fifth percentile of daily flow moves from 0.335 to 0.218 m³/s against 0.232 observed. The 25 November 1999 daily mean rises from 28.12 to 29.44 m³/s against 42.76 observed. Autumn volume remains 36% low. Check groundwater and sediment observations before adopting this low conductivity. It is the lowest value tested.

[Replay instructions and Cedar failure](replay.md) · [All flow trials](flow.csv) · [Seasonal scores](seasons.csv) · [Event loads](events.csv) · [Daily process windows](windows.csv)
