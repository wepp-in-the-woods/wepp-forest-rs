# Decision rule for the D6 runtime replay

28 December 2026 UTC · [Campaign requirement](../controls.md#d6-performance-requirement)

Use the archived D6 distributed competing-drainage executable as the reference.
Keep its five source OFEs on Blackwood 581, 2 m target surface spacing,
eight analytical intervals per hour, original face eligibility, common
surface-only thaw and initial state. Keep the forcing window, outputs and
calibration unchanged. Measure the cost of the scheduler separately from
the cost of subdividing the hillslope. Apply no map transformation. Each
strip already belongs to one source management reach.

1. Screen on 1980, including the January flood on Blackwood 581, the wet
   long Cedar 741 profile and single-OFE Blackwood 101. Rotate cores and
   repeat. Drop changes that make the wet cases slower.
2. Require identical output files and water ledgers. Use full histories
   from 1980 and compare the same 75 distributed decks on the same host,
   one thread each. Recheck the paired standard archives separately.
3. Require elapsed-time parity for the panel and Blackwood 581, with
   comparable or lower peak memory. Check the slowest wet cases and
   single-OFE hills separately. Repeat close comparisons with core
   assignments reversed. Keep the simpler original driver if resuming
   the wave at each hour adds a repeatable cost without application benefit.
4. Separately quantify what changes when replacing the fine study grids
   with the original OFEs. Inspect seasonal storage and ET, runoff, lateral
   flow, groundwater and flood peaks. A performance pass alone cannot
   establish interchangeability of these geometries.

The interrupted U5 optimization trials are outside the timing sample.
Keep U6, adoption and production changes on hold.
