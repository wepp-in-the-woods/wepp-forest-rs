# GW2 · One recharge boundary for all readers

**28 December 2026 · Contract frozen for implementation · Forest-RS baseline `c66f6320`**

[Groundwater package](../package.md#gw2) · [Pass specification](../../../requirements/hbp-recharge.md) · [Water balance](../../../requirements/groundwater.md#4-daily-conservative-update) · [Shared manifest](manifest.json)

The hill answers one question about groundwater. How much water actually
crossed the bottom of its soil today? The watershed determines when and
where that water reappears. This changes the meaning of a day even when
the hill supplied no surface runoff. Version 3.0 identifies that change.

GW2 supplies reference data and compatibility tests. The shipped CLI still
uses v1 controls and legacy passes. GW3 must qualify the Forest-RS read paths,
the installed Python extension and WEPPpy publication before enabling a
writer. The independent store calculation can proceed in GW4. Neither
stage may assume the dry-runon discontinuity has been resolved.

## One fixture authority

Pin [manifest.json](manifest.json) at SHA-256
`d1ca4a34b1b109051cbc63b6c2cf4f016f2d6f49745873beed8071bfd9e8c4f2`.
Paths are relative to this directory. Each suite reads the same manifest,
checks the hashes of the assets it uses and runs its cases by embedded
hill ID. No downstream fixture regeneration, inference from directory
names or relaxed expected values. Keep these bytes available at this
revision. Add coverage in a new fixture suite without changing 3.0.

| Contract | Canonical material |
|---|---|
| Byte order, counts, record order, CRC coverage | [wire.json](wire.json), SHA-256 `2603c3f6d2e39ca5ecdf4c26964def05b129ac57df706c16db07860d099c5f46` |
| Snapshot names, types and axes | [registry.json](registry.json) and [counted bytes](fixtures/registry.bin), binary SHA-256 `f8f756cc25a5f7ee9184e0225402b330f3b729642a05c303038a3d2c0536e9e0` |
| Independently specified daily values and boundary examples | [expected.json](expected.json) |
| Schema identifiers and field order | [ids.json](ids.json) and [interfaces.json](interfaces.json) |
| Digest order and restart vectors | [keys.json](keys.json) |

The first header digest is SHA-256 over the literal UTF-8 bytes of
`wire.json` including the final LF. The second covers the little-endian
u32 count and every encoded registry entry in order. Each digest occupies
32 bytes in the file. Compare both and validate the actual registry.
A reserialized JSON object can have different bytes. The schema digest
identifies a layout, independent of the SHA-256 of each produced pass.

In the registry, each tuple is ID, representation, unit, rank, name.
Unit codes 1–4 denote count, metres, m³/m³ and kg/m³. Repr 1 is scaled
signed i64 except the raw layer count. Repr 2 is binary64. Rank 2 runs
OFE then layer with zero fill after each OFE's active count. Preserve
2.2 snapshot meanings. The header path, climate label and timestamp
are descriptive. Use the embedded hill ID and the generation receipt
for association.

Retain the [2.2 interval checks](../../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/payload_validator.rs)
at `c66f6320`. Require finite nonnegative amounts. Six consecutive
600 s rows sum to the corresponding hour. Class totals match concentration
times the summed hourly volume. Compare regrouped sums within
`864 × f64::EPSILON × max(a,b)`. A dry row cannot carry sediment.
Use the existing [water scaling](../../../../src/continuous/hbp.rs)
and preserve unscaled mass. Reject nonfinite recharge and every negative
recharge. No small-flux cutoff applies.

## What the files test

| Files | Recharge reader | Historical reader |
|---|---|---|
| Four 3.0 controls | Accept 731 dates each | Reject before callbacks |
| Seven historical layouts and the standalone 2.2 hill 3 | Reject | Accept with original layout and withdrawals |
| Obsolete 2.3 prototype | Reject | Reject |
| 29 semantic faults with valid checksums | Reject | Reject |
| Four CRC faults and two framing faults | Reject | Reject |

The two 2.1 profiles have distinct producer tags. The prototype uses
the [earlier 2.3 encoding](../../20261219_hbp23/package.md#file-format).
The 1.x examples each have one day. The 2.x and valid 3.0 histories
have 732 physical file slots. Check common-year padding before excluding
it. The malformed dry history hides a wrong day minor in its last slot.

Read `expected.json` as sparse Gregorian replacements for `other_days`.
The alternate all-dry network uses hill 1 dimensions with every date
set to the default row and state 103 zero. Omitted hours, intervals,
state values and inactive layer positions are zero. Array indices start
at zero. Slot 366 of 2023 repeats December 31 storage. Leap day 2024
carries an EVENT with 2⁻⁴⁰ m³ of recharge, below the former 10⁻⁹ m³
quantum. Slot 366 of 2024 supplies 2.5 m³. Both EVENTs export 4 m³ and
15 kg across the same five classes. The 2.2 and released 2.3 equivalents
share these exact event fields. A legacy day carries withdrawals instead
of recharge and includes storage 300.

For the January 2 SUBEVENT, 200 m² × 0.0005 m and the last 100 m² ×
0.00025 m give **0.125 m³** of recharge. In the terminal bottom cell
0.8 m³ of internal lateral runon supplies 0.025 m³ of that recharge,
0.475 m³ retained and 0.300 m³ lateral export. Tile export of 0.150 m³
is separate. This is a constructed accounting example. GW5 must measure
the actual D6 debits on a wet unequal-area hill.

The six network cases bind each file to the expected ID at that position.
A different listing order is valid when the explicit ID-to-file map is
unchanged. The mixed final hill has the right ID, area and calendar.
Its legacy profile alone invalidates publication. Check the all-dry
network under interval routing. Test missing, repeated and swapped files
before replacing a prior accepted generation.

## Configuration ownership

The [hill](controls/p1.run.toml) and [watershed](controls/pw0.run.toml)
examples show the v2 bindings. These are configuration fixtures. Climate,
land management and hill soils are external inputs for a future full deck.
Values in examples confer no defaults. Both schemas inherit v1 path
resolution and unaffected field rules. Reject unknown and duplicate keys,
including duplicate assignments through tables.

| Owner | Required inputs and checks |
|---|---|
| Hill run file | `wepp-forest-hillslope-runfile-v2`, hourly balance, distributed hydrology, `outputs.pass_layout = "interval_recharge"`, `outputs.pass = "H<ID>.hbp"` and Parquet. Require the explicit layout. Preserve the hill soil and every restriction. |
| Watershed run file | `wepp-forest-watershed-runfile-v2`, Parquet, `inputs.channel`, `inputs.aquifer` and one explicit pass per structure hill. The schema requires interval 3.0 throughout. Omit `inputs.pass_layout` and `routing.sediment_mode`. Use MC4 at 600 seconds with zero external base inflow and the existing R3 updates. |
| Aquifer table | Require finite `initial_storage_mm` ≥ 0 and `recession_per_mm_day` > 0 in mm⁻¹ d⁻¹. Use A = sum of unique mapped hillslope HBP areas in m², counting the channel footprint within that catchment once. Keep the routing area calculation independent. |
| [Channel definition](controls/pw0.channel.toml) | `wepp-forest-channel-groundwater-v1` binds a relative `hydraulics` path to native 99.1 and a complete `[[reaches]]` table. Require one unique integer `reach_id` per one-based channel row, in the same order as slope and structure after sorting. In the example reach 1 is structure element 4. Validate this join once at load. |
| Channel reach | Require finite positive `drainable_depth_m` in m and `shallow_turnover_days` in days. Both `local_return_fraction` and `initial_shallow_fraction` are finite in [0,1]. Require positive finite mapped slope-file length and width. Resolve capacity from their product times drainable depth. No duplicate geometry or derived rates. |
| WEPPpy channel producer | Write a separate [7778.0 channel soil](controls/pw0.sol). Replace only the producer's artificial channel footer with `0 0 0` (inactive, mm, mm/h). Retain every bed horizon and hydraulic value. Never strip a supplied active restriction. The watershed rejects any active channel restriction, even with zero K. Respect native footer requirements in other supported formats. |

Require the new channel and aquifer together. Reject hill or watershed
`inputs.gwcoeff`, water quality, pollutant panels, SRC3, legacy independent
TotalWatSed3 reporting and routing overrides with v2. V1 keeps historical
controls, profiles and outputs. It rejects v2-only settings. An old binary
must fail on a v2 schema. Do not synthesize missing values from legacy
coefficients, neighboring hills, path names or environment variables.

## Reporting

[interfaces.json](interfaces.json) specifies four Parquet files, required
column order, keys and types. Put the corresponding literal ID from
[ids.json](ids.json) in UTF-8 file metadata `schema`. Use Arrow unsigned
integers, Date32 Gregorian dates, Float64, Boolean and FixedSizeList of
five non-null Float64s in pass class order. Only `?` fields are nullable.
Sort by the indicated keys with no duplicates, no padding and no omitted
dry dates. File names are relative to the generation's interchange directory.

- The daily hill projection uses kind 0, 1 or 2. Use stored daily
  surface, lateral and tile volumes. Sum the 144 rows by class and sum
  classes for sediment. Keep the exact recharge bits. Exclude withdrawals.
- Record all water volumes in m³, areas in m², rates in m³/s and masses in kg.
  The reach ledger distinguishes gross intake, soil return, bottom debit,
  spring and spill. The opening spill is admitted once. The gauge records
  the sum of reach deep transfers. Residuals are opening plus inputs less
  outputs and closing stocks using the [accounting equations](../../../requirements/groundwater.md#5-accounting-and-consumer-contracts).
  The gauge identity is routed plus regional gain less gauge volume. The
  basin includes soil, routing, pending water and all groundwater stocks.
- Publish 144 gauge intervals daily, starting at seconds 0 through 85800.
  Use terminal MC4 volumes and the uniform regional gain. Assign the
  floating-point remainder to the final interval. Add the uniform rate on
  the native routed peak support. Preserve the routed peak. Compute mg/L
  as 1000 times total kg divided by total gauge m³ on each reporting support.
  At zero water use null and flag positive mass. The daily flag also
  preserves any flagged interval. Leave terminal exported class masses
  unchanged. Groundwater generated in a reach need not survive to the gauge.

## Generation, cache and restart

The CLI, role sidecars and installed extension advertise only proven roles.
Use the exact [profile object](../../../requirements/hbp-recharge.md#consumer-and-publication-contract)
in `hbp_write_profiles` or `hbp_read_profiles`. Require `recharge_schemas`
as a map of applicable names to the IDs in `ids.json`. The hill role
requires hill and projection, the watershed role requires watershed,
channel, ledger, gauge, interval and restart, and the extension requires
projection. WEPPpy checks all three roles before launch and owns receipt
and cache validation. Keep legacy version fields unchanged. No support
is advertised at GW2.

[Key vectors](keys.json) give the ordered values and expected hashes.
They include synthetic executable, input, projection and channel-state
digests to test encoding in isolation. For each record hash only the
`values` array in [field order](interfaces.json), compact UTF-8 JSON
without whitespace or final newline. Use ASCII identifiers, lowercase
hex SHA-256, unsigned decimal integers, arrays and ISO dates. Profile
order is major, minor, producer, day minor. Calendar order is name,
first date, last date. Encode each state volume in m³ as 16 lowercase
hex digits of its IEEE binary64 bits, most significant byte first.
Require finite, physically bounded values. Preserve exact bits.

1. The hill key binds schema identities, wire and registry digests, the
   actual writer binary, calendar and sorted `[hill_id,input_list]` pairs.
   Each input list is sorted by ASCII role, with one `[role,sha256]` for
   the original run file (`run`) and every resolved input. Use paths of
   TOML keys relative to `inputs` as roles, with dotted names for nested
   resources and zero-based decimal list indices. Hash file contents,
   including referenced dependencies. Exclude operational worker counts.
2. Publish `H.recharge.json` with exactly `hill` and `receipt` records
   in the vector format. The latter binds the hill key and one sorted
   `[hill_id,sha256]` list each for actual passes and projections. Validate
   the expected set and all associations before atomic publication. Reuse
   the parser's digest scan. Reject legacy `H.reporting.json` as authority.
3. The watershed key binds the receipt key, schema IDs, router binary
   and watershed input list, including both channel files, topology, slope,
   channel soil and all forcing. The receipt already covers pass bytes.
   A changed aquifer parameter invalidates routing and restart, while the
   accepted hill generation remains reusable.
4. Publish `groundwater.restart.json` with exactly `watershed` and
   `restart` records in the same format. Bind the full existing channel
   checkpoint by SHA-256, including its clock, stores, sediment and routing
   state. Check the next physical date against that clock, the requested
   continuation and the pass calendar. Store shallow and pending volumes
   in reach order plus one common volume. Reject partial, stale, reordered
   or mismatched state before mutating anything. Preserve the previous
   generation on every failure.

The conditional December 31 example starts with 100 m³ shallow and 3 m³
regional over 500 m². With 40 m³ of recharge and zero channel recharge it
closes at 120 m³ with 10.4837418036 m³ pending, 1.5 m³ of regional gain
and 3.4032516393 m³ remaining in the aquifer. Resume at **January 1,
2024**, physical index 365 from zero. Admit the pending volume once.
The example tests a boundary, independent of the preceding synthetic
weather history. GW4 must exercise uninterrupted and restored trajectories.

## Reservation check and verification

Searched tracked Rust, Python, Fortran, TOML, JSON, YAML and Markdown
for every literal in `ids.json`, the new layout, producer and encoding,
and references to HBP 3.0 or major 3. The only matching reservation was
this campaign's prior requirements document. WEPPpy's executable 1.3.0
and an openWEPP complexity score of 3.0 were unrelated. This checks
the following snapshots. Deployment and reader qualification remain open.

| Repository | Revisions searched |
|---|---|
| Forest-RS | `c66f63209b2c22daa1d4e794b5dd23d244e8953d` |
| WEPPpy | `ef5fa09bcb5f9050331274dc59f9f7b14ed88259`, `b969e9f33c9af194559f5228f43d592efad1ee9d` |
| wepppyo3 | `5e3540f684c8606f4140afcd72ed5a21df5ab85f`, `8e83eea091051caedfb6b0086d48fc987e27c0ff` |
| openWEPP | `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`, `6a5da664d206070706752e6764986eb5347bf91e` |
| Native Forest | `b03b7b644b81e961e775778fec672f6aa5e6e8e7` |

[verify.py](verify.py) reads the manifest without importing the author
or the production parser. It recomputes Castagnoli checksums independently,
checks lengths, dates, all 25 snapshots and decoded fluxes, and compares
the equivalent historical interval prefixes. [legacy.rs](legacy.rs)
exercises the pre-GW3 Rust parser plus the native channel inputs. All
48 file outcomes matched, including zero callbacks on rejection. Four
accepted histories yielded 2,924 real days. The oracle checked six
network expectations, the terminal debit, key vectors and year-end
example. The 42 input-contract library tests passed.

These are reference cases. The negative configuration, capability and
publication cases in `interfaces.json` are requirements for the owning
implementations. No deployed 3.0 reader or coupled simulation was tested.
Keep this standalone verification outside the release gate.

### Reproduction

From the repository root at the GW2 revision, run the standard-library
oracle alone or also compile the historical probe. Use the pre-GW3
checkout for that probe even after the reader changes.

```sh
d=docs/work-packages/20261228_groundwater/gw2
tmp=$(mktemp -d)
uv run --locked python -B "$d/verify.py"
cargo test --locked -p wepp-forest-input-contract --lib
cargo build --release --locked -p wepp-forest-input-contract
rustc --edition=2024 -L dependency=target/release/deps \
  --extern openwepp_input_contract=target/release/libwepp_forest_input_contract.rlib \
  "$d/legacy.rs" -o "$tmp/legacy"
uv run --locked python -B "$d/verify.py" "$tmp/legacy"
```

The [author](generate.py) and [manifest builder](freeze.py) use Python
3.12.3, zlib 1.3 at level 1 and google-crc32c 1.9.1. The following
rebuild reproduced every byte. Other compliant compressors can produce
different bytes. Compare decoded values for new producers and bind actual
file digests to each receipt.

```sh
uv run --no-project --with google-crc32c==1.9.1 python -B "$d/generate.py" "$tmp/fresh"
uv run --no-project --with google-crc32c==1.9.1 python -B "$d/freeze.py" "$tmp/fresh" > "$tmp/manifest.json"
cmp "$tmp/manifest.json" "$d/manifest.json"
diff -qr --exclude=index.json "$tmp/fresh" "$d/fixtures"
```
