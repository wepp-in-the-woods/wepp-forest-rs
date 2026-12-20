# Integrated pass reader checks

**Forest · 19 December 2026 · optimization branch**

The [nominal target](../../requirements/hbp-read-ahead.md#admission-before-routing)
covers the stored batch and its largest decoded year. The watershed command
validates the whole history first. It releases each decoded year before
building the next one on the routing pool. No separate decoder pool,
background queue or pass scratch file is involved.

## Connected watershed runs

On the [three-year deck](annual-scan.md) with 1,000 hills and 400 channels,
all 14 Parquet files, the manifest and 327,678 bytes of stderr matched the
[control hashes](nominal.sha256) at each setting.

| Workers | Pass target | Result |
| ---: | --- | --- |
| 1 | 512 MiB before the thread option | 16 matches |
| 8 | Omitted | 16 matches |
| 8 | 1,024 MiB after the thread option | 16 matches |

A Linux file trace of the one-worker run covered open, openat, creat and
memfd_create across threads. There were 2,000 HBP opens, one validation
and one three-year read per hill. All 15 writable opens belonged to the
staged reports and manifest. No anonymous pass files appeared.

## Full 46-year NFS replay

The initial integrated release ran `extensional-deepness` from the
original NFS inputs to a fresh NFS destination with 16 workers and
the default 1,024 MiB. It finished in **498.49 s** with 1,234,140 KiB
peak RSS and 1,236% CPU. The [13 Parquet files and manifest](../20261219_extensional_routing/full-archive.sha256)
matched the saved hashes. All 716,694 bytes of stderr matched the
[control digest](prompts/active/implementation.md#concrete-steps-and-acceptance).

The earlier [routing control](../20261219_extensional_routing/package.md#full-46-year-result)
took 522.35 s and peaked at 1,678,292 KiB. Other workloads ran concurrently
during this replay. These individual measurements establish output parity
and a sub-ten-minute run. Paired trials are still needed to attribute the
timing difference to the reader.

## Large reader trials

| Deck | Refused target | Limiting year | Suggested MiB | Tested MiB | Peak reader RSS, KiB | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [24,218 hills](local-replay.md) | 1,024 | 2002 | 3,394 | 4,096 | 4,129,708 | 199.46 |
| [50,000 hills](scale.csv) | 512 | 3 | 3,238 | 3,238 | 3,402,512 | 84.64 |

The release CLI rejected both decks before report creation. The local
case left a pre-existing sentinel alone. The synthetic case left the
requested destination absent. The [study estimates](admission.md) used a
provisional worker allowance and index sizes. The integrated estimates
exclude both. At exact fit the synthetic reader used about 85 MiB more
RSS than its target. Leave extra room for routing and reports as well.

For each retry a temporary release-mode driver used the production
`Network::open` and `PassStore::open` with eight workers. It called
`start_day` once per calendar date and counted `inflow` views with
intervals across every hill. Timings include validation and replay.
Both measurements used local private inputs on a shared development host.

- All 88,444,136 hill-days in 2001–2010 produced 629,306 interval events.
  Each yearly count and daily maximum matched the [inventory](local-annual.csv).
- All 54,750,000 hill-days in the three-year synthetic deck produced
  zero events in years one and two and 150,000 in year three. The daily
  maximum was 50,000.

These trials exercise the reader. The later [connected trials](routed-trials.md)
cover channel routing, process memory and output comparisons on both networks.

## Build and regression evidence

Release SHA-256 for the initial integrated CLI used with the default and
512 MiB on the nominal deck, the local refusal and the NFS replay was
`4acd1f1f065fd8ae17d4c728a94b0dd5e8111d823401bbcb15fa5e1bdcc5bc75`.
After simplifying calendar iteration and option parsing, the rebuilt CLI
used for explicit 1,024 MiB and the synthetic refusal was
`183a932dd887d6b0119a2a406f77efac51a12d63f0dbb220cf9605446f568afc`.
The [probe launcher](probe.sh) uses the reference packer from `1eb036e`
to keep the earlier manual studies reproducible.

Workspace tests passed 607 with four ignored. All 44 Python tests passed.
The short-storm diagnostic compiled with its 600-second configuration.
Workspace Clippy with warnings denied remains blocked by existing diagnostics.
Comparing file and warning text with a clean build of `1eb036e` showed
1,009 warnings versus 1,011 previously, with no new warnings.
