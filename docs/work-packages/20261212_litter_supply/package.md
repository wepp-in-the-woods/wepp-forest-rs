# Does nitrogen supply limit litter decomposition?

**Decision.** Keep the new pathways in Rust experiments. No variant satisfies
the maize respiration, nitrate and wheat fertilizer tracer constraints
together. The executable retains the existing coupled chemistry and optional
carbon file. No Forest change or carbon routing follows from this test.

Starting point is Rust 740fc4e, Forest fixtures 4c46152c and the experimental
Forest backport f0ce3349e. Pinned openWEPP ce22bcd has no Rust implementation
of litter immobilization. See the [reference comparison](../20261212_residue_carbon/models.md)
and [incubation assumptions](../20261212_residue_carbon/package.md).

## Findings

* In all 112 archived treatment trajectories, available N covered demand.
  A supply limiter therefore cannot explain the high-straw discrepancy.
  In a [positive control](scarce.csv) with opening nitrate reduced from 92
  to 5 mg N/kg, the single-pool limiter engaged on 29 of 30 days. It left
  1,249 versus 307 kg C/ha in litter. This is a synthetic sensitivity.
* [High maize](maize.csv) released 417 and 256 kg C/ha as modeled fresh
  respiration during days 0–13 and 13–30 in the base case. The split with
  12% lignin lowered those to 283 and 186. The observed increments over
  nitrate-only were 60 and 87. Day-30 nitrate rose from 32.17 to 44.68
  mg N/kg against a measured zero. All 16 settings left 21.75–53.16.
  The lowest nitrate case retained the base respiration discrepancy.
* [Wheat](wheat.csv) shows why measuring fertilizer N alone is insufficient.
  The split with a net N balance tracked fertilizer N in live biomass
  fairly closely across doses, while leaving far too much fertilizer N
  mineral and too little in organic matter. Letting new biomass C:N vary
  moved both live tracer observations further from the measurements in
  that case. The separate [Bonn wheat study, section 4.3](https://bonndoc.ulb.uni-bonn.de/xmlui/bitstream/handle/20.500.11811/11025/7213.pdf?isAllowed=y&sequence=2#page=74)
  reported no significant treatment effect on biomass C:N. We lack paired
  biomass C and N at these exact treatments to validate a variable ratio.

### A constraint on microbial turnover

Use the **high minus low** difference for wheat (5,000 minus 1,000 mg
added C/kg). Pre-incubation already left fertilizer label in the soil.
The simulation traces only label starting in mineral N. Differencing
assumes a common initial history and cannot cancel subsequent differences
in recycling of pre-existing organic matter.

[Observed and simulated differences](contrasts.csv), mg N/kg dry soil.
The first two columns include all sources. The others track fertilizer N.
Split cases below use 12% assumed lignin.

| Case | Total live 14 | Total live 56 | Labeled live 14 | Labeled live 56 | Labeled organic 56 | Labeled mineral 56 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Measured | ~76 | ~34 | ~12 | ~7 | 53.4 | −56.4 |
| Coupled | 62.8 | 53.2 | 37.5 | 21.1 | 50.8 | −48.6 |
| Split + limit | 44.4 | 40.2 | 28.1 | 19.2 | 43.4 | −42.8 |
| Split + limit + net | 44.4 | 40.2 | 13.1 | 6.3 | 16.3 | −18.5 |
| Also flexible C:N | 59.2 | 53.6 | 25.1 | 15.3 | 36.6 | −36.8 |

[Qiu et al. (2015)](https://doi.org/10.1080/00103624.2015.1044112),
[manuscript, Figure 3a–b and Table 3](https://iarrp.caas.cn/en/docs/2021-07/20210709144816727926.pdf).
Total live readings are approximately 136 − 60 and 93 − 59. The
[approximate live tracer differences](biomass.csv) use all eight sampling
dates and zero difference at addition. The washed organic residue and
fumigation-extraction assays have different boundaries. Treating live
biomass as a subset of organic N gives a conditional target for label
outside living biomass of 53.4 − 7 = **46.4 mg/kg**. It cannot identify
a particular chemical pool.

In these isolated cores the only way fertilizer label enters nonliving
organic N is through turnover of opening live biomass. With no subsequent
loss, the difference equals the sum of daily opening live label
differences times the actual turnover fraction and retained share.
At 18 °C and 50% water-filled pore space that fraction is
0.05 × 2^(−0.2) × 0.5/0.6 per day. Every simulated contrast satisfies
this identity within 1e−9 mg/kg.

[Applying the equation to the measured trajectory](turnover.csv) with
linear interpolation gives a mean opening difference of 7.96 mg/kg.
Half retention supplies **8.08 mg/kg** over 56 days. Full retention on
the same curve supplies 16.16. Even holding the approximate peak of 12
throughout yields 24.38 with full retention. These are conditional
calculations. Unobserved peaks, turnover rate, pre-existing biomass,
and analytical recovery all matter. The gap is insufficient evidence
for assigning a new sink or a stable carbon fraction.

## Experimental implementation

[Trial module](../../../tools/litter.rs) uses production temperature,
moisture and gas calculations. Rust computes the daily transfers and
carries structural C, N, lignin and live C. Incubation replays check
nonnegative transfers, donor limits and daily C, N and proportional
fertilizer label closure to 1e−9 kg/ha. The legacy control matches the
previous package. Settings are combined in the CSV mode names.

* **base** retains 40% potential C assimilation, microbial C:N 8, and
  fresh N release to nitrate (80%) and active organic matter (20%).
* **limit** scales only N-deficient flows by the available mineral supply
  plus surplus divided by gross deficits, capped at one. The same fraction
  applies to donor C and N. NH₄ is drawn first. Unprocessed litter remains.
* **split** applies the DSSAT lignin-to-N partition to additions, without
  direct absorption. Lignin fractions 6%, 12%, 18% are sensitivities.
  A near-zero N addition uses the 20% metabolic floor. Structural N is
  capped by available N. Metabolic decay uses host decay. Structural decay
  uses that rate times 0.01342/0.05068 times exp(−3 × structural lignin
  share). Lignin is included in structural C. P follows aggregate dry
  residue loss in the scratch hillslopes.
* **net** uses organic donor N for growth first and sends excess to NH₄
  following the APSIM principle. Only unmet demand uses mineral N.
* **flex** applies the DSSAT soil SOM1 range to new growth. C:N decreases
  linearly from 14 to 6 between zero and 2.5 kg mineral N/ha per cm.
  Existing biomass loses C and N proportionally at turnover. Turnover C
  remains unresolved. No physical litter redistribution is assumed.

Maize C, gas, NH₃ and final stocks are kg/ha, ions mg N/kg. Each phase
row repeats the terminal stocks and whole-run count of limited days.
Wheat has unit conversion of one kg/ha per mg/kg. Use the previous 44%
C assumption to isolate pathways (reported maize 44.05%, wheat 43.3%).
All runs use normal oxidation. No rates were fit to these outcomes.

## Hillslope verification

[Stocks](stocks.csv) are kg C/ha. [Daily maxima and period totals](differences.csv)
are kg N/ha for each one-OFE hillslope, matching OFE, year and Julian day.
Ledger inputs are read as doubles and comparisons printed to nine significant
digits. Each mode starts from the beginning of Grand Lake 2005–07 and
Indian Head 2017 with pesticide treatments. Only fixed C:N with host N
release runs in these scratch builds. The existing layer ledger assumes
C:N 8. Both the split and limiter run independently of diagnostic output.

The limiter alone left Indian Head with 125.93 versus 114.89 kg C/ha of
residue. Its largest daily immobilization change was 0.413810 to 0.408072
kg N/ha on 2017 day 244. Grand Lake showed only roundoff from the limiter.
The split plus limiter reduced Indian Head period immobilization from
57.11 to 38.21 and increased runoff N from 2.916 to 3.039 kg/ha.
These are sensitivities without independent field validation. Peak C
imbalance across eight histories was below 2.2e−13 kg/ha per layer-day.

Workspace tests passed (272 passed, one ignored), as did six probe tests,
2,044 native transfer vectors (maximum difference 7.55e−15) and 24 native
core histories. Prior assay tables, production hillslope daily files,
nutrient ledgers, layer and carbon files reproduced byte for byte.

## Reproduce

Use a Forest checkout containing the fixture revision. The second script
builds an isolated copy with experimental substitutions. Use fresh paths.

```sh
cargo test --workspace --locked
cargo build --release --locked
work=$(mktemp -d)
python3 tools/replay_litter.py ../wepp-forest "$work/cores"
python3 tools/replay_litter_decks.py ../wepp-forest "$work/decks"
```

For native controls use the [coupled comparison](../20261212_coupled_n/package.md).
**Next action** is to initialize the measured pre-incubation label,
distinguish washed residue from dissolved N and check gross turnover
against independent tracer observations before testing additional retention
pathways. Keep turnover C outside mobile stocks.
