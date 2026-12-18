# Channel routing comparisons

[Comparison index](README.md) · [Current CLI](../user-guide.md)

These results apply to the revisions identified below. Run commands from the repository root.

## M4 channel outlet replay

Run all four producer/consumer combinations on both three-year decks from a new destination.

```sh
python3 tools/replay_m4.py ../wepp-forest /tmp/wepp-m4-results
```

For an all-Rust run directly from the pinned input files in a Forest checkout, use

```sh
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/wepp-m4-rust-p23
```

Use `--case baseline` for P1/P2/P3. To run an already assembled deck, supply a directory containing the original `p1.run`, `p2.run`, `p3.run`, `pw0.run`, their named inputs and the five side files. For example, after assembling the P23 deck, run

```sh
python3 tools/run_m4.py /tmp/wepp-m4-results/sediment/runs /tmp/wepp-m4-rust
```

The command builds with Cargo, copies only the inputs into a new directory, simulates three hillslopes, and routes their passes. The individual commands are `wepp-forest-rs write-pass p3.run.toml > ../output/H3.hbp` and `wepp-forest-rs watershed pw0.run.toml NEW_OUTPUT_DIR`. The binary writes zlib blocks with 366 slots per year, schema 2.2 for standard hourly runs and 2.0 for daily runs. The router reads physical dates, orders the left, right and top hills by the structure file, and writes daily channel water balance, timestep discharge and `water_events.csv`. The CSV contains unrounded outlet volume, peak and sediment, plus inlet sediment and channel exchange. Water volumes are in m³, flow rates in m³/s and sediment masses in kg.

The watershed command defaults to Forest's point-sampled source reconstruction. Set `routing.source_sampling = "interval_average"` to select Forest's `mofapp=2` calculation. It integrates shaped hillslope runoff over each 600-second interval, splits at the peak, and clips the recession at the event end. The MC4 lateral update uses the resulting interval mean directly. This option can be combined with SRC3.

The watershed and pass-boundary commands recognize the hourly and SRC3 layouts from Forest and Rust automatically, including older Rust files. Use `inputs.pass_layout = "forest_sources"` for an unrecognized producer that writes SRC3. Use the standard layout for 2.0 files. Hourly events carry equivalent duration and positive deposition magnitude. SRC3 uses storm duration and signed deposition. Reporting requires a wepppyo3 build with commit `488137c` or later.

The reference directories are `baseline` and `sediment`. Each additional directory ends in the producer and consumer names. All eight runs produced 1,095 daily balances and 1,095 outlet events. Sums below use daily outflows rounded to the channel file's precision.

| Hillslope → watershed | P1/P2/P3 outflow (m³) | P23 in slot 3 outflow (m³) | P23 year 3/day 153 volume (m³) | Peak (m³/s) | Sediment (kg) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forest → Forest | 58,182.34 | 49,313.32 | 170.69 | 0.03587 | 1,102.57 |
| Rust → Forest | 58,182.33 | 49,313.30 | 170.69 | 0.03585 | 1,102.44 |
| Forest → Rust | 58,210.65 | 49,342.03 | 172.517 | 0.035985 | 1,102.573 |
| Rust → Rust | 58,210.65 | 49,342.05 | 172.516 | 0.035963 | 1,102.438 |

The peak upstream runon residual with Rust passes is 0.000344 m³ on baseline and 0.002631 m³ on P23. In the dated Forest watershed both pass producers give the same printed peak times and timestep keys.

### M5 channel freeze and thaw

The fallow channel uses format 7778 and `ksflag=1`. SOIL/INFPAR reads yesterday’s coarse-layer liquid and fine-layer ice before WINTER advances the current weather. The Rust column exchanges liquid between the water balance and fine cells, freezes from the surface, and thaws from the upper and lower fronts. FRSOIL weights fine-cell conductivities by thickness. INFPAR uses vertical conductivity through the upper two frozen-affected layers. WSHIRS/TRNLOS supplies the resulting loss to the 600 s router. The same column persists through both year transitions.

Run `python3 tools/replay_m4.py ../wepp-forest NEW_DIR` to rebuild both reference watersheds and test the freeze and thaw. Each Rust routing lane saves `frost.trace`. Set `frost = true` under `[outputs.trace]` in the watershed TOML for the same stderr records. INFPAR records contain year, Julian day, upper-layer frozen thickness and available frozen water (m), incoming and updated Ks (m/s), suction (m), and available liquid in the first two layers (m). END records give year, day and total profile ice (mm).

| P23 year 1 observation | Forest release | Rust with Forest passes |
| --- | ---: | ---: |
| Day 2 entering upper-layer frozen thickness (m) | 0.0143533833 | 0.0143533828 |
| Day 2 entering upper-layer frozen water (m) | 0.00270682015 | 0.00270682026 |
| Day 2 incoming Ks (m/s) | 5.96046235e-8 | 5.960435e-8 |
| Day 2 updated Ks, carried to day 3 (m/s) | 1.33399614e-9 | 1.333992e-9 |
| Ending profile ice on days 1, 2, 60, 61 (mm) | 4.15, 6.92, 28.38, 0.00 | 4.15, 6.92, 27.58, 0.00 |

The release values at INFPAR and TRNLOS came from debugger probes of the pinned executable. Both engines print 1,764.82 m³ outflow and 35.96 m³ storage on P23 day 1. On day 2 they print 1,797.38 m³ inflow, 2.48 m³ loss, 1,794.46 m³ outflow and 36.24 m³ storage. Discharge rises from 0.0207 m³/s at 1,800 s to 0.0208 at 2,400 s. Baseline day 2 has the same conductivity and loss, with 2,182.46 m³ outflow and 39.55 m³ storage.

### M5 channel recession

The Rust fallow channel advances DECOMP/COVCAL residue cover and calls the shared FRCFAC/RDAT friction calculation. On P23 year 1/day 28, the release probe reads 0.020 m current and initial roughness, approximately 0.00003366 rill and interrill cover, 0.15 m rill width and 1 m spacing. Both engines now compute `ealpha=0.38731882`. The earlier Rust path used bare-rill friction over the full surface and gave 1.18702.

The first recession event has 524.72 m³ inflow. The pinned gdb probe at QINF reads exponent 1.5, length 894 m, Ks 1.87596011e-12 m/s, wet duration 15,401.418 s and combined runoff depth 0.838477373 m. GRNA's 58 forcing points become 59 endpoints after ponding insertions. REID retains index 59 as the last wet endpoint. RDAT decrements its routing count to 58. WSHIRS then passes `f(57)` from 27,600–28,200 s, an interval with zero excess. The documented QINF operand is `f(nstemp-1)`, or `f(58)` from 28,200–28,800 s. GRNA computes these rates from consecutive cumulative infiltration depths **before** adjusting the final cumulative depth for depression storage. The sentinel `f(ntemp)=0` is outside the selected interval.

Rust already selected the final wet interval, but its terminal rate was 6.87e-11 m/s. In both old solvers, single-precision cancellation in the Green-Ampt residual distorted successive shallow depth increments. The first ponding insertion in Rust was at 1.094388 s versus 1.094398 s in Forest, with slightly different entering suction. At 3,600–4,200 s the release even calculated decreasing cumulative infiltration. Both corrected solvers evaluate the integrated equation in double precision before returning single-precision depths. The native and Rust rate tests bound the mean over each interval by the Green-Ampt capacities at its endpoints.

| P23 day 28, Forest passes | Terminal rate (m/s) | Loss (m³) | Outflow (m³) | Ending storage (m³) |
| --- | ---: | ---: | ---: | ---: |
| Dated Forest release | 1.24312251e-7 | 1.63 | 523.75 | 15.50 |
| Forest endpoint fix alone | 6.01479153e-12 | 0.00 | 525.35 | 15.52 |
| Validated Forest candidate | 4.33647077e-11 | 0.01 | 525.34 | 15.52 |
| Rust | 4.3364708e-11 | 0.01 | 525.34 | 15.52 |

Forest commit `d7bf5c801` fixes the WSHIRS index. Candidate `2219599fb303ab9989894899cf9b039b26dec07e` adds the precision fix and serves as the day-28 regression reference. The eight-run release comparison remains pinned to `b96bfced`. Supplying the candidate binary also runs four candidate simulations using the same pass files as each Rust routing lane. The Forest incident package contains the standalone rate test, native endpoint assertion, before/after evidence and candidate build commands under `docs/ablation/channel-qinf-endpoint`.

| Three-year comparison with Forest passes | P1/P2/P3 | P1/P2/P23 |
| --- | ---: | ---: |
| Dated release / corrected Forest outflow sum (m³) | 58,182.34 / 58,182.28 | 49,313.32 / 49,319.66 |
| Rust excess against release, before → after (m³) | 30.39 → 28.31 | 46.53 → 28.71 |
| Maximum daily loss / outflow / storage error against release (m³) | 5.54 / 5.32 / 0.28 | 6.18 / 5.90 / 0.44 |
| Missing / extra discharge keys against release, before → after | 2,717 / 5,148 → 2,002 / 5,148 | 1,144 / 4,290 → 1,144 / 4,576 |
| Missing / extra discharge keys against candidate | 2,002 / 5,148 | 858 / 4,862 |
| Dates with improved / worsened loss error against release | 86 / 36 | 72 / 24 |
| Dates with improved / worsened outflow error against release | 114 / 49 | 81 / 35 |
| Dates with improved / worsened storage error against release | 50 / 26 | 26 / 15 |

All comparisons cover 1,095 daily balances. Improved and worsened counts compare absolute errors at printed precision. On P23 year 1/day 201, loss moved from 1.88 to 3.97 m³ against the release’s 4.44 m³. On year 3/day 241 it moved from 1.38 to 2.85 m³ against 1.92 m³. Rust and the release now first print the same baseline maximum (0.0253 m³/s on year 1/day 2 at 3,000 s) and the same P23 maximum (0.0485 m³/s on year 3/day 164 at 3,000 s).

Against the corrected candidate, the first P23 printed outflow difference is 0.01 m³ on year 1/day 41. Day 61 is the first loss or outflow difference exceeding 0.05 m³. Rust has 1.47 m³ loss and 137.01 m³ outflow against 1.58 and 136.90 m³. Both columns thaw completely. TRNLOS receives 31,932 s in Rust versus 86,400 s in Forest, with matching suction to print precision. On year 3/day 243 both take TRNLOS with 86,400 s and 25.48 m³ runon. Rust’s suction is 0.00695678 m versus 0.000341444 m in the candidate. The old all-Rust loss of 10.87 m³ becomes 10.30 m³. Forest with its own passes gives 4.12 m³ in the dated release and 5.76 m³ in the candidate. These traces locate the discrepancies at the duration and soil-state inputs to transmission loss.

Commands used in this increment, from the Rust checkout. The `rec-before` replay was run at `7b96c21`. Each replay requires a fresh destination.

```sh
python3 -u tools/replay_m4.py ../wepp-forest /tmp/rec-before
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest /tmp/rec-p1
python3 tools/replay_continuous.py ../wepp-forest /tmp/rec-m2
python3 tools/replay_m3.py ../wepp-forest /tmp/rec-m3
python3 -u tools/replay_m4.py ../wepp-forest /tmp/rec-side-by-side --candidate-watershed /tmp/rec-fix-both
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/rec-p23
python3 tools/outlet_compare.py /tmp/rec-before /tmp/rec-side-by-side /tmp/rec-before >/tmp/rec-changes-release.csv
python3 tools/outlet_compare.py /tmp/rec-before /tmp/rec-side-by-side /tmp/rec-side-by-side/candidate/forest >/tmp/rec-changes-candidate.csv
```

The M4 replay saves QINF operands and TRNLOS inputs in each Rust lane’s `frost.trace`. For standalone diagnostics set `recession = true` under `[outputs.trace]`. The two CSVs list improved, worsened and unchanged dates for each quantity and reference. M1’s maximum interval error was 0.00001934 mm. M3’s P23 maximum daily runoff error against the dated hillslope was 0.0002438 mm.

**Supported channel.** The two decks use element 4, MC4, a 600 s timestep and Forest's default shape override. Water routing uses the parabolic Manning section, interval and exponential hillslope inflows, and carryover of interior discharge across grid changes. Sediment routing distributes the lateral load over ten segments and checks class transport capacity and critical shear. The pinned P23 probe found zero detachment or material deposition in those segments. On year 3/day 153 all five outlet classes exited through case IV. The M5 replays below cover bed detachment, widening and deposition.

### Channel transmission with matched hillslope passes

The control is Rust `214d757`. Both Rust runs and the candidate watershed consume the identical three daily HBP histories from `release/wepp_261207` at Forest `b96bfced`. The second Forest reference is `2219599f` on `fix/channel-qinf-endpoint`, built as `/tmp/rec-fix-both` (SHA-256 `a85d47a2274d64aaa8e57043862095bd16e5161476cc569017f335e9e01d44dc`).

| P23 year/day | Engine | Runon (m³) | Duration (s) | Suction (m) | Loss (m³) | Outflow (m³) | Storage (m³) |
|---|---|---:|---:|---:|---:|---:|---:|
| 1/61 | Rust before | 138.264 | 31,932 | 0.000341444 | 1.47 | 137.01 | 6.10 |
| 1/61 | Rust after | 138.264 | 86,400 | 0.000341444 | 1.57 | 136.91 | 6.10 |
| 1/61 | Forest candidate | 138.264 | 86,400 | 0.000341444 | 1.58 | 136.90 | 6.10 |
| 1/61 | Forest release | 138.264 | | | 1.58 | 136.90 | 6.10 |
| 3/243 | Rust before | 25.477 | 86,400 | 0.006956784 | 10.30 | 15.50 | 0.83 |
| 3/243 | Rust after | 25.477 | 86,400 | 0.000341444 | 5.76 | 19.81 | 1.00 |
| 3/243 | Forest candidate | 25.477 | 86,400 | 0.000341444 | 5.76 | 19.81 | 1.00 |
| 3/243 | Forest release | 25.477 | | | 4.12 | 21.38 | 1.06 |

On day 61 the local 0.7 mm rainfall has a climate duration of 8.87 hours. WSHDRV clears DUR each day. For non-breakpoint climate, STMGET reads STMDUR and WSHCQI runs before WSHIRS/IDAT creates the local time series. WSHRED gives each incoming hillslope zero event duration on day 61. Slow flow supplies the full-day runon. A debugger probe of WSHCQI on day 210 instead measured inlet durations of 0, 0 and 13,788 s. Rust now uses that finite storm duration. Both dates had zero local DUR and irrigation duration at the probe.

The year-3 traced state explains why the same correction also changes suction. Longer infiltration on preceding rain days supplies more liquid to the hourly balance. Rust now sums local input and incoming depth before subtracting runoff depth, as WATBAL_HOURLY does. INFPAR reads the first two liquid stores before WINTER and the day's hourly updates. With the duration repair alone, year 3/day 243 already reaches the saturation clamp, but loss is only 4.51 m³. Three observations account for the remaining difference.

- On day 236 the omission of conductivity under residue gives Ks of 5.960435e-8 m/s versus 5.964576e-8 in the candidate. The resulting 0.0022 mm infiltration difference enters the top layers. The fallow channel now weights bare and covered conductivity by surface cover before applying the saturated-layer limit.
- On day 241 GRNA still has ponded infiltration in the final 72 s, even though depression storage absorbs the excess. QINF needs that interval's infiltration rate. REID counts 4,244.661 s of discharged excess. The candidate rate is 7.34435e-8 m/s. On day 242 the revised Rust top layer holds 0.02179281 m against 0.02179284 m, just below the clamp. On day 243 the stores are 0.02351108 and 0.03229400 m against 0.02351068 and 0.03229400 m. The candidate's raw saturation is 0.379329, above the rock-adjusted pore limit of 0.370777. The 0.99 saturation clamp and wetting-front potential of 0.092089 m give suction of 0.000341444 m.
- On day 133 a flagged surface cell could hold ice with zero resolved front thickness. The old branch stopped thawing it and retained roughly 0.357 mm through summer. FROSTN's 5 mm effective front keeps that cell eligible for the heat calculation. Available thaw energy melts the ice into liquid. On day 243 the extra 0.357 mm of available soil storage across 625.8 m² accounts for about 0.22 m³ of channel water.

Day 2 still reproduces the freeze response and day 28 retains the measured QINF endpoint rate of 4.33647e-11 m/s and the printed loss/outflow/storage of 0.01/525.34/15.52 m³. Both profiles thaw completely on day 61. The remaining printed 0.01 m³ day-61 difference follows a day-60 ending ice difference (27.58 mm Rust, 26.73 mm Forest).

| Deck and pass producer | Three-year outflow (m³), Rust before → after | Candidate (m³) | Release (m³) |
|---|---:|---:|---:|
| Baseline, Forest | 58,210.65 → 58,182.34 | 58,182.28 | 58,182.34 |
| Baseline, Rust | 58,210.65 → 58,182.35 | 58,182.26 | 58,182.33 |
| P23, Forest | 49,342.03 → 49,319.34 | 49,319.66 | 49,313.32 |
| P23, Rust | 49,342.05 → 49,319.33 | 49,319.65 | 49,313.30 |

All twelve watershed runs cover 1,095 daily keys. For either pass producer, Rust baseline timestep coverage changed from 141,092 to 137,660 rows against 137,946 candidate and release rows. P23 changed from 122,645 to 118,355 against 118,641 candidate and 119,213 release rows. Both decks now have 286 missing and zero extra candidate timestep keys. P23 has 858 missing and zero extra release keys. Against the candidate the first daily loss, outflow or storage error exceeding 0.05 m³ is year 1/day 64 on both histories. Loss is 1.46 versus 1.53 m³. Against the release the first such error is the independently corrected day-28 recession on both decks.

With fixed Forest passes, P23 loss error improved on 200 dates and worsened on 10 against the candidate (189 and 20 against the release). Outflow error improved on 257 and worsened on eight against the candidate (241 and 24 against the release). The P23 hillslope producer contributes separate differences. H3 surface volume first differs by over 0.001 m³ on year 1/day 210 (18.033304 Rust, 18.034363 Forest), with a maximum of 0.002631 m³ on day 216. Year 3/day 153 still delivers 1,102.57 kg at the Rust outlet with Forest passes and 1,102.44 kg with Rust passes.

Reproduction from the Rust checkout uses fresh output directories. The before replay is `/tmp/rec-side-by-side` from `214d757`.

```sh
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest /tmp/trans-v-p1
python3 tools/replay_continuous.py ../wepp-forest /tmp/trans-v-m2
python3 tools/replay_m3.py ../wepp-forest /tmp/trans-v-m3
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/trans-v-p23
python3 -u tools/replay_m4.py ../wepp-forest /tmp/trans-verified --candidate-watershed /tmp/rec-fix-both
python tools/outlet_compare.py /tmp/rec-side-by-side /tmp/trans-verified /tmp/trans-verified >/tmp/trans-v-release.csv
python tools/outlet_compare.py /tmp/rec-side-by-side /tmp/trans-verified /tmp/trans-verified/candidate/forest >/tmp/trans-v-candidate.csv
```
