# Trace-off performance and output comparison

The archive is the 1,740-hillslope, 723-reach 1980–2025 extensional-deepness project, covering 12,147,846 channel-days. The nominal watershed has 1,000 hillslopes and 400 reaches over three years (438,000 channel-days). The nominal daily and hourly trials exercise separate implementations.

The main control is optimized routing commit `bdee4d2`. The writer control adds only the daily channel report. The candidate is the opt-in implementation at `2b3a4b4`. The [fixture identities and control build recipes](../20261219_watershed_sediment_outputs/methods.md) describe how to reproduce the binaries and inputs. The controls and candidate receive the same unmodified TOML, eight workers and a 1,024 MiB pass-memory budget. Each writes to a fresh local output directory on Forest.

The [benchmark](compare.py) runs the three executables concurrently on disjoint sets of eight physical cores (four per socket). Rotate all three builds through all three sets using `--rotation 0`, `1` and `2`. These runs share filesystem caches, memory bandwidth and host load. Compare against the writer control to isolate remaining tracing overhead and against main for the end-to-end cost including daily channel publication. The [readback](readback.py) compares every generated interchange file and terminal diagnostics. An absent annual file is part of this check.

    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 0
    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 1
    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 2
    python3 readback.py TRIAL_DIRECTORY

## Correctness and optimization checks

On the three-year nominal watershed, enabling tracing at 10 kg reproduced the previous release candidate byte for byte for all 17 interchange artifacts, including the annual report, and terminal diagnostics. This held for both daily and hourly routing. The connected storm also exercised exact tracing, a cutoff above all events, disabled tracing with a pollutant panel and single-worker routing. All 612 Rust tests passed (four ignored), and all 44 Python tests passed, including the default packaged run with 22 Parquet tables.

During the first archive comparisons, two trial builds tested possible residual costs on the one-year archived pilot. Selecting a transfer-recording specialization before the interval loop took 35.74 s median versus 35.17 s for the candidate, with CPU 122.92 versus 122.31 s. Moving empty transport slots out of the physical block took 33.75 versus 33.53 s, with CPU 121.16 versus 121.48 s. Each pilot used three CPU rotations and ran alongside the archive campaign. All pilot files and diagnostics matched. Neither trial improved median elapsed time, so the final release uses the original opt-in implementation. A fresh final build had the same SHA-256 as the timed candidate (`4ba79919a87bacedc1bd508fd3d1bb8b1f1d1a93f09b7a720be6adff4454d789`).
