# Coupled N and C calibration

**Contract.** Expose the parameters needed to tune N and C in a Rust
WEPP-WQ run. Check each positive observation with
|simulated − observed| / observed ≤ 0.50. Report each quantity separately.
A zero observation needs an absolute tolerance tied to analytical resolution.
No zero references enter the fit below. Maintain donor limits and daily mass
closure independently of calibration scores.

Starting point is Rust 880784d, Forest archive 4c46152c and comparison
build f0ce3349e. That Forest build predates the calibration table. Existing manifests
preserve their previous reaction and defaults.

## Runtime inputs

Set `model = "coupled"` in the existing `[denitrification]` section
of the schema 1 manifest. Add any subset of the keys under
`[denitrification.coupled]` in that file. They apply to all OFEs, layers
and days. Keep the stock and soiln rate fields for their respective
models. Neither controls this reaction. See the [default example](../../../README.md#water-quality-on-continuous-hillslopes).

| Key | Default | Meaning |
| --- | ---: | --- |
| decay_multiplier | 1 | Nonnegative multiplier on the crop's daily residue decomposition coefficient. Activity applies afterward and the daily fraction cannot exceed one. Fresh P follows residue loss. |
| efficiency | 0.4 | Potential fraction of processed C incorporated into microbial biomass. Mineral N supply limits actual growth. |
| microbial_cn | 8 | Positive kg C per kg microbial N, used for demand, respiration and all live C accounting. |
| turnover_rate | 0.05 | Fraction of opening live biomass turning over per day at full activity. |
| turnover_return | 0.5 | Fraction of turnover N returned as ammonium before uptake. The rest enters active organic matter. |
| fresh_retained | 0.2 | Fraction of released fresh N that enters active organic matter. |
| ammonium_share | 0 | Fraction of remaining fresh mineral N credited to ammonium. The rest enters nitrate. |
| gas_rate | 0.08 | Nonnegative multiplier in the daily denitrification exponent, per percentage point of soil C at unit thermal and moisture response. |

Fractions accept 0 through 1 inclusive. Inputs must be finite. Multipliers
and microbial C:N have an upper limit of f32::MAX, with C:N at least
f32::MIN_POSITIVE. These numerical limits do not define plausible values.
Residue C remains 44% of dry mass. The optional WEPP_WQ_CARBON_FILE
still tracks only incorporated residue, live and unresolved turnover C.
It cannot predict total soil respiration by itself.

## One calibration across three wheat doses

[Qiu et al. (2015)](https://doi.org/10.1080/00103624.2015.1044112),
[Figures 2, 3 and 6b and sampling methods](https://iarrp.caas.cn/en/docs/2021-07/20210709144816727926.pdf).
The [nitrate data](../20261212_nitrate_dilution/qiu.csv) and
[24-hour CO₂-C rates](respiration.csv) are approximate manual readings.
Units are mg nitrate N/kg, nitrate atom % ¹⁵N and mg C/kg/day. For total
CO₂-C the comparison adds the observed no-straw control on that date to
the simulated residue flux. This assumes an additive background and ignores
priming. The residue comparison subtracts the control from the observation.

[Results](scores.csv) for 1,000, 2,500 and 5,000 mg added C/kg at days
1, 3, 7, 14, 21, 28, 42 and 56. All dates and doses share one parameter
set. Counts are individual points meeting the ±50% target.

| Quantity | Defaults | [Wheat fit](wheat.toml) | Worst fitted error |
| --- | ---: | ---: | ---: |
| Nitrate N | 20/24 | 24/24 | 36.5% |
| Total CO₂-C using observed background | 0/24 | 24/24 | 49.9% |
| Nitrate atom % | 20/24 | 24/24 | 41.7% |
| Residue CO₂-C increment | 0/24 | 20/24 | 153.9% |
| Fertilizer N in live biomass | 2/6 | 4/6 | 73.6% |

The first three rows were fit. The last two are additional diagnostics.
The biomass comparison uses the prior approximate [tracer observations](../20261212_litter_supply/wheat.csv)
on days 14 and 56. The initial mineral label follows Table 2. The isolated
core starts with zero live biomass and no native mineralization, as in the
[earlier control](../20261212_preincubation/package.md). Its label accounts
only for fertilizer starting in mineral pools. The pre-incubation study
explains why absolute live label is uncertain. The tracer is a diagnostic
of the calibration tool. The hillslope executable does not simulate ¹⁵N.

[All predictions](predictions.csv) include the four residue increment
misses at low dose on days 1, 42 and 56 and high dose on day 7. The
closest total-C pass, 21.55 against ~43 at high dose on day 7, is sensitive
to graph rounding. The fitted efficiency of 0.852 and C:N of 14.38 are
high relative to the original settings. This demonstrates tuning capability
on the selected data. It does not establish field validity or justify new
defaults. Keep the example local to this assay.

## Reproduction

```sh
cargo test --workspace --locked
cargo build --release --locked
work=$(mktemp -d)
python3 tools/calibrate_wheat.py "$work/fit"
python3 tools/replay_coupled_decks.py ../wepp-forest "$work/default"
python3 tools/replay_coupled_decks.py ../wepp-forest "$work/tuned" --calibration "$work/fit/wheat.toml"
```

The [search](../../../tools/calibrate_wheat.rs) uses the production
coupled transfers and oxidation fractions from the Rust host. It uses
the previous 0.05/day crop rate and 80 mm assay geometry, 18 °C,
50% water-filled pore space and 0.95% straw N. A fixed seed drives 80
restarts of 1,500 trials. The objective penalizes squared relative error
beyond 49.9%, with small penalties on error and departure from selected
defaults. The extra 0.1 percentage point is a rounding margin. Search
bounds are in the driver. The driver rounds to six decimals, reruns the
reported values and checks all 72 primary points at 50%. Daily total N,
label and C must close within 1e−9 in assay units.

[Deck balances](carbon-summary.csv) use the actual manifest reader. The
two pesticide-treated histories close within 1.51e−13 kg C/ha per layer-day.
Indian Head has 900.96 kg C/ha in unresolved turnover, so interpreting
that C as stable or mobile would be premature. The run with carbon output
disabled reproduces the tuned daily, ledger and layer files byte for byte.
Stock and soiln reject the new table. Both default coupled histories and
22 legacy ledgers reproduced prior outputs. The 2,044 native vectors
matched within 7.55e−15. Workspace tests passed (274 passed, one ignored).

Next test an independent series with measured residue-derived respiration
and biomass C and N before recommending a transferable parameter set.

## Forest study backport

Local Forest f767af1edc9992eb7ac087f95e8a09069203f435 on
study/coupled-n-20261212 accepts the table and optional carbon path.
See its same-named package for builds, regression results and wheat
verification against Rust 932783a. The fitted Forest reaction matched
the Rust assay within 4.27e−14 using the same oxidation fractions.
To compare both hosts, set FOREST to that checkout and HILL to its
newly built WQ hillslope executable. Use the fit directory from above.

```sh
python3 tools/replay_coupled_decks.py "$FOREST" "$work/paired" --native "$HILL" --native-carbon
python3 tools/replay_coupled_decks.py "$FOREST" "$work/paired-fit" --native "$HILL" --native-carbon --calibration "$work/fit/wheat.toml"
```

The replay checks native chemistry with the writer disabled and enabled.
Each native carbon-comparison.csv reports kg C/ha by OFE, layer, year
and Julian day at the largest absolute daily difference. Period values
use initial opening, final stocks and accumulated fluxes. The two
single-OFE pesticide cases cover 2005–07 Grand Lake and 2017 Indian Head.

Grand Lake fitted respiration was 63.504048 in Forest and 63.504058 in
Rust, with a peak difference of 1.68e−7 on 2005 day 138 in layer 1.
Indian Head respiration was 132.262366 and 176.648157. The largest
layer-day gap was 0 versus 0.685161 on 2017 day 244 in layer 2.
On day 241 Rust distributed 367.032170 kg C/ha of dry root carbon
across eight layers on termination. Forest has no separate root
transfer in its WQ harvest routine. Trace root fate in the physical
host before changing either placement or calibration. Existing defaults
and the original Rust reaction remain unchanged.
