# Sediment carried between channels

**Repaired in both models.** The physical check is conservation of each
particle class through a reach without bed exchange. The [next routing
comparison](../20261212_dry_channel_runon/package.md) includes a separate
Rust water correction. These results isolate sediment units only.

| Source | Before | After |
| --- | --- | --- |
| Forest | 86924d1f7728f2d5676e8e0584d0e38326ce1508 | 539d14997f85374c8a4cc8c0d6de8f56741ecbfa |
| Rust | 445e338d798c84f33104c0339bae90f2462199d1 | 01cc89eeb40dd7eeee30197adfba7943b5bbf721 |

## Diagnosis and correction

The [original histories](../20261212_watershed_validation/package.md)
showed an outlet residual proportional to sediment entering at the head.
CHNRT and sediment_reach both multiplied kilograms by 2.2064 to obtain
pounds, then converted outlet concentration back using 16.020973 and
a discharge factor of 35.31984. The resulting multiplier is 1.00081639.
Both now use 2.2046 as in Forest SEDOUT. The return multiplier is
0.99999992. The separate lateral factor is 35.31984 × 0.06241818.

Set 100 m³, 1 m³/s and class loads [1, 2, 0, 4, 5] kg. With exchange
disabled, Forest returned 1.000816375 kg for class one and Rust
1.000816464 kg. Forest now returns 0.999999978 kg and both return every
class within 5e-7 relative tolerance. The native probe retains CHNRT's
unit boundaries and passes flux unchanged across the bed. Rust runs
the full reach and checks that detachment and deposition are zero.
The older three reach-response tests hold their historical lb/s inputs
fixed by translating their original kg values. Their expected outputs
and tolerances are unchanged. The new test supplies unmodified kg.

## Results

Regenerated all 1,289 hillslope passes. The [input hashes](networks.csv)
match the original 11 networks. All 57,711 daily water and peak rows in
each model match its own parent. [Daily and period export changes](impact.csv)
use EBE at 0.01 kg and rounded Rust export. The largest absolute Forest
change was 2788.35 kg in Leaburg, 2024 day 361, from 102046.80 to
99258.45 kg. The full period changed from 4376299.67 to 4303108.39 kg.
Rust changed from 102047.03 to 99258.38 kg on that day and from
4376303.36 to 4303104.45 kg over the period.

[Raw outlet residuals](balances.csv) use inlet + detachment − deposition
− export. On Mallorca year 18 day 269 Rust changed from −378.337445 to
−2.945000 kg. Accounting for the legacy 0.4536 kg/lb report conversion
leaves 0.061844 kg. Preserve both diagnostics. The largest [daily gap
between models](comparison.csv) after this change is 240.03 kg on Grand
Lake 2021 day 117. Correct input units do not guarantee matching bed exchange.

## Reproduction

Follow the [paired staging instructions](../20261212_watershed_validation/package.md)
for each row of revisions above, saving the before and after pair directories
separately. Run the following from the Rust checkout containing these reports.
Use the same WEPP-WQ revision, local archive, control adjustments and
full histories. The two optional fixture tests also passed in release.

```sh
cargo test --workspace --locked
cargo test --locked --bin wepp-forest-rs channel_head_conserves
p=docs/work-packages/20261212_watershed_validation
v=docs/work-packages/20261212_channel_sediment_units
python3 -B "$p/compare.py" "$after" "$reports" --head-lb-per-kg 2.2046
python3 -B "$v/impact.py" "$before" "$after" "$reports"
for f in networks.csv balances.csv comparison.csv impact.csv; do
  diff "$v/$f" "$reports/$f"
done
```

The diagnostic flag affects only the conversion-adjusted residual.
The default retains the original report at 2.2064. The 296-test Rust
workspace passed at this step. See the corresponding Forest work package
for the parent failure, native probe and release gate status.

The [subsequent precision check](../20261213_sediment_precision/package.md) records the international pound conversion and Mallorca replay.
