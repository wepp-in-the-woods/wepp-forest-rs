# When good discharge scores hide accounting or timing errors

**December 23, 2026.** Three reviewers examined winter forcing, soil and inter-OFE transfers, and channel routing and reporting. This was a targeted review of the Blackwood water path. The [archive checks](../../20261213_archive_parity/package.md) covered 1,674 outcomes and 20,064 metrics. The [daily water audit](../../20261214_daily_water_closure/package.md) covered 49,303 days in eight cases. Neither could exclude errors that conserve total water but move it in time. We have no exhaustive test of cancellation across the codebase.

## Confirmed defects

- **Forest WINTER shares temperature history between planes.** The [Forest ledger](https://github.com/wepp-in-the-woods/wepp-forest/blob/ee541eb069c74fd8824b9deb4be893bee1df66f2/docs/wepp-forest-defect-ledger-2026-12-13.md#winter-temperature-history) gives the first failing day, a bounded three-plane reproducer and H474 measurements. This is a newly confirmed defect. On October 28, 2013, Forest assigned 5.63 mm of rain to OFE 1 and no rain to the remaining nine, despite identical preceding temperatures. All ten water budgets close. Its separate effect on watershed skill is unknown.
- **Forest STMTIM advances winter storms.** The [ledger control](https://github.com/wepp-in-the-woods/wepp-forest/blob/ee541eb069c74fd8824b9deb4be893bee1df66f2/docs/wepp-forest-defect-ledger-2026-12-13.md#winter-storm-placement) confirms the rule on the current default source as well as 260430. Rust already preserves arrivals. With the [old rule in a scratch Rust build](README.md), April–July NSE increases by 0.0458 while seasonal volume bias worsens by 1.71 percentage points. An improved score can reward an invalid placement.
- **Earlier archive findings.** On original inputs, the [January 1997 audit](../../20261222_s8_blackwood/calibration/january.md#original-inputs) found about 39,963 m³ of extra water from counting upstream return twice at H386 OFE 10. The 260430 wind-height exponent also used integer division. The change in the wind energy term was equivalent to 278,904 m³ of potential melt on January 1, before retention and energy limits. Both offending expressions have already changed on Forest `56e47a6c` (WATBAL_HOURLY and MELT). We have not subtracted either figure from routed flow or inferred an outlet correction.

### Rust check

[Each plane](../../../../src/continuous/driver.rs) owns its own [snow state](../../../../src/continuous/winter.rs), including previous temperature. The [channel driver](../../../../src/continuous/channel_water.rs) also keeps local histories. On the ledger's one-year three-plane test both standard and distributed Rust reported +1.334276 °C in hour 1 of January 2 with 12 mm liquid and zero snow water on **every** OFE. Forest gave the second and third planes 12 mm of snow water. The unmodified Forest executable and the scratch trace agreed on the WAT phase split.

Run the ledger's first shell block, then use its scratch directory in this shell from the Rust repository. The model's trace arguments use simulation year and Julian day. Run H474 on both archived Rust decks from 1980.

```bash
set -eu
model=$PWD/target/release/wepp-forest-rs
runs="$tmp/case/runs"
sed -e 's|../delicate-game/||g' -e '/^\[inputs\]/a gwcoeff = "gwcoeff.txt"' \
    -e 's/Grand Lake, hillslope 1/Winter history control/' \
    examples/run-files/p1.run.toml > "$runs/p1.run.toml"
(echo 'distributed_hydrology = true' && cat "$runs/p1.run.toml") > "$runs/d.run.toml"
for mode in p1 d; do
    "$model" run "$runs/$mode.run.toml" --trace 1 2 > "$tmp/$mode.csv" 2> "$tmp/$mode.trace"
    grep 'winter_hour=1 ' "$tmp/$mode.trace"
    awk -F, '$2==1 && $3==2 {print $1,$4,$9,$6}' "$tmp/$mode.csv"
done
w=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration/spring/full
for mode in standard distributed; do
    "$w/model" run "$w/$mode/runs/p474.run.toml" --trace 34 301 > "$tmp/$mode.csv" 2> "$tmp/$mode.trace"
    grep 'winter_hour=1 ' "$tmp/$mode.trace"
    awk -F, '$2==34 && $3==301 {print $1,$4,$9,$6}' "$tmp/$mode.csv"
done
cargo test --locked --lib winter
```

Both H474 runs produced 168,020 OFE-days. At the first hour of day 301 of 2013 all ten planes used +1.141941 °C. On 16.9 mm precipitation each reported 5.63333 mm liquid and 11.26667 mm snow water. The archived native WAT and the Forest default build agree on the split in the ledger. The focused Rust suite passed 22 tests, including channel order reversal. No new Rust defect was verified.

## Other mechanisms to distinguish

These are hypotheses or documented approximations. Preserve the existing constitutive relationships while testing them.

| Priority | Evidence and limits | Bounded comparison |
|---|---|---|
| 1. Soil entry time | Historical `dac3c950:src/watbal_hourly.for` lines 471–478 spreads daily infiltration (FIN) across 24 hours. [Rust standard](../../../../src/continuous/hourly.rs) assigns positive FIN to its supply hours. Uniform entry can wet a layer before melt occurs. [Lateral eligibility](../../../../src/continuous/soil.rs) can change abruptly when the next layer reaches saturation. | On May 19, 2005 hold entering layers, daily FIN, liquid and runon fixed. Compare hourly posting alone on a single OFE. Record the first saturation crossing, drainage, return, ET and closing stocks. Repeat with the measured multi-OFE arrivals. |
| 2. Transfers and negative FIN | [Standard Rust](../../../../src/continuous/driver.rs) funds negative FIN from upstream return and spreads residual demand across the day. It can draw on existing soil before the event. Standard overflow travels with the lateral input, while distributed return moves on the surface at hour close. | Count residual withdrawals separately from fully funded cases. Follow donor and receiver volumes, storage in transit and midnight carry before attributing a difference to a loss. |
| 3. Daily slow flow and native pulse reconstruction | April–July lateral volume divided by total hillslope delivery is 60.02% F, 60.31% S and 60.57% D. [Rust](../../../../src/channel.rs) and Forest WSHCHR spread slow flow across the day. Native CHRQIN also reconstructs the surface pulse from volume, duration and peak at the day origin. Rust uses clocked intervals when present. | On fixed passes vary lateral timing only, leaving baseflow unchanged. Separately compare a reconstructed surface pulse with the measured interval shape at equal volume. These are stronger candidates for flood shape than the seasonal center, which already moves 2.57 days before routing versus 2.64 days at the outlet. |
| 4. MC4 timing | [The reach split test](../../20261222_s8_blackwood/calibration/mc4/README.md) increased lag from 8.7 to 100 minutes at a 600 s interval and from 7.7 to 8.0 minutes at 5 s. A coarse interval can mask an excessively sharp pulse. In 5,368 spring days, 3,575 S and 3,576 D days had at least one negative raw reach estimate, averaging 3.30 and 3.31 reaches per day out of 315. Accepted delivery stays nonnegative. | For S9 measure how much later positive flux is offset by the raw undershoot, and track stock through midnight. Counts alone do not measure flow withheld. Unmet potential withdrawal totals of 48,180 and 48,156 m³ amount to 0.0067% of spring outlet volume. This bounds only that diagnostic. |

Two shared rules merit caution. First, [hourly percolation](../../../../src/continuous/soil.rs) caps daily drainage by available excess before dividing by 24, as in Forest PERC and PURK. In an isolated layer at unlimited conductivity, (23/24)²⁴ ≈ 36% of the initial excess remains after one day in the absence of other fluxes. This can delay drainage in both models. Second, the shared Julian-day storm generator synchronizes starts, and the daily temperature and density gates can retain rain in an existing snowpack. [The calibrated January 2017 event](../../20261222_s8_blackwood/calibration/january.md#calibrated-forcing) illustrates retention in both models. All daily closing ice totals were zero in F, H, S and D across 16,802 dates. This does not exclude subdaily freezing. Snow process changes remain deferred.

For the diagnostic counts, filter `spring/full/{standard,distributed}/out/sediment_budget.csv` to April–July 1982–2025, count positive `negative_raw_reaches`, average that column over all selected days and sum `unmet_m3`. Use the [monthly data](monthly-water.csv) to compute the lateral shares by summing each flux over months 4–7 before dividing.
