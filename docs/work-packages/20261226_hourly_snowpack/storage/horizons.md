# Why V7778 treats the first and last 200 mm differently

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Storage investigation](README.md) · [Forest-RS soil contract](resolver.md)

**Follow-up · 27 December 2026 UTC.** The [partial-depth replay](../partial/README.md) tests both bottom adjustments, whole-soil retention and fragment storage in paired full histories. See its [next decision](../partial/README.md#next-decision) for the current handoff.

**Keep the internal 200 mm boundary. Review the bottom extension separately.** The upper boundary keeps a burn treatment in the intended depth interval. Rounding the last survey bottom and adding a computational cell both addressed the risk of losing the bottom of a profile. Together they can give the model appreciably more storage than the mapped depth implies.

## What the April 2022 discussion established

Source — Roger Lew supplied the 28–29 April 2022 correspondence with Anurag Srivastava and Mariana Dobre, *Discussion on modifying top tillage layer in 7778 format*. This is a summary of the technical exchange. The referenced calculation image, original model build and storm decks were unavailable.

- On 28 April, Srivastava reported that separating the top 200 mm in V7778 brought summer-storm runoff closer to the 2006.2 soils used in ERMiT. He reported that Erin had suggested correcting the soil file. This was a runoff comparison. The correspondence supplies no independent measurements of treatment depth or water capacity.
- On 29 April, Srivastava proposed giving the shallow horizons the BAER burn-severity conductivity so that their thickness-weighted harmonic mean would have that value. In his example the bottoms at 30, 50 and 120 mm had 15 mm/h. Dobre questioned the origin of the deeper values. Srivastava clarified that the 300 and 450 mm rows should retain SSURGO conductivities. The example uses “< 200 mm” and has no row at exactly 200 mm. It leaves the crossing interval implicit.
- Separately, Srivastava proposed rounding the **last cumulative bottom** upward to retain material that WEPP otherwise omitted. His examples were 1,520 → 1,600 and 910 → 1,000 mm. Lew asked whether a profile shallower than 200 mm should go from the existing 210 mm minimum to 400 mm. He reported implementing both changes on dev.wepp.cloud that evening. The exchange contains no explicit answer about the shallow minimum or subsequent validation.

The source history resolves what shipped. [WEPPpy on 2 May 2022](https://github.com/rogerlew/wepppy/commit/1039bf5e530adb39de4b3fd95ef64a4d5f4cd930) retained the 210 mm minimum, then applied a ceiling to the next multiple of 200 mm. The [Forest INPUT change](https://github.com/wepp-in-the-woods/wepp-forest/commit/3ddb34cde0aec26ada805cb5523d049a7bc9f93c) has comments dated 4 May and a Git commit dated 19 July 2022. It adds 200 mm to the last bottom and assigns the first conductivity to material intersecting the upper cell. The later [WEPPpy ADR-0110](https://github.com/rogerlew/wepppy/blob/ea940b71ed3ca205af38c0e0883877f5641e16a6/docs/adrs/ADR-0110-generated-soil-200mm-boundary.md) standardized an explicit split for generated profiles. The April discussion establishes the purpose of the treatment. It does not establish that both depth adjustments were intended to operate together.

## Can surface treatment reach below 200 mm?

We kept the five example bottoms and used a **synthetic 30 mm/h** for both unspecified SSURGO values. We read the installed-format inputs through the [Rust column constructor](../../../../src/continuous/soil.rs) at 962f6446. The third case uses the [YAML resolver](../../../../src/soil_input.rs) on untreated material with an absolute 15 mm/h specialization. These are initialized vertical saturated conductivities in mm/h, before frost or storm adjustments.

| Input | 0–200 mm | 200–400 mm | 400–600 mm |
| --- | ---: | ---: | ---: |
| Only the three shallow rows changed | 15 | 20 | 30 |
| Explicit split and replacement through 200 mm | 15 | 30 | 30 |
| YAML base and specialization | 15 | 30 | 30 |

The [pinned Forest reader](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced/src/input.for#L769-L784) assigns the first conductivity to a **source horizon** while forming the first cell. Without a split, the 120–300 mm horizon still carries 15 mm/h into the next cell. Its 100 mm remainder combines with 100 mm at 30 mm/h. The independent harmonic calculation gives `200 / (100/15 + 100/30) = 20` mm/h. An explicit bottom at 200 mm gives the remainder its own row. Forest-RS applies the treatment to rows ending **at or above** that boundary in the profile, including the row ending exactly at 200 mm. The YAML and explicitly split cases agreed in every recorded layer property. Both 100 mm surface copies were checked.

The current [22-source audit](boundary.csv) already has the boundary after preparation. This mechanism explains why retaining the split matters. It does not explain the remaining Cedar flood deficit.

## How much depth reaches the solver?

[All 19 cases](depth-cases.csv) · [Producer](https://github.com/rogerlew/wepppy/blob/084acd290/wepppy/soils/ssurgo/ssurgo.py#L1595-L1605) · [Forest complete-cell loop](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced/src/input.for#L707-L722)

The producer column reproduces `200 × ceil(max(bottom, 210) / 200)`. We fed both the retained and rounded bottoms to the actual Rust reader as single-horizon V7778 profiles. The reader applies its shallow guard, adds 200 mm, caps at 1,800 mm and counts complete cells. All numbers are mm. The last column measures the combined departure from the retained bottom.

| Retained bottom | Producer writes | Forest given retained bottom | Forest given producer file | Combined change |
| ---: | ---: | ---: | ---: | ---: |
| 150 | 400 | 400 | 600 | +450 |
| 200 | 400 | 400 | 600 | +400 |
| 400 | 400 | 600 | 600 | +200 |
| 401 | 600 | 600 | 800 | +399 |
| 910 | 1,000 | 1,000 | 1,200 | +290 |
| 970 | 1,000 | 1,000 | 1,200 | +230 |
| 1,520 | 1,600 | 1,600 | 1,800 | +280 |
| 1,600 | 1,600 | 1,800 | 1,800 | +200 |
| 2,000 | 2,000 | 1,800 | 1,800 | −200 |

A one-millimetre change from 400 to 401 mm adds a full 200 mm cell on the combined path. Simply passing the retained bottom still gives 600 mm in both cases. A partial final cell would require a solver change. These probes establish geometry only. In the [earlier full-history screen](README.md#what-removing-the-extra-layer-changes), removing the Forest increment at fixed listed depth barely changed Cedar delivery on 27 October 1994 and added 18.98 mm at Blackwood on 1 January 1997, an already overpredicted flood. Keep the published controls intact.

## Do the survey water limits survive averaging?

[Per-OFE results](retention-cases.csv) · [Retained survey horizons](source.csv) · [Pore-volume assumptions](README.md#pore-volume-and-stored-water)

The correspondence concerns conductivity and depth. We tested retention independently on the existing 44 Cedar and 31 Blackwood hillslopes. We kept the prepared geometry, density, rock, conductivity and pore limit fixed. The reference integrates whole-soil water at 33 and 1,500 kPa over the **same modeled intervals**, including the first retained material through any skipped surface depth and the last material through any extension. It is a survey-based estimate, not an observed soil-water time series.

The current producer adjusts survey fractions using rock mass. The consumer mixes the prepared fractions and applies a fine-earth volume factor (CPM) computed from mixed density and rock. To isolate the conversion, the scratch alternative divided each survey fraction by its own horizon CPM before calling the unchanged reader. This is a numerical recovery test. We kept full precision and did not alter the SSURGO cache, YAML contract or model.

| Basin and water limit | Survey integral (mm) | Current (mm) | Horizon CPM inverse (mm) | Mean sum of absolute cell errors after inverse (mm) |
| --- | ---: | ---: | ---: | ---: |
| Cedar field capacity | 232.63 | 265.34 | 233.03 | 0.49 |
| Cedar wilting point | 88.74 | 102.70 | 88.53 | 0.21 |
| Blackwood field capacity | 88.00 | 93.91 | 87.98 | 0.32 |
| Blackwood wilting point | 42.92 | 46.05 | 42.77 | 0.50 |

Values are area-weighted over all 75 Cedar OFEs and 98 of 103 Blackwood OFEs (98.23% of sampled area). Five Blackwood OFEs include horizon 84846484 without a survey pair. They retain the fallback for the current-profile check and are excluded from both sides of the recovery comparison. These counts include repeated map units. Distributed and standard initialization produced byte-identical cell tables. The probe checked current field and wilting stores for all 178 OFEs against the [earlier reconstruction](profiles.csv) within 0.001 mm.

In **874 cells with one source horizon**, the inverse recovered both survey stores within 0.000005 mm per cell. **274 cells mixed horizons.** Multiplying an average by a single mixed CPM cannot generally undo division by several different factors. At Blackwood hill 601, OFE 4, the top cell contains 80, 50 and 70 mm of the mapped Sky materials. Its survey wilting store is `80 × 0.144 + 50 × 0.029 + 70 × 0.016 = 14.09` mm. The current calculation gives 17.14 mm. The inverse gives 12.80 mm, a 1.29 mm shortfall. All compared cells kept wilting point below field capacity and field capacity below the existing pore limit.

**Next experiment.** Test direct thickness weighting of whole-soil retention in scratch, with one explicit basis per input and a separate path for missing survey values. Check the ordering against the candidate pore limit, then account for initial liquid and ice, the wilting reserve, drainage and root uptake on the same volume basis. Keep the 200 mm split and both bottom choices fixed for that experiment. Evaluate the two Cedar storms and Blackwood flood with complete preceding histories before any adoption. This probe changes no water stocks in a running simulation and establishes no discharge improvement.

## Reproduction

Use the [project Python environment](../../../python.md), Cargo and the existing N5 and conductivity archive. From the Forest-RS repository root run

```sh
set -eu
d=docs/work-packages/20261226_hourly_snowpack/storage
work=$(mktemp -d)
bash "$d/cells.sh" "$work" /home/workdir/blackwood.snowpack.1000/n5
for table in depth-cases retention-cases; do
    cmp "$work/$table.csv" "$d/$table.csv"
done
```

The [driver](cells.sh) extracts 962f6446 into scratch. The [observer](cells.rs) reads the production column in both hydrology modes. The [comparison](cells.py) stages inputs, checks the Blackwood frost-enabled variant, reconstructs intervals and writes the tables. The raw outputs are forest/cells-D.csv and forest/cells-S.csv in scratch. In retention-cases.csv, fc and wp are current stores, ref is the survey integral, undo is the inverse test, and abs sums absolute cell errors for that test. All stores are mm. Mixed and inverted count cells spanning multiple retained horizons and cells violating the water-limit ordering, respectively.
