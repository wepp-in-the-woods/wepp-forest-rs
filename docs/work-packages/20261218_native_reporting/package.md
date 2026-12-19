# Native reporting · revision 5

**December 19 UTC update.** The [1.2.1 qualification](../20261218_release_121/package.md) clears the original catalog hold for the verified reader pair. Worker qualification remains open. The findings below describe the original reader.

**Verified locally on 2026-12-18. Hold release for the shared catalog reader.**
The native implementation is ready for review. The pinned full catalog returned
paths without field definitions for every original file. Directory refresh
matched all 58 schemas. [Methods and reproducer](methods.md) cover the repair
boundary and replay. No deployment, downstream runner change or new release.

## Decisions

The [reporting contract and examples](../../run-files/v1/reporting.md) define
both interfaces, file ownership, ordered fields, units, nulls, groundwater
timing and recovery. The [capability snapshot](capabilities.json) is from
the measured executable.

- Annual water observes each typed daily WAT row in the existing consolidation
  stream. The full admitted geometry fixes footprint and outlet even on a day
  with missing upstream data. Keep September-ending partial years, daily WAT,
  native IDs and accumulated depths. Mapping and averaging belong to WEPPpy.
- Named Runoff and routing use PASS surface volume. Physical annual Q is the
  terminal WAT depth over the full hill. Only terminal lateral depth needs an
  area conversion. Raw summary Q and QOFE remain diagnostic volumes. On Grand
  Lake hill 1, year 1 day 1, PASS 3398.627685546875 m³ gives 36.66646332527865 mm
  versus physical 36.666465759277344 mm. This is consistent with single-precision
  delivery volume and the double-precision footprint. No reconciliation factor.
  Current Forest admits small positive flows. A bounded legacy WSHPAS case on
  leap day tests the previous representable double below 1 mm, equality and the
  next double above. Only the first has suppressed PASS and zero named Runoff.
  Annual Q retains each physical value, independent of QOFE at 5 mm.
- Consolidation binds closed sources and effective coefficients once. The
  optional inline request belongs in every strict hillslope control because
  it changes the success boundary. Default off allows independent routing.
  A strict file of native IDs avoids argument limits and leaves connectivity
  to the channel owner. Require a new destination outside interchange for every
  subset so catalog discovery cannot mistake one for the canonical report.
- One deterministic serial reducer scans selected observations in native
  order. PASS establishes calendar, WAT supplies geometry, SOIL supplies TSMF
  and sparse ELEMENT supplies rain and snow estimates. Requiring native files,
  even empty ones, distinguishes interrupted work from absent event estimates.
  Selection precedes every sum and the reservoir recurrence. Report groundwater
  uses admitted daily fractions and initial depth. The simulation has separate
  first-day recharge and volume arithmetic. Adding HBP baseflow would count it twice.
- Disabled means no reservoir. The pinned calculation with three numeric zeros
  still stores recharge. On Grand Lake hill 1 the maximum difference was
  year 1 day 43, 1.0281600058078766 vs 0 mm. On the dry case it was year 1
  day 41, 0.9791087210178375 vs 0 mm. Neither changed flow. Enabled zero
  coefficients are distinct from omission. Incompatible contributors fail
  explicitly. No adjacent sidecar, ambient override or NoDb input is consulted.

## Provenance and evidence

Remote HEAD was origin/main at the reviewed merge of PR 18,
`f8764afd7d155622f987f11c874bbd29352e18d6`. Development used the dedicated
`native-reporting` worktree. The measured implementation is
`51cf8a6f958390fd603da25f2b099633684f7144`. Parent and candidate hashes and
[replay steps](methods.md) accompany the [parent inventory](parent.json),
[parent file hashes](grand-parent.sha256) and [dated comparisons](comparisons.txt).

WEPPpy plan `8e219dd16cacfe284026b2d828b03a29dce4755c` supplies decisions
R7, R9 and R11, ADR-0099 and mofe-water-v2. Pinned openWEPP
`ce22bcd2` has related solids densities in
`crates/openwepp-runner/src/totalwatsed3.rs` but a different output contract.
The source fork follows wepppyo3 `fd01cc0c642a5c0e2703837d7708961edc458782`,
`wepp_interchange/src/{totalwatsed,totalwatsed_schema}.rs`. Retain the
BSD 3-Clause copyright, conditions and disclaimer in source and binary
distribution materials per [NOTICE](../../../NOTICE). Forest uses its own
Arrow writer, native schema checks, explicit disabled state, stable addition
order and publication rules. No Python or Fortran runtime is required.

| Release-mode replay | Physical dates | Annual rows | Original paths checked | Summary runoff mm | Delivered kg |
| --- | ---: | ---: | ---: | ---: | ---: |
| Connected Grand Lake | 365 | 2 | 25 | 36.66646333 | 16324.68599 |
| Mixed P11 | 366 | 8 | 13 | 25.32603277 | 0 |
| Blackwood | 2557 | 5000 | 633 | 1611.60089012 | 1385415.74886 |

Original typed values, order and nulls matched the parent. HBP, manifests and
CSV matched byte for byte. Intentional field metadata changes are versioned.
Independent daily and annual reductions passed. The largest Blackwood annual
difference was 2.27 × 10⁻¹³ mm. Inline, standalone and explicit outlet outputs
matched byte for byte on the mixed case. Routing and standalone each finished
first in separate overlapping runs. Both cancelled branches retried successfully
without disturbing the other branch or rerunning hydrology.

## Revision 6 handoff

1. Require the measured capabilities, interchange 1.2, HBP 2.2, WQ v2,
   field definitions 1, annual mofe-water-v2 and TotalWatSed3 v1. Use the
   [supervisor checks](../../run-files/v1/batch.md) and validate the expected
   generation. Record the receipt digest outside the output tree. A digest
   detects stale dependencies and cannot authenticate replacement of a whole job.
2. Release no dependents on failed hillslopes. After successful default execution,
   route and aggregate independently. Reserve one CPU per summary. Drain JSONL v1
   including fingerprint, aggregate, finalize and verify. Require successful exit
   and owned publication. Inline success already includes the canonical result.
3. Bind exports to generation and sorted selection digests. Resolve channel
   membership upstream. Slice dates after full-history calculation. Keep WAT for
   physical consumers and preserve the original summary through ash processing.
   Keep DSS, caches, ash recalculation, Fortran interchange and RQ with their owners.
4. Retry only the failed branch. Preserve siblings, quarantine only confirmed
   abandoned stages, and inspect ambiguous late exits before any retry. Use fresh
   export paths and a filesystem supporting exclusive hard links.
5. **Next action for the shared reader owner** is to support current Parquet
   column orders and surface scan errors. Re-run [consumers.py](consumers.py)
   on untouched bytes, compare every field including Date32, and qualify HBP 2.2
   and worker dependencies separately. Hold release until these checks pass.
