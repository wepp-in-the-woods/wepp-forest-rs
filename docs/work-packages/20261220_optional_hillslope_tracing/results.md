# Trace-off performance and output comparison

The default avoids hillslope source routing. The measurements still show a small elapsed-time difference, so strict performance parity with optimized main was not demonstrated.

| Watershed | Main median | Daily writer only | New default | New vs main | New vs writer |
| --- | ---: | ---: | ---: | ---: | ---: |
| 46-year archive, hourly | 835.27 s | 839.75 s | 844.94 s | +1.16% | +0.62% |
| 1,000 hills, three years, hourly | 16.36 s | 16.40 s | 16.91 s | +3.36% | +3.11% |
| Same watershed, daily | 9.58 s | 9.69 s | 9.64 s | +0.63% | −0.52% |

On the 46-year archive, the candidate took 5.19, 8.25 and 10.19 seconds longer than the daily-writer-only build in the three paired rounds. Median CPU was 5,609.63 seconds versus 5,584.49 seconds (+0.45%). Median peak RSS was 1,183 MiB versus 1,229 MiB. Against optimized main, the median difference was 9.67 elapsed seconds and 1.05% CPU. The previous always-on trace measured an 86.8% elapsed penalty on this archive in a separate 16-worker campaign. The absolute times across those campaigns have different worker counts. [All 27 timing samples](timings.csv).

All 27 runs passed generated-file comparison, including all physical Parquet files and terminal diagnostics. Each writer-only and default run had the same complete interchange directory, including daily channel sediment and no annual hillslope trace file. The archive, daily and hourly outputs each matched their respective controls. [Readback outcomes](readback.txt).

## Methods

The archive is the 1,740-hillslope, 723-reach 1980–2025 extensional-deepness project, covering 12,147,846 channel-days. The nominal watershed has 1,000 hillslopes and 400 reaches over three years (438,000 channel-days). The nominal daily and hourly trials exercise separate implementations.

The main control is optimized routing commit `bdee4d2`. The writer control adds only the daily channel report. The candidate is the opt-in implementation at `2b3a4b4`. The [fixture identities and control build recipes](../20261219_watershed_sediment_outputs/methods.md) describe how to reproduce the binaries and inputs. The controls and candidate receive the same unmodified TOML, eight workers and a 1,024 MiB pass-memory budget. Each writes to a fresh local output directory on Forest.

The [benchmark](compare.py) runs the three executables concurrently on disjoint sets of eight physical cores (four per socket). Rotate all three builds through all three sets using `--rotation 0`, `1` and `2`. These runs share filesystem caches, memory bandwidth and host load. Lightweight verification ran during round one of the archive, and the short diagnostic pilots below overlapped part of round three. Each round compared all three executables concurrently. Compare against the writer control to isolate remaining tracing overhead and against main for the end-to-end cost including daily channel publication. The [readback](readback.py) compares every generated interchange file and terminal diagnostics. An absent annual file is part of this check.

    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 0
    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 1
    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 2
    python3 readback.py TRIAL_DIRECTORY

## Correctness and optimization checks

On the three-year nominal watershed, enabling tracing at 10 kg reproduced the previous release candidate byte for byte for all 17 interchange artifacts, including the annual report, and terminal diagnostics. This held for both daily and hourly routing. The connected storm also exercised exact tracing, a cutoff above all events, disabled tracing with a pollutant panel and single-worker routing. All 612 Rust tests passed (four ignored), and all 44 Python tests passed, including the default packaged run with 22 Parquet tables.

During the first archive comparisons, two trial builds tested possible residual costs on the one-year archived pilot. Selecting a transfer-recording specialization before the interval loop took 35.74 s median versus 35.17 s for the candidate, with CPU 122.92 versus 122.31 s. Moving empty transport slots out of the physical block took 33.75 versus 33.53 s, with CPU 121.16 versus 121.48 s. Each pilot used three CPU rotations and ran alongside the archive campaign. All pilot files and diagnostics matched. Neither trial improved median elapsed time, so the final release uses the original opt-in implementation. A fresh final build had the same SHA-256 as the timed candidate (`4ba79919a87bacedc1bd508fd3d1bb8b1f1d1a93f09b7a720be6adff4454d789`).

A third pilot moved daily-only attribution factors out of the common routed sediment result. On the nominal hourly deck, two sets of three rotations gave median elapsed times of 18.67 and 16.92 seconds versus 17.91 and 17.13 seconds for the retained implementation. It did not produce a consistent gain.
