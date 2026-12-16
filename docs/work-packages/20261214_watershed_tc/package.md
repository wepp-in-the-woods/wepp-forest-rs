# Direct outlet time of concentration

**Implemented and verified** at Rust `5d7917a2197600e32a7eff7edb2df5f8a8743213`,
parent `4ac0796`. The [watershed command](../../user-guide.md#direct-wepppy-parquet)
recognizes tc.txt beside the control file. With Parquet enabled, it
creates tc_out.parquet on the first qualifying event. A deck without
the sentinel produces the same other 19 tables when both drivers run.
The workspace tests passed with 403 successes and three ignored.

## Sources and checks

Forest `b96bfced25b7388e930100693f5549df93375a99` WSHDRV, WSHRUN, WSHPEK
and WSHTC supply the branch order and REAL arithmetic. Pinned openWEPP
`ce22bcd` had no matching Rust WSHTC implementation. The vendored HBP
reader now retains the existing time of concentration in hours, with
no wire change. [Channel timing](../../../src/channel_tc.rs) follows
the unimpounded path. It chooses the longest upstream time or a local
hill, retains the head hill time, and length-weights slope and Manning
roughness over the chosen path. Travel time uses the water balance
volume and duration before MC4. First-order reaches include the top hill.
Equal times preserve Forest's left, top, right channel precedence.

WSHDRV resets time to zero daily. It calls WSHRUN above 0.001 m³
before routing and selects unit 65 output above 0.005 m³ after routing.
The rationale for those cutoffs is unknown. A recession day can have a
reported zero time. Tests cover both sides and equality for each cutoff.
Neither decision changes water flow. Storm timing follows the climate
record until IDAT updates it. DISAG counts only positive melt hours and
uses the first maximum in that sequence. CONST uses the full duration.
DBLEX limits a varying peak to 99% to retain a falling limb.

WEPPpyo3 tc_out.rs keeps the outlet channel only. The seven fields
include calendar year, two Julian day aliases and one-based simulation
day index. Compare the [schema](../../../src/interchange/schema.rs)
against WEPPpy watershed_tc_out_interchange.SCHEMA with metadata.
Use the [replay commands](../20261214_direct_parquet/package.md#replay)
for the [recorded results](replay.txt). The M4 fixture enables tc.txt
on both the Rust and native copies. The full replay uses the same source
pins, inputs and Linux extension as the [LOSS package](../20261214_watershed_loss/package.md).
The test checks all Rust output dates against routed outlet volumes,
converts the separate Forest timing report and joins on year and day.
The leap-year CLI test checks the first storm peak and duration.

## Matched routine inputs

In a scratch copy, record each call's day, element, channel, left, right
and top hill and channel IDs, length, profile slope, roughness, pre-MC4
volume, duration, three HBP hill times and result. Run the pinned
src/wshtc.for with its watershed includes using gfortran -std=legacy
-fno-automatic -O2. Restore ICH and IDELMT from element and channel,
copy channel parents to NCLTMP, NCRTMP and NCTTMP, clear HTCC and HTCS
at day start, and replay in network order with the WSHDRV gate.
All 1,095 M4 and 7,686 Kamloops channel-days agreed at REAL precision.
The year 1 day 30 M4 regression uses 894 m, slope 0.019934835,
Manning n 0.04, 532.491 m³, 43,200 s and right hill time 0.5066932 h.
Both calculations return 0.92344797 h.

## Whole histories

Timing quantities are event attributes. Compare individual days in
hours against Forest's 0.01 h print precision. Water and sediment
period totals are in [LOSS](../20261214_watershed_loss/package.md#verification).

- M4 element 4 had 773 Rust rows and 777 Forest rows with 772 common
  dates. Rust alone selected year 2 day 286. Forest alone selected
  year 1 days 237 and 253 and year 3 days 186, 187 and 253.
  The largest concentration time gap was year 3 day 121, 6.038775 h
  versus 3.02 h. Rust entered with 0.024158478 m³ and 86,400 s.
  Forest printed 0.5131962 mm over 625.8 m² in CHNWB. With the Rust
  inputs the native routine returned 6.038775 h. Storm duration
  differed most on year 3 day 363, 6 versus 2 h, and peak time on
  year 3 day 62, 7 versus 1 h.
- Use the [Kamloops staging steps](../20261214_watershed_loss/package.md#kamloops-network)
  with its original tc.txt and the same 53 HBP files for both routers.
  All 366 dates matched at outlet 74, channel 21, year 2060. Maximum
  concentration time difference occurred on day 287, 0 versus 2.31 h.
  Rust had zero pre-routing runoff. Forest printed 0.71 m³ routed.
  Maximum storm duration difference was day 70, 0 versus 8 h.
  Peak time differed most on day 89, 8 versus 1 h.

## Next action

Trace entering snow, hourly melt and channel storage on the discrepant
dates from day one. Repeat the shared-input check after hydrology changes.
