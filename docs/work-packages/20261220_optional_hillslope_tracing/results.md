# Trace-off performance and output comparison

The archive is the 1,740-hillslope, 723-reach 1980–2025 extensional-deepness project, covering 12,147,846 channel-days. The nominal watershed has 1,000 hillslopes and 400 reaches over three years (438,000 channel-days). The nominal daily and hourly trials exercise separate implementations.

The main control is optimized routing commit `bdee4d2`. The writer control adds only the daily channel report. The candidate is the opt-in implementation at `2b3a4b4`. The [fixture identities and control build recipes](../20261219_watershed_sediment_outputs/methods.md) describe how to reproduce the binaries and inputs. The controls and candidate receive the same unmodified TOML, eight workers and a 1,024 MiB pass-memory budget. Each writes to a fresh local output directory on Forest.

The [benchmark](compare.py) runs the three executables concurrently on disjoint sets of eight physical cores (four per socket). Rotate all three builds through all three sets using `--rotation 0`, `1` and `2`. These runs share filesystem caches, memory bandwidth and host load. Compare against the writer control to isolate remaining tracing overhead and against main for the end-to-end cost including daily channel publication. The [readback](readback.py) compares every generated interchange file and terminal diagnostics. An absent annual file is part of this check.

    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 0
    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 1
    python3 compare.py DECK TRIAL_DIRECTORY MAIN_BINARY WRITER_BINARY CANDIDATE --rotation 2
    python3 readback.py TRIAL_DIRECTORY
