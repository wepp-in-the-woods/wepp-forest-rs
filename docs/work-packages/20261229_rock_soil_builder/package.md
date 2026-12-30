# RS · National rock and mineral soil builder

**30 December 2026 · RS5 verified · Continental producer deployed in private R11 qualification**

[Campaign board](../../../ROADMAP.md) · [Rock outcrop campaign](../20261229_rock_outcrop/package.md) · [Cedar decision](../20261229_rock_outcrop/r5/README.md) · [National coverage explorer](rs0/coverage.html) · [RS0 evidence](rs0/README.md) · [Planning counts](scope.csv) · [SQL](scope.sql)

## Goal

**Every continental US project must be able to build soils.** The [30 December operator decision](conus.md) supersedes the earlier review holds for missing information in the next producer. Preserve honest uncertainty, with no minimum quality requirement where observations are scarce. Represent every top-horizon rock or exposed-rubble signal. Verify usable model inputs across CONUS and keep reporting the full national inventory separately.

Use the same native builder for a project and for the national exercise. Keep one survey record per component, one derivation per distinct profile and a separate record of how each OFE combines those materials. The national run should expose errors before a project encounters them. A watershed job should only need its own keys and any identified donors.

**RS0 finding** — All 331,762 map units reconcile to the source. Of 38,391 components whose names start with Rock outcrop, 24,934 have no horizon rows. Only 9,645 have both a surface R horizon and a surface lithic restriction. The [national inventory](rs0/README.md) includes cases where a map unit contains all three signals but they belong to different components. Keep COKEY through every join.

**RS1 finding** — [Interactive fallback study](rs1/study.html) · [Decisions and replay](rs1/README.md). Across 60,194 matched transfers, local same-series profiles recovered plant-available water with 22.1 mm mean absolute error, compared with 31.3 mm outside the survey and 67.9 mm for one national profile. Of 49,547 map units containing a positive identified soil share without horizons, 4,311 lack a complete in-unit candidate. Potential donor counts are an upper bound on coverage. A profile does not authorize converting the rest of a mixture to soil.

**RS2–RS4 results** — [National explorer](rs4/national.html) · [Results and methods](rs4/README.md) · [R7 verification](../20261229_rock_outcrop/r7/README.md). Of 331,762 units, 112,992 are candidates and 218,770 require review. Only three components used the last-resort national substitute. All three remain under review.

**Representative soil decision, 29 December 2026.** Keep the largest eligible mineral component. Preserve selected and excluded identifiers, reported shares and exclusion reasons in the [soil build artifacts](../20261229_rock_outcrop/r7/README.md#audit-a-staged-soil). An excluded component's relative size does not require review.

**[R10a–R10b results](r10ab/README.md)** — Forest read 324,031 CONUS units and all 331,762 national units. Read the [61829 example](r10ab/61829.json) alongside the [unchanged R10 hold](../20261229_rock_outcrop/r10/README.md). The provisional half-rubble assumption remains unvalidated.

**[RS5 regional results](rs5/regional.html)** · [Evidence and limitations](rs5/README.md) · [Replay](rs5/methods.md). All 1,465 regional soil files loaded, and all nine R10 reference jobs reproduced. At fixed runoff, rock protection reduced delivery on six shallow California hills selected for higher archived delivery. Four still delivered less and two more after including the runoff response. Hillslope measurements are unavailable.

**[R11 deployment](../20261229_rock_outcrop/r11/README.md)** connected the verified continental policy to the isolated paired job. The worker accepts mixed API batches, keeps source evidence, distinguishes unmapped area from missing survey responses and retains the R10 inventory for recovery.

**Next action** — Review the restored qualification stack before the [Cedar comparison](../20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify).

## Why a national build

The local [October 2026 SSURGO source](https://github.com/rogerlew/soil-data-access/blob/900a13abced8ad1193a88aca4694f848286a2b94/docs/nationwide-recovery-plan.md) holds 331,762 map units and 1,204,944 components. A read-only planning query found the following mutually exclusive groups.

| Representative component percentages | Map units | Component rows | Units with a Rock outcrop label | Units with a Rubble land label |
| --- | ---: | ---: | ---: | ---: |
| All present, sum to 100 | 283,263 | 1,107,766 | 35,559 | 3,780 |
| All present, sum below 100 | 45,876 | 84,872 | 2,638 | 284 |
| At least one missing | 2,623 | 12,306 | 82 | 10 |
| Total | 331,762 | 1,204,944 | 38,279 | 4,074 |

These are key counts. Labels overlap and include zero-share components. The earlier Aschoff screen used SQL sums, which skip nulls. Its 285,340 units summing to 100 included 2,077 with missing shares. Requiring every share reduces the positive-outcrop count from 35,178 to 35,152. Of these, eight also have positive Aschoff. Of the 1,111 units with 50% to less than 100% outcrop, only Cedar 61829 includes Aschoff. Keep this distinction in coverage reports. Percent sums alone cannot establish completeness.

In [Cedar 61829](../20261229_rock_outcrop/r0/results/components.csv), 55% is outcrop, 30% rubble and 15% named soils. The Aschoff component accounts for 4%. Borrowing an entire profile from 61825 changed modeled hill supply by [11.90 t/year](../20261229_rock_outcrop/r5/README.md). The donor and recipient Aschoff mineral horizons agree on several attributes but differ in depth reference, data completeness and upper mineral CEC. Use that pair to test field-level completion. Keep the wholesale proxy as an experimental control. Blackwood 1652136 has 90% outcrop, 2% rubble and four different 2% soil components. It tests how selection handles a tie without importing an Oregon soil into California.

### Reproduce the planning counts

Run from the Forest-RS repository root. The local `data/national/import-prepared.json` manifest records SSURGO release `2026-10-01` with SHA-256 `b971fea0a1a40cad85a28b24b33eaeef1a850723cb993a2260a7f37548df11a2`. RS0 verified both [source hashes](rs0/source.sha256) and recorded the available [import provenance](rs0/README.md#source-and-replay).

```sh
set -eo pipefail
P=docs/work-packages/20261229_rock_soil_builder
S=/workdir/soil-data-access/data/national
DB="$S/extracted/All_SSURGO_10_01_2026.gpkg"
sqlite3 -readonly -header -csv "$DB" < "$P/scope.sql" | tr -d '\r' | diff -u "$P/scope.csv" -
```

The [query](scope.sql) starts from the map-unit table. It uses name prefixes only to find candidates for investigation. It does not inspect contact evidence, classify materials or assert how many soils can be built.

## Sequence and review gates

| Stage | Work | Evidence required to advance |
| --- | --- | --- |
| RS0 · [Complete](rs0/README.md) | Scan all components, horizons, restrictions, fragments and textures, including minor components and unranked records. Match each to its survey area and map unit. | Reconcile the release totals, duplicate and orphan keys, incomplete percentages, source units, nulls and contradictions. Publish a coverage explorer, stable test keys and input hashes. |
| RS1 · [Complete](rs1/README.md) | Exercise the classification and missing-property rules below on raw records. Test donors against deliberately withheld known values. Compare the existing builder and R5 controls. | Show coverage gained and errors by method, material, region and missing field. Review uncertain mixtures, tie handling, zero soil, measured zero conductivity and unsupported cases. **Stop for scientific and R6 contract review.** |
| RS2 · [Service verified](../20261229_rock_outcrop/r7/README.md) | Revise the soil-data-access import, capability advertisement and bounded read API. Freeze shared source and consumer fixtures first. | Compare the new responses with direct GeoPackage rows for every required field and cardinality. Keep the existing profile and clients working. Record version, release and cache invalidation behavior. |
| RS3 · [Native builder verified](../20261229_rock_outcrop/r7/README.md) | Implement the approved rules in wepppyo3 and connect WEPPpy through the new profile. Start with ordinary soils, Cedar and Blackwood, then each distinct failure class found in RS0. | Direct and API inputs produce the same canonical decisions, profiles and reasons. Run one-key, batch and reordered builds. Verify native Rosetta use and preserve existing unaffected soil behavior. |
| RS4 · [Exception review](rs4/README.md) | Run the release builder on every national key in bounded, resumable partitions. Resolve or explain every failure class. Rebuild the complete catalog after rule changes. | One terminal status per source key. Reconcile profile hashes, material shares, restrictions, provenance and unsupported reasons across all partitions. Publish national results and independently replay a stratified sample through the API. **Review exceptions before integration.** |
| [R10a–R10b · Offline coverage complete](r10ab/README.md) | Classify all surface signals and complete every remaining data gap with an explicit, versioned decision. | Stage valid inputs for the entire CONUS footprint. Separate area and key counts. Retain low-confidence cases in the audit. |
| RS5 · [Verified in isolation](rs5/README.md) | Exercise regional profiles through R7–R10 with the Forest-RS reader, Disturbed specialization and NoDb. | [Compatibility and handoff](rs5/README.md#compatibility-and-handoff) cover the catalog, manual edits, exports, restart and remaining release work. |

RS2 and RS3 share R6 fixtures and can proceed in parallel. RS4 needs the native builder. The direct-file build can proceed while API parity is being established. Require both paths for the RS4 handoff. Keep the climate work independent. Do not reopen the R4d timing study.

## Material decisions to test in RS1

1. **Preserve raw evidence.** Keep release, survey area, MUKEY, COKEY, CHKEY and restriction identities, representative and available range values, measurement units and original missingness. Preserve overlapping and repeated records until resolved. Keep survey depth in cm and conductivity in µm/s at the source. Convert once to mm and mm/h at the agreed boundary. Record whether retention is gravimetric or volumetric and whether rock volume is already included.
2. **Classify before estimation.** Examine restriction kind and depth, horizon designation, component kind, name and supporting evidence. Distinguish exposed consolidated rock, soil above contact, weathered or fractured substrate, loose rubble or talus, coarse fragments within mineral soil, organic soil, water, urban and other miscellaneous areas. Record disagreement and uncertainty. A missing horizon, missing conductivity or a name match alone cannot prove exposure.
3. **Honor contacts.** A confirmed surface lithic contact has zero mineral thickness. A confirmed buried contact limits mineral depth, including partial final layers. Test contacts inside a horizon and at layer boundaries. No artificial bottom layer, minimum depth or rounding may restore material across a contact. Retain the internal 200 mm break where applicable. Keep hydraulic limitation in genuine soil separate from geological depth and possible rock transmission. Preserve measured zero. Do not turn an unknown rock conductivity into an unrestricted base by default.
4. **Resolve the mineral component locally.** Rank usable soil-bearing components by representative share within the unit. Test ties and alternate plausible components. Require a documented deterministic selection rule, with explicit unresolved outcomes for materially ambiguous choices. Preserve valid recipient properties and contact geometry. Test same-series completion within the survey area against local pedotransfer for missing properties. Use measured density for Rosetta H3 and texture for H2 where supported. Never send confirmed rock or unidentified rubble through a mineral-soil estimator.
5. **Keep mixtures explicit.** Carry separate mineral, exposed rock, rubble, other and unresolved shares, including unknown percentages. Distinguish zero from unknown. Investigate low sums, missing shares, nonrepresentative inclusions and source conventions before approving any allocation. Never divide known shares by their sum to fill a gap silently. Track within-soil fragments separately from footprint area. No universal Aschoff substitute. A regional analogue needs evidence, attribution and an approved domain of use.
6. **Compose OFEs from the footprint.** Multiply each map unit's component shares by its share of the OFE footprint before summing across units. Preserve unresolved pixels and original map support. A leading unit may select a representative mineral profile but cannot supply every pixel's exposure. Retain vegetation and management, and keep existing routing domains. Compare separate rubble accounting against any proposed simplification before deciding how rubble participates in storage or transfer. Do not introduce a tunable runoff option.

For donor tests, mask measured fields individually and in realistic missing combinations. Exclude the recipient and duplicate records of the same profile from donor candidates. Hold out whole survey areas for regional transfer tests. Report signed error, absolute error and tails in depth, conductivity, field capacity, wilting point, pore storage, plant-available water and erodibility. Compare like-for-like records and publish abstentions. A successful lookup is not evidence of physical accuracy.

## Revised data service contract

Use the [soil-data-access checkout](https://github.com/rogerlew/soil-data-access/tree/900a13abced8ad1193a88aca4694f848286a2b94) at `/workdir/soil-data-access`. Its [current catalog](https://github.com/rogerlew/soil-data-access/blob/900a13abced8ad1193a88aca4694f848286a2b94/contracts/runtime-query-catalog.json) supports five fixed query families. For example, the restriction response contains only COKEY and kind. The existing component response lacks component kind and major status. A client cannot reconstruct missing depths or child identities from this projection.

**R6 [service contract](../20261229_rock_outcrop/r6/soil.md#service-contract).** The [v1 metadata schema](https://github.com/rogerlew/soil-data-access/blob/900a13abced8ad1193a88aca4694f848286a2b94/contracts/metadata.schema.json) rejects additional fields. Keep `GET /v1/metadata`, `POST /Tabular/post.rest` and the `wepppy-json-v1` query shapes unchanged. Advertise survey capabilities and batch limits through `GET /v2/metadata`. Use a typed `POST /v2/survey` request with dataset, immutable release and a bounded MUKEY list. Return survey evidence independent of Forest-RS choices. A client requiring this evidence must report an unavailable capability if only v1 is offered.

Freeze the endpoint names, schemas, fixtures and error semantics in soil-data-access before implementation. Audit the importer and database columns first. Where the old projection discarded fields, stage a new immutable import from the original release. Check `component.compkind`, `component.majcompflag`, `corestrictions.reskind` and `corestrictions.resdept_r` explicitly. Test one component with multiple restrictions, horizons and fragment rows to catch joins that duplicate component percentages.

| Payload | Minimum evidence |
| --- | --- |
| Release and coverage | Profile revision, dataset, source digest, release ID, survey-area identity, requested and missing keys, completeness by child table |
| Map units and components | Stable identifiers, unit symbol and name, component name and kind, major flag, percentage ranges, phases, hydrologic group, drainage and existing derivation fields |
| Horizons | Original horizon identity and designation, depths, thickness, conductivity, texture, density, carbon or organic matter with basis, water retention, fragment evidence and units |
| Children | All restrictions with identity, kind, hardness and depth ranges, separate fragment and texture rows with source identity and representative flags where available |
| Donor lookup | When approved, index the release by survey, series and eligible profile identity. Return or reference the same ordered candidates independent of which other keys the caller happened to request. Preserve the actual donor IDs and evidence. |

Pin a consistent release for every batch. Reject drift, incomplete responses and unsupported profiles explicitly. Distinguish missing keys, empty child sets and null fields. Preserve exact identifiers, precision and row multiplicity. Support deterministic bounded retries or pagination without publishing partial profiles. Test oversized requests, interrupted batches, cold and warm caches and mixed client versions. Keep legacy STATSGO2 and SSURGO behavior covered. National builder coverage here applies to SSURGO only.

## Ownership and delivery

- **soil-data-access** owns source fidelity, import, release identity and API fixtures. Follow its local governance, independent reference and release gates. Use isolated import and test storage. Keep shared services unchanged during qualification.
- **wepppyo3** owns material classification, donor selection, native pedotransfer and deterministic base derivation. Start from the [Forest soil module](https://github.com/wepp-in-the-woods/wepppyo3/tree/9a3b669cb6fda8afb36c900f1d3eba4262f4236c/forest_soils). Reconcile actual release and capability identities at R6. Avoid a second scientific implementation in Python.
- **WEPPpy** owns acquisition, cache generation, raster weights, NoDb, `soils.parquet`, the soils database, treatment lookup and output staging. Cache by source, profile, builder and donor policy. Reacquire incomplete legacy entries. Verify fresh, resumed, forked and edited projects. Preserve the immutable base and mutate specialization only.
- **Forest-RS** owns [soil resolution](../../run-files/v1/soil.md), positive and empty receiving boundaries and physical accounting. Version the YAML contract where required. Keep existing readers and lossless V7778 exports for representable cases. Reject lossy conversion. No new HBP encoding is part of this work.

## Evidence and completion

Run bulk builds locally from partitioned data. Avoid per-key network calls and millions of tiny intermediate files. Keep full tables and generated profiles in scratch or approved artifact storage. Commit the scripts, manifests, compact summaries and portable tests. Report elapsed time, CPU, peak worker memory, throughput and artifact size as part of the build.

- Publish keyed tables for source inventory, component decisions, horizon provenance, profiles, map-unit outcomes and exceptions. Distinguish native builds, explicit donor use, supported non-soil boundaries, intentionally separate treatments, unresolved science and software failures. Report both component and unit counts. Area-weighted claims require independent spatial weights.
- Require zero silent drops, duplicate outputs, unexplained failures, invented bedrock soil or lost measured zeros. Each supported build must satisfy ordered depths, finite values, consistent retention and pore limits, correct fragment accounting and valid material shares. Show unchanged controls and explain each difference against the pinned producer. Preserve unresolved keys in the denominator.
- Include Cedar 61825, 61829, 61859 and 61718, Blackwood 1652136 and 464804, and both watersheds' full inventories. Add diverse independent regions and all rare failure classes. Test bare and forest cover, no exposure, partial and complete exposure, shallow contacts, multiple restrictions, mixed disturbed treatments, ties, missing evidence and existing water and urban paths.
- Generate an interactive national summary with filters by survey area, material, fallback and status. Link failures to representative source rows and decisions, with downloadable counts, uncertainty summaries and replay instructions. Publish the first failing key and field for each discrepancy. Have an independent check reconstruct expected source records directly from the GeoPackage.
- Use R6 to verify classification precedence, allowed donors, handling of incomplete shares and rubble, and the versioned API. Before deployment, require installed producer and reader identities, linked verification receipts and the parent campaign's rollback review.
