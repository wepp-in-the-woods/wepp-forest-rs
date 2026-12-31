# HBP 3.0 · Hillslope recharge contract

For the optional watershed read strategy, see [compressed read-ahead](hbp-read-ahead.md). The 3.0 byte contract is unchanged.

**Frozen GW2 contract · 28 December 2026 · [Groundwater design](groundwater.md#pass-boundary)**

Use **major 3, minor 0** of the hillslope binary pass (HBP) for one
profile, `wepp-forest-rs/interval-recharge-v1`. This is a breaking change
in who owns groundwater. A 3.0 hill supplies bottom drainage. Only the
watershed can report baseflow, deep seepage and groundwater storage.
No released reader or writer is authorized by this document to claim 3.0.

The [GW2 manifest](../work-packages/20261228_groundwater/gw2/manifest.json)
pins the reference files, schema IDs, controls, decoded values and identity
vectors for every suite. See [implementation and verification](../work-packages/20261228_groundwater/gw2/README.md).
The [GW3 reader checks](../work-packages/20261228_groundwater/gw3/README.md)
passed in isolation. Production roles still require integration and release
qualification.

## Version ownership

The [2.3 prototype and interval release](../work-packages/20261219_hbp23/package.md#file-format)
used the same file version with different producers and day encodings.
A version-only probe could accept the wrong file. Some historical 2.1
files also require layout-specific handling. Freeze those compatibility
rules, including rejection of the obsolete 2.3 prototype.

| File version | Day minor | Profile and meaning | Recharge watershed |
|---|---:|---|---|
| Historical 1.x and 2.0–2.1 | Existing rules | Historical daily, paired or source layouts | Reject |
| 2.2 | 2 | `wepp-forest-rs/interval-v1`, hill withdrawals | Reject |
| 2.3 prototype | 1 | `wepp-forest-rs/pollutants-v1` | Reject everywhere |
| 2.3 interval | 2 | `wepp-forest-rs/interval-pollutants-v1`, hill withdrawals and panel | Reject |
| **3.0** | **0** | **`wepp-forest-rs/interval-recharge-v1`, actual recharge, no panel** | Require on every hill |

A released or externally shared version pair is immutable, including
experimental fixtures. Never assign a different layout to that pair, even
with a different producer string. Use a distinct development identity in
scratch until the contract is frozen. Allocate a new minor for compatible
extensions and a new major for incompatible layout, units, timing or
ownership changes. Register each pair, producer, day encoding and fixtures
here **before** distributing it. Reject unknown versions even when a
reader understands a higher minor. A later pollutant profile needs its
own allocation and a groundwater solute contract.

### Next HBP revision · Zero sediment export

When HBP next needs a format revision, include an explicit `WATER_ONLY`
surface event. Keep 3.0 frozen and leave the next version number unassigned
until that revision is scoped. This optimization alone does not warrant a
format change.

After closing the sediment balance, require exact zero in all five daily
class concentrations, all 24 hourly masses and all 144 × 5 interval masses.
Any positive export keeps the full event. Omit only the hourly and interval
sediment arrays. Readers supply exact zeros only for the explicit tag.
Preserve all water and timing data, gross detachment and deposition,
recharge, and state snapshots. Continue channel sediment routing.

Coordinate the [producer, consumer and fixture changes](../work-packages/20261229_rock_outcrop/performance.md#conditional-hbp-delivery)
in the same revision. Use the [R4c carryover and channel examples](../work-packages/20261229_rock_outcrop/r4c/README.md#why-r3-still-runs)
as regression cases.

## Exact producer contract

Use the [2.2 writer](../../src/continuous/hbp.rs) as the structural
reference. The following differences define 3.0.

1. Keep `H<ID>.hbp`, the eight-byte `WFPHBP01` container magic, little-endian
   integers, compression, offsets, CRC32C coverage and `ENDHBP01` footer.
   The next two u16 values are 3 and 0. The magic versions the container
   separately. Require the exact producer above, the encoding tag
   `forest-si-scaled-i64-recharge-f64-v1`, five classes and
   `wepp-gregorian-v1`. Preserve the 2.2 unconfigured metadata layout,
   including its four reserved zero doubles. Require the exact
   [GW2 digest values](../work-packages/20261228_groundwater/gw2/README.md#one-fixture-authority)
   for the literal wire schema bytes and the counted binary registry.
   Validate the in-file registry as well.
2. Every day header carries payload minor 0 under major 3. Resolve the
   complete file profile before decoding a day. Keep 2.2 event-kind rules,
   field order and scaling for surface, lateral, tile and sediment. EVENT
   retains both 24-value hourly arrays and 144 rows of water in m³ and five
   class masses in kg. Do not rescale class mass when rounding water.
   Recharge alone never creates a surface or subsurface event.
3. On EVENT, SUBEVENT and NO EVENT replace the **two scaled i64**
   baseflow and seepage fields immediately before state with **one
   little-endian IEEE 754 binary64** `bottom_drainage_m3`. It is a
   finite, nonnegative daily volume, including on days without runoff.
   No sentinel, extra withdrawal fields, SRC3 extension or panel is legal.
   Sum accepted bottom flux over all OFEs once using the existing areas.
   Exclude lateral and tile water. Never derive recharge from withdrawals.

   **Terminal OFE, deepest cell.** Include its accepted restrictive-layer
   flux in that sum, even when supplied by upstream lateral flow. Compete
   downward and lateral losses on the actual cell before handoff. Preserve
   undrained storage. Only the lateral flux crossing the final face (all
   depths) goes to the channel. Never sum internal lateral crossings into
   outlet water, add a downstream soil column or drain the last cell twice.
   Verify [the cell split](../../src/continuous/water_tests.rs) and require
   a wet terminal bottom on the unequal-area GW5 writer fixture.

4. Remove state ID 300 (`linear_reservoir_groundwater_storage_m3`) from
   both registry and snapshots. Retain the other 25 IDs in 2.2 order,
   with their existing dimensions and representations. No zero placeholder.
   Recompute counts, lengths, directories, offsets and checksums.
5. Include every real Gregorian day from the first simulated day. Common-year
   slot 366 repeats the closing state with NO EVENT and zero recharge.
   Validate before skipping it. Leap-year day 366 advances storage normally.

Keep the hill portion of the [v2 control contracts](../work-packages/20261228_groundwater/gw2/README.md#configuration-ownership).
Require a pass destination on a distributed hourly v2 hill. The [GW8 reader](../run-files/recharge.md) defaults to `outputs.pass_layout = "interval_recharge"` and rejects any other layout on v2. The [GW7a watershed v3](../work-packages/20261228_groundwater/gw7a/README.md#interface-changes)
requires channel groundwater v2 and rejects `inputs.aquifer`. Deep seepage
goes only to the deep aquifer. The earlier v2 watershed returned that
water to the gauge and is historical. Reject legacy `inputs.gwcoeff`,
pollutants, SRC3 and daily routing at run-file validation. V1 stays unchanged.
No flag, environment variable, file extension or automatic retry selects
a schema. These settings are unavailable in current releases.

## Consumer and publication contract

| Owner | Required behavior |
|---|---|
| Forest-RS hillslope | Streamed, batch and standalone writers emit the same profile. Report recharge, omit hill groundwater stocks and withdrawals. |
| Forest-RS watershed | The [shared parser](../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs), [network reader](../../src/pass_boundary.rs) and [annual replay](../../src/pass_store.rs) validate one homogeneous generation. Credit each real hill-day once to its mapped reach at day close. Preserve interval routing for all-dry histories. |
| wepppyo3 | Both bytes and path readers enforce the same profile and return native hill ID, calendar date and binary64 recharge in m³ with the daily surface, lateral, tile and sediment values. Exclude padding. Reject 3.0 on APIs that can only represent withdrawals. |
| WEPPpy | Preflight the installed executables and packaged reader. Stage the original HBP bytes, verify embedded IDs against expected hills and bind each digest to its generation. Publish reports only after the full set validates. |
| Reporting and restart | Use [GW7a gauge and restart identities](../work-packages/20261228_groundwater/gw7a/README.md#interface-changes) for watershed v3. Preserve recharge as `bottom_drainage_m3` (Float64) in the new daily projection. Obtain baseflow, seepage and stocks only from the watershed ledger. Reject the old [independent reporting recurrence](../run-files/v1/reporting.md) and incompatible restarts. |

Keep the existing `hbp_schema_major`, `hbp_schema_minor` and
`pollutants_hbp_schema` meanings for legacy profiles. Add explicit
`hbp_write_profiles` and `hbp_read_profiles` arrays to the applicable
[CLI capabilities](../../src/main.rs) and [role sidecars](../../tools/release_sidecars.py).
An entry for this profile must match this object exactly.

```json
{"major":3,"minor":0,"producer":"wepp-forest-rs/interval-recharge-v1","day_minor":0}
```

The installed Python extension must advertise its own read support.
WEPPpy requires the same entry on the writer, watershed reader and
reporting reader plus support for the new report schema. Missing capability
means unavailable. A package version or a twelve-byte prefix cannot prove
support. Bind profile, expected hill set, calendar, input identity, output
schema and per-pass SHA-256 to the receipt. Include them in cache and restart
checks. Reuse the existing validation scan and digest work.

Validate at the reader boundary before publishing any result. Match the
requested profile, header, embedded ID, day layout, registry, calendar,
array counts, lengths and checksums even in an entirely dry network.
Reject missing, duplicate, mixed or stale passes. Report the file, expected
and actual profile, offending hill and date when known, and the action to
regenerate or install the matching reader. Preserve prior published outputs.
Never retry as 2.x, silently fill missing fields, or rename files to upgrade.

## Rollout and acceptance

1. Freeze schema bytes, digest values, decoded expectations and fixture
   hashes together. Include a common year, leap day, December 31, positive
   recharge on a dry day, runoff without recharge, SUBEVENT and five distinct
   class amounts. Decode independently in Rust and the packaged Python reader.
2. Reject old writer → recharge reader and recharge writer → old reader.
   Exercise mismatched header, day minor, profile and registry with valid
   checksums, plus bad CRCs, truncated or trailing bytes, invalid recharge,
   padding, filename substitution, stale receipts and a mixed last hill.
   Confirm historical fixtures still give their original results.
3. Qualify readers and reporting first, then the writer and WEPPpy producer.
   Test staged and installed artifacts together. Verify the new recharge
   independently against bottom-layer debits and compare the unchanged
   2.2 water and class amounts through both 3.0 readers. Check conservation,
   worker determinism, restart and the [watershed budget](groundwater.md#watershed-runtime-budget).
4. Regenerate **every hill from day one** in a new generation. Reuse those
   passes for watershed-only parameter changes. Roll back with the previous
   complete deck, passes and matching readers. No in-place conversion.
   Keep deployment and changes to production defaults subject to review.
