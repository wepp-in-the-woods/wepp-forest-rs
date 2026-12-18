# Native continuous hillslope execution · revision 4

**Verified locally on native-execution, 18 December 2026.** [Runner interface, examples and retry](../../run-files/v1/batch.md) · [Reproduction](methods.md). Next action is review and qualification inside the intended worker environment. Keep runner integration, queue changes, derived reports, TotalWatSed3, packaging and deployment separate.

The fetched remote HEAD was main at the reviewed PR 17 merge, including 0677c6a and a3ba5a7. The original checkout and other worktrees were left alone. The comparison uses the merged CLI and WQ v2. Planning basis was WEPPpy 8e219dd16cacfe284026b2d828b03a29dce4755c, R7 and R11, live batch progress and the readiness probes. No WEPPpy or Fortran changes.

| Linux x86-64 | Parent saved before edits | Candidate |
| --- | --- | --- |
| Git | 8c0b4a398dea1ea19add5a02f408e53e3ebe7803 | a5b869af6182597dd9acf28d12c82142a33354ae |
| src tree | 08e0a06bcb50e4ea5b43232484ceb0bd429e3025 | 069bf5d2b8c01c620123140654ec9bdbee549732 |
| Release SHA-256 | 538efd7fb109f87bccc2360c60d10187d4ab38573ac6a8f79a02730c6c856c12 | c4e2bdf55f45170e0767a150b71696b531aa99e0049c7656851128cb6a4b871f |

## Execution and guarantees

- The parent collected controls with the first error, then built one WQ report, ran each ID serially and propagated any error from simulation, table closing or publication. The [baseline](baseline.py) gave exit 1, zero stdout bytes, only missing1.cli on stderr and empty output. Hill 3 failed alone. The pair 2 and 4 succeeded silently. Both revisions retained hill 1's budget on a later missing absent.chm and published nothing. The candidate's four-hill control reported both missing climates, attempted four and succeeded on two.
- The new [batch driver](../../../src/continuous/parquet/batch.rs) reads controls once for execution. It can recover an ID from syntactically valid rejected TOML for diagnostics only. It reserves inputs, passes and CSV destinations including canonical parent aliases and the implicit budget. Create-new semantics still apply. A single invalid selection can no longer short-circuit independent simulations. Immutable WQ projection and selection data are shared. Coverage, model state, pass encoder, diagnostics and observations belong to each job.
- The watershed uses a dedicated Rayon pool. Here scoped OS threads take the next sorted job under a mutex. This keeps the head job runnable when later writers block, including at one worker. The worker with the next ticket drains its buffer directly into the original combined tables. Successful and failed jobs retire in order. There is no extra consolidation thread, per-hill staging tree or unbounded result queue. One deliberate cost is idle capacity behind a slow early ID.
- Per worker allow one active forcing history and pass encoder, one 16 MiB stack reservation and at most 16,384 buffered typed observations across all tables. WQ row width depends on the requested union. At most one pass and four CSV output handles per worker plus the shared seven or eight table writers. Arrow still batches 4,096 rows with up to 16,384 per row group. Control metadata, failure records and publication names scale with the selection. The progress sink serializes one flushed line at a time. No additional scratch copies beyond staged products. Hard links share data blocks.
- Hill failures withhold the entire staged dataset. A shared failure stops scheduling and wakes or releases waiting writers. The process cannot guarantee a complete stream after a broken pipe or abrupt termination. The command assumes stable inputs, exclusive ownership during publication and ordinary files. It does not provide an interprocess lock, atomic multi-file commit or recovery from hostile filesystem mutation. Open system calls can delay cancellation.

## Acceptance evidence

Formatting, 19 focused CLI and Parquet tests, 582 workspace tests with four ignored, locked release build and capability checks passed. The same candidate binary hash was verified after rebuilding. The Python gate and a pre-existing cache issue are covered in [methods](methods.md#verification). The two manual 240-control campaigns stayed out of all runs.

**Scientific equivalence.** [Paired comparison](compare.py) read every Parquet field, metadata, ordered row and null mask using PyArrow 16.1.0. Parent, default, one, two and two shuffled four-worker runs matched byte for byte, including diagnostics, HBP and manifests. Grand Lake added 13 watershed tables to the original seven and preserved all hillslope files. The mixed 30-year Pullman, three-year two-pesticide, three-OFE detail, daily and chemistry-off batch yielded 35,066 WQ, 15,339 pass and 19,723 water rows. Hill 8 omitted its pass. [Decoded HBP](passes.rs) matched across runs including daily 2.0, hourly 2.2 and their padded calendars. The 22 revision 3 histories matched their input inventory and all 48 CSVs, aggregate SHA-256 d611b3c3ac46557d9d8bdfff4aaed5fd9c1decf42772be52f3fbb2e6dc3af94f. Independent revision 3 checks included carbon, surface, layer and budget files. P11 vertical N on 2000-01-03 gave 0.010099309899604576 kg/ha versus 0.010099309899604577 by independent summation, the same rounding difference as [revision 3](../20261218_water_quality/package.md). Parent and candidate daily and full-period differences were zero. Simple phosphorus stayed separate.

**Blackwood.** Cold-start 1980–86, 625 controls, 2,557 real days per hill. Original soil, snow, groundwater, management and channel geometry retained. All requested passes, manifest and seven tables were byte-identical in all four runs. Independent readback counted 1,598,125 rows apiece for pass, peak, soil and water, 38,284 events, 140,809 elements and 3,125 loss rows. The hourly decoder validated IDs, event volumes and timing. Its CSV SHA-256 was 833fec7fa2f64c930a30ca28f79cb11e93a9908bba98d462a4a7598ebf0a234a for parent and eight workers. Downstream routing of 325 reaches at six workers took 263.89 and 259.49 s respectively. All four reports and stderr matched.

Intel Xeon E5-2697 v2 at 2.70 GHz, 48 logical CPUs available, local ext4, Cargo 1.92.0. Single wall measurements on a shared host. Candidate progress enabled. Staged and final payload 406,930,625 bytes each, one physical copy.

| Workers | Seconds | Hills/s | Peak RSS KiB | Messages | Stream bytes | First validation ms | Largest same-hill day update gap ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Parent serial | 87.29 | 7.16 | 65,868 | 0 | 0 | — | — |
| 1 | 96.99 | 6.44 | 69,208 | 16,300 | 852,198 | 2.96 | 27.04 |
| 8 | 16.11 | 38.79 | 191,384 | 16,651 | 864,427 | 3.06 | 47.18 |
| 16 | 11.01 | 56.76 | 272,192 | 16,819 | 870,271 | 3.13 | 40.64 |

The one-worker trial was slower than the parent. Progress cost was measured separately. [Alternating runs](bench.py) used four allocated workers, three trials per setting with inherited Rayon and OMP counts of 64. At most four jobs were active. Multiple IDs advanced days before the first terminal. Pullman alone reported day 128 while alive. RSS below is the maximum among these lightweight consumer trials. Avoid using the PyArrow comparison process as a memory benchmark since Linux child high-water marks can include the pre-exec interpreter.

| History | Median quiet / progress s | Delta | Peak KiB | Staged bytes | Independent CSV bytes | Progress lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pullman alone | 2.414 / 2.418 | +0.15% | 38,136 | 3,185,183 | 22,138,285 | 110 |
| Mixed, slow ID 1 | 2.851 / 2.856 | +0.16% | 55,284 | 4,784,289 | 50,130,299 | 173 |
| Blackwood 32 | 1.280 / 1.305 | +1.89% | 106,272 | 20,651,624 | 0 | 850–852 |

[Consumer](consumer.py) timestamps increases per stage and hill. Across these three progress trials per workload and the full Blackwood hill runs, maximum successive update gaps in ms were 5.25 validation, 88.33 simulation, 746.98 consolidation, 0.42 pass writes, 10.04 table closing and 1.65 publication. Counters with only one event have no successive gap. These include computation between updates and exclude time to the first event. The injected slow writer increased the simulation gap to 2,761 ms and closing gap to 302 ms. These observations are unsuitable as stall deadlines.

**Recovery.** [Linux subprocess matrix](recovery.py) passed at one and four workers. Eight shuffled selections produced six failures ordered 1, 3, 5, 6, then two unknowns in argument order. These covered two missing climates, a day 201 sprinkler overflow after day 128, invalid WQ selection, malformed TOML and unreadable path. Hills 2 and 4 completed. Duplicate IDs, symlinked diagnostic aliases and conflicts with physical, chemical, missing input, pass or interchange paths failed safely. A missing chemical file left the earlier implicit ledger. An unauthorized repeat could not overwrite it. Restoring the transient input and explicitly retiring only the two generated ledgers allowed same-layout retry with identical prepared inputs and both passes.

[Scratch-only faults](fault.c) delayed H1's pass by 400 ms while peers progressed and waited. Local ENOSPC on H2 allowed H4 to complete. Shared ENOSPC on WQ Parquet released three waiting producers. Slowing each WQ write by 75 ms still completed. SIGTERM after a live day advance left four of five unattempted with one worker and one with four workers. SIGKILL just after the first hard link left a partial pass set and staging directory. Restart detected the residue. A compatible-directory collision after several links preserved the manifest, unrelated file and collision bytes. A broken sink after rename rolled back even the fresh directory. Stale optional products were rejected. A 4 KiB pipe with 40 valid controls resumed after slow reading, and closure or cancellation with a full pipe returned nonzero. Consumers must reject missing or inconsistent summaries.

**Worker qualification still needed.** Local ARG_MAX was 2,097,152. The executable received 50,000 short control names and rejected a deliberate final invalid option before reading them. Linux refused 100,000 with E2BIG. Recheck real paths, inherited environment, file limits, filesystem links, signal handling and CPU allocation inside the eventual worker. Windows, macOS, containers, queue deadlines and NoDb cleanup were outside this Linux experiment.
