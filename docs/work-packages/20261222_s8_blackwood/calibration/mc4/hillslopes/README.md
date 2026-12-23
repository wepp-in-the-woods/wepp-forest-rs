# Blackwood hillslope friction sensitivity, January 1997

The 601 calibrated S7 hillslopes discharged into the channel network with **nearly coincident crests**. Even sixteen times the wave resistance reduced the maximum combined ten-minute surface discharge by only 4.04%. The largest change was in timing and spread. The four-day center of mass moved 48 minutes later, and the shortest interval delivering half the surface water increased by two hours. These are hillslope deliveries before MC4.

| Total wave friction multiplier | 1 | 4 | 16 |
|---|---:|---:|---:|
| Jan 1 combined surface peak (m³/s) | 178.33 | 175.52 | 171.12 |
| Jan 1 peak bin end (model time) | 10:00 | 10:00 | 10:00 |
| Jan 2 combined surface peak (m³/s) | 158.73 | 156.08 | 153.23 |
| Jan 2 peak bin end (model time) | 03:00 | 04:00 | 05:00 |
| Jan 1–4 centroid (hours from midnight Jan 1) | 17.75 | 18.05 | 18.55 |
| Jan 1–4 half-volume span | 8 h 50 | 9 h 30 | 10 h 50 |
| Combined peak divided by sum of individual peaks | 0.9912 | 0.9909 | 0.9894 |
| Surface volume (m³) | 5,896,965 | 5,884,391 | 5,864,947 |
| Lateral volume (m³) | 948,077 | 952,262 | 959,691 |
| Baseflow (m³) | 4,207 | 4,207 | 4,207 |
| Total delivery (m³) | 6,849,249 | 6,840,860 | 6,828,845 |

The 16× run delivered 40,480 m³ less total water on Jan 1. An additional 31,429 m³ remained on the surface and in transit, and 9,051 m³ remained in soil. By the Jan 4 close the delivery difference was 20,404 m³ or 0.30%, consistent with the additional 3,752 m³ on the surface and in transit and 16,651 m³ in soil. Volumes round independently. Across the four days gross reinfiltration increased by 59,630 m³. It includes moving water entering the soil throughout the hillslope and is a subset of total entry, which increased by 31,749 m³.

## Experimental scope

The calibrated p120_t15 decks use 120% of original precipitation, a −1.5 °C rain/snow threshold and Kcb 0.95. The original 2 m mesh target, hourly soil updates, slope, roughness, infiltration, return flow, vegetation and sediment laws stay in place. At commit 260dc20c, src/event.rs lines 37–67 combine live vegetation, rill and interrill cover, random roughness and the ratio of rill width to spacing in total equivalent Darcy–Weisbach friction f. The scratch patch divides only the local coefficient passed to hourly::Timed::coupled by √m from the start of Jan 1 through Jan 4, 1997. At m = 1, 4 and 16 the wave receives 100%, 50% and 25% of α = √(8 × 9.807 × slope / f). Both flux q = α h^(3/2) and the celerity limit in src/continuous/wave.rs use this coefficient. There is no multiplier on the 1.11 skin term, rill-only shear, erosion, TCS metadata or MC4 routing. Surface return from the terminal OFE joins at its exit.

Weather inputs, precipitation, hourly melt rates, snow storage at day close, liquid and net supply remained identical in all three branches. Changed water residence feeds back into entry, mobile capture, return and redistribution. Effective soil conductivity and the unscaled hydraulic coefficient can diverge on later days as states evolve. Four-day wave excess increased 1.06% at 16×.

In a separate fixed-excess test, a saturated 200 m plane received 20 mm over 30 min without infiltration or depression storage. The one-minute peaks were 39.89, 25.46 and 12.73 mm/h, respectively. Half the pulse reached the outlet after 31, 42 and 66 minutes. This verifies that the isolated coefficient can alter wave propagation substantially under fixed supply.

## Evidence

* The compact reference folder contains event and daily totals, combined ten-minute surface rates, representative hills, maximum discrepancies, fixed-excess test output and per-hill CSV digests.
* The scratch model ran the original continuous history from 1980. It made three private process copies from the common start of Jan 1, 1997 and stopped each at the Jan 4 close. Linux /proc/self/task must show exactly one thread before each sequential fork. The parent waits for its child before proceeding. Each worker advances one copy at a time.
* All 2,404 unmodified HBP day records, including states and sediment, were identical byte-for-byte with the final calibrated archive. All 7,212 branch records decoded to exactly the published CSV values. Combined 1× ten-minute rates matched the earlier independent extraction. The largest independent hill-day water residual was 6.04 × 10⁻¹⁰ m³. All 9,015 production balance reports passed. No other log messages were recorded.
* The daily water residual uses net supply less soil ET, deep percolation, terminal lateral, all tile discharges, terminal surface delivery and changes in soil, retained water, mobile water and transfer storage. Groundwater is separate. Total PASS delivery sums surface, lateral, tile and baseflow. HBP fields include production f32 conversions and SI quantization. Each v000…v143 in the per-hill CSV represents surface m³ in a 600 s bin ending at 600…86400 model seconds. Centroids use bin midpoints.

## Manual replay

Use a fresh scratch directory on Linux with Python 3.11 or newer, NumPy, Cargo, git, tar, zstd and patch. The exact calibrated inputs and uncompressed control payloads are in the separate private archive friction-private-inputs.tar.zst. Keep the private archive outside the repository. The source repository must contain commit 260dc20c940a91834afe1c781706e31eb6d2cd16. No installed executable or checkout is modified.

Copy this directory to scratch as `friction`. From that directory run the following, substituting your repository path. The test and the full history are manual only.

```sh
repo=/home/workdir/wepp-forest-rs
p="$repo/.venv/bin/python"
tar --zstd -xf ../friction-private-inputs.tar.zst
"$p" -B preflight.py
bash build.sh "$repo"
"$p" -B run.py --workers 12 > run.log 2>&1
"$p" -B report.py > summary.log
"$p" -B brief.py > event.log
"$p" -B verify.py > verified.log
```

For a bounded check use `run.py --workers 2 98 386 195` and then `report.py` and `brief.py --sample`. The full command resumes accepted hills. The file `inputs.sha256` identifies every input. The control manifest records the original 46-year HBP hashes as provenance plus the day payload digests used for validation. A cross-platform or compiler difference can break exact parity. Preserve the first divergent hill and date in that case. The verification step compares the 1,803 output CSV digests exactly and numeric summaries at 1e−12 relative and absolute tolerance.
