# Default R3 channel exchange

**December 17, 2026 · Integrated and verified locally · Full watershed histories are manual only**

[User guide](../../usersum/channel-parameterization.md) · [Run file](../../run-files/v1/watershed.md) · [Daily extremes and period totals](comparison.csv) · [Solver](../../../src/channel_r3.rs)

## Decision

Use R3 for all interval channel sediment runs on top of `6abb51b8be64890f926a40ea4f39a27cc4310973`. The selected research implementation is `a250ab36381da5001cee78df5cdcd67c40329882` on `r3-candidate`, with the decision recorded at `23b8192` in `docs/work-packages/20261217_substrate/package.md`. The sibling worktree is `wepp-forest-rs-remobilization-r3-candidate`. See its `20261217_carryover/implicit.rs`, `20261217_dynamic_shear/space.rs` and `20261217_depletion/response.rs` under `docs/work-packages`.

The nonlinear stress law distinguishes concentrated floods from sustained smaller flows with the same integrated linear excess stress. Deposits can move repeatedly, with the mixing time limiting turnover. Two implicit exchanges share one accepted MC4 interval. Upstream and distributed arrivals have different settling exposure. The fixed substrate reserve loses only new detachment. Gross loose pickup reduces the fresh allowance to a minimum of zero. Deposition after the capacity check enters stock for the next update.

Keep neutral response modifiers, mapped gradients and input depths. The stronger settings, experimental source tracers, alternate grades and substrate reservation trials stay in research. R3 is a Rust process revision. The pinned openWEPP interval routine at `ce22bcd2` supplies historical context. No new native Forest comparison was made. The daily solver, water routing, hillslope passes and output schemas are unchanged.

## Blackwood acceptance

The `straightforward-periodical` deck uses corrected WBT widths, original slopes, Armored Bare assignments on 381 and 591, 625 paired passes and 325 reaches. Use the seven-year history starting with empty stocks on January 1, 1980 through December 31, 1986. The earlier release and the passes use Rust 1.2.0 at `f6724597f9b819397e547bc5b5dbc696094f56ca`. The archived Linux binary has SHA-256 `3f1220d6b30f5e886d5a307820e7912e653eb748ab169dd52fb565bd1df4b57c`.

| Dry tonnes over 2,557 days | 1.2.0 | R3 default | R3 strong sensitivity |
| --- | ---: | ---: | ---: |
| Hillslope arrivals | 1,385.42 | 1,385.42 | 1,385.42 |
| Fresh channel erosion | 841.66 | 1,064.41 | 10,046.60 |
| Gross loose pickup | 9,306.60 | 13,000.92 | 1,408.05 |
| Outlet export | 531.13 | 605.63 | 4,935.47 |
| Closing loose stock | 1,695.94 | 1,844.19 | 6,496.55 |

Both R3 runs matched their research references byte for byte in all four reports. Daily outlet volume and peak discharge matched 1.2.0 exactly at the reported precision. The largest absolute daily export difference for default R3 was on October 25, 1982 (day 298), from 5,780.158 to 6,326.239 kg. Larger export accompanied greater accumulation. The strong sensitivity illustrates how a large fresh supply can produce high export while leaving a larger stock.

Read `bed_storage.csv` as round-trip binary64 decimal kg. Select element zero, sum the five classes and both origins, and join by calendar year and Julian day. The [CSV](comparison.csv) retains 12 significant digits. It reports the signed R3 minus 1.2.0 change on the day of greatest absolute difference for each quantity. Use the first day for ties. Stock rows sum daily closing minus opening. Cross-check daily export against `water_events.csv`. The maximum absolute imbalance across all three runs was below 2.7 × 10⁻⁸ kg per day for both the bed and whole network. Check deposition minus release against bed change and arrivals plus fresh erosion minus export against the combined change in bed and suspension.

## Reproduce manually

Rebuild the paired inputs on `r3-candidate` following `docs/work-packages/20261217_manual_outcrop/methods.md`. The verified local input manifest SHA-256 is `9cb5aebe2517058ed55430944ea21481ec51fd033d18a8171ece2a1aad94c3d9`. The default run file omits both exchange inputs. The strong run differs only in four stress-response values, in guide order 0, 0.25, 4, 4. Run from the root of this branch with the paths below adjusted for the local archive. Keep these histories outside automated tests and CI.

```bash
set -euo pipefail
cargo build --release --locked --bin wepp-forest-rs
bin=target/release/wepp-forest-rs
research=$(realpath ../wepp-forest-rs-remobilization-r3-candidate/target/outcrop)
previous=../wepp-forest-rs-blackwood-120/target/blackwood/v120
scratch=$(mktemp -d "$PWD/target/r3.XXXXXXXX")
(cd "$research/current" && sha256sum --quiet -c SHA256SUMS)
cp -r "$research/current/runs" "$scratch/runs"
ln -s "$research/current/output" "$scratch/output"
deck="$scratch/runs/pw0.run.toml"
"$previous" watershed "$deck" "$scratch/previous" --threads 6
"$bin" watershed "$deck" "$scratch/default" --threads 6
cp "$research/pair_limit/runs/pw0.run.toml" "$scratch/runs/strong.toml"
"$bin" watershed "$scratch/runs/strong.toml" "$scratch/strong" --threads 6
for file in chan.out chanwb.out water_events.csv bed_storage.csv
do
    cmp "$scratch/default/$file" "$research/pair/reports/$file"
    cmp "$scratch/strong/$file" "$research/pair_limit/reports/$file"
done
```

## Connected example and independent checks

Run the [bundled storm](../../run-files/v1/README.md#run-the-included-storm) and reuse its pass for both watershed executables. The largest export difference and the whole 365-day change occur on model year 1, day 1. At 16,324.686 kg input the archived solver exported 6,263.243 kg and R3 exported 4,254.397 kg. Gross deposition increased from 10,079.019 to 12,097.206 kg. All six text and CSV files matched the R3 research executable. Text and Parquet produced identical CSVs. Both budgets passed `tools/release_candidate.py` sediment checks. Omitting the interval tables and using `--sediment daily` produced byte-identical text output to 1.2.0.

The workspace tests cover the stress thresholds and units, independently computed pickup and fresh mass, finite supply, repeated storage, class and source conservation, and direct execution of the guide's TOML examples. Run `cargo test --workspace --locked`, `cargo fmt --all -- --check` and, after the release build, `(cd tools && python3 -B -m unittest test_run_files)`.

**Next evidence needed.** Reopen the process investigation when bed inventories, repeat cross sections or independent sediment source measurements can distinguish loss of old deposits from replacement by new material. Outlet loads alone cannot resolve those processes.
