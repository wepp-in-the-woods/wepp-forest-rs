# One step crossed the wrong hour in the binary pass

**First failure.** At `055d060a`, the 15 s experiment on deck 1143
completed all six years. Both the strict interval reader and
`pass-boundary` stopped with `HBP-E-015` on 2024/006. The six interval
masses for the hour ending at 10:00 summed to 1.1249810889131362 × 10⁻⁵ kg.
The hourly ledger held 1.1249810889126926 × 10⁻⁵ kg. That is only
4.44 × 10⁻¹⁸ kg apart. The failure mattered because an otherwise complete
history could not enter the watershed.

## Root cause and correction

At OFE 5, simulation day 1467, the first step of the next hour began
at exactly 36,000 s. It lasted 4.450323855986045 s and carried
0.06787186315310861 m³ and 0.00001372323435653619 kg. Its absolute
end time rounded to 36004.450323855985 s. Subtracting 36,000 s
recovered a duration shorter by 1.438 × 10⁻¹² s.

[The old split](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/055d060a53d937f29c6dc4612a490acadf48f433/src/continuous/erosion/timed.rs#L653-L671)
worked backward from the rounded end. It assigned the residual duration
to the previous ten-minute bin. A scratch trace of this one call showed
the fifth class in slot 60 rising from 1.1554162948228366 × 10⁻⁶ to
1.155416294823292 × 10⁻⁶ kg. That slot had already closed. The separate
hourly budget correctly credited the whole step to the next hour.

[The correction](../../../src/continuous/erosion/timed.rs#L653-L684)
uses the accepted start to identify the first bin and assigns all
remaining water and class mass to that bin. Furrow intervals supply
their start from their endpoint and duration. Direct waves already
record their start. The change leaves the hydraulic trajectory, WEPP
equations and [strict reader](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/payload_validator.rs#L481-L520)
unchanged. There is no tolerance or small-load cutoff in the split.

## Reproduce

Use the [manual experiment](methods.md) with the original side inputs.
In scratch, set the hill build pin to `055d060a53d937f29c6dc4612a490acadf48f433`
to reproduce the failure. Read the 15 s pass with the same compiled
`intervals` example used by the delivery comparison.

```sh
"$w/1/target/release/examples/intervals" "$w/runs/1143/4/reports/H1.hbp" > "$w/slots"
```

For the operand trace, print the event date just before
`validate_intervals` in a scratch reader. In the original scratch model,
observe `step.start`, `step.end`, `step.dt`, direct volume, `balance.exported`
and `arrivals[59]` before and after the direct call to `record_departure`
when `source == (5, 1467)` and `step.start == 36000.`. Replay from day one.
The pinned native Forest writer at `b96bfced`,
`fpm-src/hillslope_binary_pass_writer.f90`, emits schema 2.0 and lacks
the Rust 2.2 interval array. A native comparison cannot exercise this
split. The independent checks are the recorded interval support,
strict pass readback and unchanged daily physical reports.

The [regression](../../../src/continuous/erosion/timed/tests.rs#L414-L451)
uses 1 m³ over 0.1 s at the same boundary. It failed on the parent with
1.4552 × 10⁻¹¹ m³ in the preceding bin. It now leaves that bin empty.
A step beginning one representable instant before the boundary keeps
that genuine overlap. Starts at and immediately after it do not send
flow backward. The two focused tests took under 0.01 s locally.

## Corrected replay

At `674b0e54` both sums for the failing hour are
1.1249810889126926 × 10⁻⁵ kg. The fifth class remains at its pre-step
value. The parent observation build reproduced the rejected pass byte
for byte. All six physical hillslope report directories matched between
parent and correction. Every corrected pass passed strict validation.
The ten-minute bytes changed, so regenerate interval passes before
using them as references.

At the normal 60 s ceiling the [largest difference](impact.csv)
in ten-minute delivery on 1143 was 2.48 × 10⁻¹¹ kg on 2023/344,
slot 140. The paired watershed outlet changed by at most
1.46 × 10⁻¹¹ kg in a day, on 2025/352. The six-year sums at the
watershed outlet both rounded to 1,359,528.3055247653 kg. The defect
affected the ability to read the experiment. There is no evidence it
explained a large yield discrepancy.
