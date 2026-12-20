# Watershed sediment output tracker

[Work package](package.md) · [Active plan](prompts/active/implementation.md)

| Stage | Evidence |
| --- | --- |
| Daily reach writer | All reach-days match the bed balance and EBE export on the connected storm. Daily routing produces null loose-stock fields. |
| Hillslope attribution | Individual annual contributions match three independent tracers. The [two-year fixture](rollover.py) exports 0.004511 kg from an earlier year with zero new supply. |
| Cost and scale | [Methods and build variants](methods.md). [Cost investigation](optimization.md) and first-year block comparison completed. Both [full-history comparisons](comparison.md), [artifact checks](readback.txt) and [source occupancy replays](source-occupancy.csv) completed. See the [default-on resource assessment](results.md#cost-of-the-default). |
