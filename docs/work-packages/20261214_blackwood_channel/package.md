# Blackwood Creek channel sediment budget

**The 1 May 1987 load came from widespread channel detachment driven
by lateral inflow.** Both Rust and native Forest produced about 7.63
tonnes at 19 Pa, compared with 1.36 tonnes of suspended load at USGS
10336660. Setting channel erodibility to zero removed the modeled load.
The experiment held the [calibrated hydrology](../20261214_blackwood_hydrology/package.md)
and all hillslope inputs fixed.

![Cumulative detachment across the network and the effect of reducing erodibility on validation loads.](sources.png)

## 1 May 1987, calendar day 121

Of the water entering the network, 115,989.69 m³ came from lateral
drainage (including any tile drainage) and 281.40 m³ from groundwater
baseflow. Both hillslope surface runoff and local channel runoff were
zero. Routed storage fell from 8,133.46 to 7,874.35 m³. Transmission
loss was 221.00 m³. The outlet discharged 116,330.95 m³. Summed inputs
less losses, storage change and outlet flow leave −21.73 m³ (−0.019%
of outflow). The two shear settings gave identical water histories.
The flow fell short of the measured daily mean, 1.35 vs 2.21 m³/s.

| Network quantity | 19 Pa | 10 Pa |
| --- | ---: | ---: |
| Hillslope sediment, kg | 0 | 0 |
| Reaches exceeding critical shear | 239 | 265 |
| Reaches detaching sediment | 239 | 265 |
| Detachment, kg | 7,625.023 | 9,907.189 |
| Deposition, kg | 0 | 0 |
| Outlet reach incoming load, kg | 7,179.244 | 9,350.477 |
| Outlet reach detachment, kg | 445.769 | 556.699 |
| Rust outlet export, kg | 7,625.013 | 9,907.176 |
| Native Forest outlet export, kg | 7,625.04 | 9,907.23 |

[All 306 reaches](reaches.csv) have positive remaining bed depth.
The deck specifies a 900 m erodible depth in every channel. Even the
shallowest remaining segment entered the day with more than 896 m.
This input effectively removes bed exhaustion as a constraint in this
experiment. It does not establish the actual thickness of mobile sediment.

The largest contributor was element 739. At 19 Pa this 1,240.7 m
reach with slope 0.252 received 104.58 kg, detached 585.23 kg and
exported 689.82 kg. Maximum effective shear among its endpoints was
3.963 lb/ft² against 0.399 lb/ft² critical. The ten largest contributors
accounted for 43.5% of detachment. Summing reach exports would count
upstream sediment repeatedly.

In Rust, `src/channel.rs` routes the combined water hydrograph before
`sediment_reach` computes shear from routed peak flow. It derives duration
from volume divided by peak. `Bed::rate` uses a triangular event with
twice that duration and scales incision by excess shear, exposure and
erodibility. See native `src/chnrt.for` lines 209–211 and `src/dcap.for`
lines 153–166. This path admits subsurface water to the channel and can
detach bed material even when incoming sediment is zero. The routed
class loads pass downstream on the same day.

## Validation and controls

The [comparison](scores.csv) uses the [same 17 event windows](../20261214_blackwood_sediment/events.csv)
and 2,464 days from 1 January 1986 through 29 September 1992. These
diagnostic controls were chosen after examining validation. The original
channel erodibility K is 1e-6 in both input files. The reduced trial uses
1e-7. The zero trials disable detachment. None changes the project.

| Setting | Outside events without hillslope runoff, t | Two largest floods, t | Other 15 events, t | Events within ±50% | All days, t |
| --- | ---: | ---: | ---: | ---: | ---: |
| USGS suspended sediment | 177.1 | 5,227.8 | 1,426.8 | — | 7,485.7 |
| 19 Pa | 1,466.0 | 472.3 | 1,114.4 | 10/17 | 8,035.6 |
| 10 Pa | 2,499.4 | 503.5 | 1,296.9 | 11/17 | 10,329.6 |
| 19 Pa, K ÷ 10 | 146.7 | 392.8 | 445.5 | 1/17 | 2,995.8 |
| 19 Pa, K = 0 | 0 | 384.0 | 371.1 | 1/17 | 2,435.5 |
| 10 Pa, K = 0 | 0 | 384.0 | 371.1 | 1/17 | 2,442.6 |

All-day totals include another 646 days outside events with hillslope
surface runoff. WEPP reports total export. USGS measures suspended
sediment. Loads are unscaled for the modeled 26.696 km² and gauged
29.01 km². The measurements alone cannot establish a code defect.

* Every one of the 1,729 days outside events with zero hillslope surface
  runoff had detachment. Median counts were 151 reaches at 19 Pa and
  213 at 10 Pa. Total reported deposition across these days was below
  0.016 **kg** at either shear. Lateral drainage supplied 33.05 million
  m³, baseflow 0.38 million m³ and channel runoff 0.025 million m³.
* On 1,556 of those days local channel runoff was also zero. Restricting
  further to the 853 days with simulated daily discharge at or below the
  gauge, the 19 and 10 Pa runs exported 613 and 1,045 tonnes against 129
  observed. This pattern persists after excluding overpredicted discharge.
* The February and March 1986 floods together received 384.0 tonnes
  from hillslopes and 88.3 tonnes of channel detachment at 19 Pa, with
  zero reported deposition. Even recovering all deposited material could
  not supply the missing mass. Reducing K across the network improves
  the aggregate between storms but loses nine of ten successful event
  predictions at 19 Pa.

**Decision.** Retain 19 Pa and the original K as the investigation
baseline. The next step is to check whether mapped channel materials,
bed armoring and mobile sediment depth support applying the same
erodibility to all 306 reaches. For the two large floods, examine
runoff and hillslope sediment supply alongside the channel inputs.
A blanket reduction in K is a poor solution to the timing mismatch.

## Verification and replay

* The [19 Pa](budget19.csv) and [10 Pa](budget10.csv) daily budgets
  reconstruct all 4,749 days from January 1980 through December 1992,
  including warm-up. The [observer](observe.patch) records the minimum
  endpoint bed depth in feet before and after each reach, peak effective
  shear in lb/ft² and water and sediment terms in m³ and kg. Opening
  storage is the previous stored value. On day one MC4 initializes its
  routing storage from inflow, so use the recorded change for balances.
  The [reducer](budget.py) verifies every reach's parents and hillslope
  supply. All instrumented outlet and channel reports matched the
  corresponding release files byte for byte.
* The daily sediment residual is outlet export minus hillslope input
  minus detachment plus deposition. The `handoff_kg` column sums the
  differences between sediment transferred in single-precision
  concentrations and the separately reported export upstream of element
  892. On the 1,729 days, residuals totaled −1.552 and −2.606 kg, of
  which transfers account for −1.560 and −2.615 kg. Over the full history
  the largest absolute daily residuals were 0.609 and 0.629 kg on
  10 November 1983. Both are small relative to that day's export above
  277,000 kg.
* [Paired outlet records](outlet.csv) and [largest differences](parity.csv)
  match element 892 by calendar date. Across 13 years Rust exported
  49.31 kg more than Forest at 19 Pa and 58.12 kg more at 10 Pa.
  Both largest daily mass differences occurred on 9 June 1986, +3.04 and
  +3.86 kg. Both models put the same events inside the ±50% band at
  each shear. Forest prints kg and m³ to two decimals and peak m³/s to
  five. The archived tables retain 12 significant digits.
* Rust `20c1661b8a0c6e6513a010e713e9131e36616aa5` used the
  [rock25 histories](../20261214_blackwood_hydrology/package.md) with
  Kcb 0.65, quarter bedrock conductivity, 0 °C snow threshold and
  0.04/day recession. Forest `23918d27f54dde8e45ee55b244080f1091fec517`
  with WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` used the
  same Rust HBP 2.1 passes. This tests watershed routing parity. The
  [runner](replay.py) edits paired channel parameters in `pw0.chn`
  and V7778 `pw0.sol` in private decks. All five Rust settings gave
  identical outlet volume, peak, `chan.out` and `chanwb.out`.

From the Rust checkout, use the hydrology package prerequisites and set
`FOREST_ROOT` and `WQ_ROOT` to those source checkouts, or set `FOREST_BIN`
to the corresponding HBP watershed executable. Run

```bash
bash docs/work-packages/20261214_blackwood_channel/run.sh
```

Pass the prior hydrology workspace's `full/rock25` directory as the
optional argument to reuse the hillslope runs, as in this investigation.
[Scoring](score.py) checks agreement with the previous calibration.
[Independent checks](check.py) recompute the focal reach budget, validation
scores and native classifications from the tables.
