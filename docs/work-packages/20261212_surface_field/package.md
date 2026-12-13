# Surface residue field check and crop competition

**Decision** Keep the Rust option experimental. In two complete histories,
restricting access to mineral N already in the top layer restored about
two-thirds of the harvested N difference. Spreading thaw release had
little effect on harvest. Independent field observations support a seasonal
gain of residue-associated N. They do not identify an access fraction.

## Independent wheat observations

The [field study](https://doi.org/10.1007/s00374-024-01879-w) placed
20 g of wheat straw in surface litter bags on 4 November 2022. Use only
the no-till treatment. The reported initial C:N was 110.6. The first
sampling followed winter and the second followed the growing season.
Read approximate medians from the second and fifth boxes of
[Figure 1, panels A, E and F](https://media.springernature.com/full/springer-static/image/art%3A10.1007%2Fs00374-024-01879-w/MediaObjects/374_2024_1879_Fig1_HTML.png).
Use the reported 12.61% first mass loss and approximately 15.25 g
remaining at the second sampling. All entries below are percent of the
corresponding initial stock. Figure readings are approximate, especially
near a scoring boundary.

| Reported day | Mass forcing | C observed | N observed |
| ---: | ---: | ---: | ---: |
| 145 | 87.39 | 85 | 91 |
| 290 | 76.25 | 77 | 171 |

[Field assay](field.rs) runs the production surface routine on linearly
interpolated mass between samples. Scale to one unit of initial straw N
and 110.6 units C. Use fast shares 0.39 C and 0.71 N from the earlier
rape experiment, turnover 0.022/day, efficiency 0.4 and microbial C:N 8.
The 44% C conversion cancels during normalization. Compare loose plus
living microbial pools with the bag contents. Cleaning could remove
colonizers or retain other material. [Results](field.csv) include loose
pools alone and C with all unresolved turnover products. This is a
conditional retention check. Mass loss is supplied and respiration,
crop yield and mineral N beneath the bag are untested.

The field received fertilizer during growth. The amount reaching the
bags is unknown. Bracket availability with zero or ten units of initial
mineral N per unit straw N. Also test one unit added at the beginning of
the second interval from an initially empty mineral pool. This last
scenario probes seasonal access after seeing the constant-supply results.
It does not reconstruct the fertilizer application. Each row uses the
same activity in both intervals and each scenario reuses the same two
dates. No crop or background soil reactions run in this assay.

| Mineral supply | Activity | C within ±50% | N within ±50% | N at days 145 → 290 |
| --- | ---: | ---: | ---: | ---: |
| Empty | 0.10 | 2/2 | 2/2 | 94 → 86 |
| Empty | 0.25 | 2/2 | 1/2 | 92 → 80 |
| Empty | 1 | 2/2 | 1/2 | 86 → 67 |
| Ample initially | 0.10 | 2/2 | 1/2 | 137 → 153 |
| Ample initially | 0.25 | 2/2 | 2/2 | 125 → 121 |
| Ample initially | 1 | 2/2 | 1/2 | 98 → 76 |
| Spring addition | 0.10 | 2/2 | 2/2 | 94 → 122 |
| Spring addition | 0.25 | 2/2 | 2/2 | 92 → 106 |
| Spring addition | 1 | 2/2 | 1/2 | 86 → 76 |

## Mechanism, timing and magnitude

Apply the [calibration guide](../20261212_coupled_calibration/package.md)
to the change in residue-associated N between samples. Express this
change in percentage points of initial straw N. The field estimate
rises from 91 to 171, a gain of about 80 points.

| Supply at activity 0.25 | Winter to summer change | N dates within ±50% |
| --- | ---: | ---: |
| Empty | −11.9 | 1/2 |
| Ample initially | −4.3 | 2/2 |
| Spring addition | +13.9 | 2/2 |

The model can capture mineral N from outside the residue. Delaying
supply until spring changes the sign of the seasonal response. The
simulated gain is only about 17% of the observed gain in this scenario,
even though both dates fall in range. Final N is 38% low. Two samples
cannot resolve when the gain began or whether it followed fertilizer,
warming or both. The C comparisons depend on prescribed mass loss.
Largest N miss across scenarios is 67 versus 171 on day 290, about
61% low.

A useful bound follows from the model. During the second interval the
loose C loss is 0.1114 × 110.6 per unit initial N. This still comes
entirely from the fast pool. Even with unlimited donors and no turnover,
net N gain is at most 0.1114 × (110.6 × 0.4 / 8 − 0.71 / 0.39) = 0.413.
The central field estimates imply a gain near 0.80. This bound assumes
no winter queue, the stated fractions and dry mass as a proxy for C.
Tuning donor access alone cannot reproduce the central change under
those assumptions. A discrepancy in this proxy assay cannot establish
a defect in either host.

## Harvest sensitivity

Use Rust 4c071f80a10300f3a75e9056e3267769df7aa243 with Forest fixtures
4c46152ccd91a7de8a55fc417b9dbc20814c527e staged by replay_wq. Both p1
decks run OFE 1 from 2005 through 2007 with the existing sidecars and
coupled defaults. Full adds the [example table](../20261212_surface_implementation/surface.toml).
No Forest executable or production source was changed.

| Scenario | Annual harvest kg N/ha | Silage harvest kg N/ha |
| --- | ---: | ---: |
| Legacy coupled | 17.147 | 15.940 |
| Full surface model | 12.798 | 12.008 |
| Release 10% of old queue per active day | 12.749 | 11.949 |
| Allow 10% of existing topsoil mineral N daily | 15.289 | 14.214 |
| Allow 1% | 15.651 | 14.561 |
| Allow none | 15.694 | 14.611 |
| Allow none and spread queue | 15.694 | 14.611 |
| Disable surface microbial growth | 17.715 | 16.487 |

The access experiment reserves the excluded share of ammonium and
nitrate for other processes. Fresh mineralization and turnover remain
available to surface microbes. With no access they still take up 8.536
and 7.757 kg N/ha over three years. Suppressing surface growth entirely
raises harvest above legacy. Differences include crop feedback and
changes in release timing. These are sensitivity runs, without observed
harvest targets. The legacy result is a comparator.

On both decks in 2005, Julian day 3 opens with 22.941404 kg N/ha and
zero wet input. At −6.18 °C the surface model queues 1.119898 kg C/ha.
Closing profile mobile N is 5.697535 legacy versus 5.694481 full.
On day 61 both open at 21.228898 kg N/ha with 0.014 wet input. The
first active surface reaction processes 18.569244 kg C/ha, mineralizes
0.092197 and immobilizes 0.928462 kg N/ha. Crop uptake first differs
above 1e-7 kg N/ha on day 156 at identical biomass of 11.764100 kg/ha,
with 0.253894 legacy versus 0.247545 full.

The largest harvest differences occur on 2006 day 227. Annual falls
from 3.723785 to 1.869862 and silage from 3.659048 to 2.023916 kg N/ha.
Peak surface uptake is later, on 2007 day 66 at 1.153029 and 1.008203
kg N/ha. Spreading the queue cuts both peaks to 0.236121 kg N/ha on
2005 day 223. [Full results](history.csv) give period totals, largest
daily harvest differences against legacy and peak daily surface uptake
to six decimals. For zero differences the first day is a tie.

## Reproduce

From the Rust root with a fresh destination and a Forest checkout
containing the fixture revision, run

```sh
pkg=docs/work-packages/20261212_surface_field
work=$(mktemp -d)
python3 "$pkg/run.py" ../wepp-forest "$work/check"
cmp "$pkg/field.csv" "$work/check/field.csv"
cmp "$pkg/history.csv" "$work/check/history.csv"
```

The script builds a pinned scratch archive, checks daily C and N
balances and compares the unchanged settings in the modified executable
byte for byte against the original release for daily, nutrient, layer C
and surface files. The maximum surface residual was 2.28e-13 kg/ha
or smaller. All 18 histories including both identity controls passed.

**Next action** Seek paired measurements of surface litter N, microbial N
and topsoil mineral N across spring fertilizer application. Test seasonal
access and retention of dead microbial N on residue before introducing
another parameter. Keep mass balance and donor limits strict.
