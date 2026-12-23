# Coweeta as a process check

[Blackwood investigation](README.md) · [All 56 cases](coweeta.csv) · [Scratch probe](coweeta.rs)

[Boll et al. (2015), JAWRA 51, 330–342](https://doi.org/10.1111/1752-1688.12294) describe two different Coweeta tests. The covered-plot drainage comparison uses observations. The dry wetting comparison in Figure 4 compares two models. **Neither was reproduced quantitatively here.** The tests identify a limitation of the current support check and several assumptions to resolve before using either comparison for acceptance.

## How the implementation compares

Equation 1, p. 333, scales lateral conductivity linearly between field capacity and saturation. The paper gives vertical flow priority while the layer below can store or transmit water. It permits layer-specific anisotropy. The paper does not specify the exact debit order or how to test hydraulic connectivity through several layers.

[Forest 260430](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/watbal_hourly.for#L634) and [Rust](../../../../src/continuous/soil.rs) both use a linear fraction for unfrozen layers. Both raise the lower limit for lateral drainage above field capacity. In layer storage units above wilting point,

```text
DRFC = FC + (1 − COCA) × layer thickness
Ke = Ks,lateral × clamp((ST − DRFC) / (UL − DRFC), 0, 1)
```

SCON uses COCA for the fraction free of entrapped air and also adjusts porosity. The formula describes an eligible layer with UL greater than DRFC. Rust requires a saturated immediate neighbor below, except at the bottom. It restricts actual withdrawals to those contributors. The historical 260430 donor error is separate from the question of how to identify contributors in the first place.

## What was tested

The probe runs the actual hourly percolation and drainage routines with a single uniform 7778 soil. Both Rust precision paths run independently. The 40 baseline cases cross two solvers, two depths, two thresholds and five water schedules. There is no weather generation, surface routing, evaporation, vegetation uptake, freezing, tile or bottom drainage. Each input is water entering soil directly. All lateral and return volumes leave the plot.

Use the text's metric dimensions of 15 m by 0.9 m and a slope of 0.40. The paper also gives 45 ft for length, which is 13.716 m. Hold length fixed throughout. Table 1 supplies the 914 mm soil, 60% sand, 22% clay, 3.5% organic matter, no rock, CEC 23.3, wilting point 0.05 and anisotropy 1. Represent the stated no-flux lower boundary by zero conductivity.

The production reader maps a 914 mm horizon to 1,000 mm of computational soil in six layers. The 914 mm sensitivity shortens only the last layer and scales its stored depths in proportion. The FC sensitivity replaces only DRFC with FC in the lateral calculation. All use the original percolation rule and the same porosity adjustment. Neither sensitivity changes production code.

## Drainage from an initially wet plot

With the Table 1 bulk density of 1.3 g/cm³, saturated conductivity 168 mm/h and field capacity 0.25, initialize at 84% of model saturation and let the profile drain. The paper describes a spatially variable initial state and uses 84% to match initial discharge. A uniform fraction need not match the actual initial storage or the authors' initialization.

| Case | 30-day discharge, m³ | Fraction in days 1–5 |
|---|---:|---:|
| Observations as reported, p. 336 | 1.26 | 76% |
| WEPP-UI as reported | 1.22 | 90% |
| Rust, mapped depth and DRFC | 2.064 | 72.4% |
| Rust, 914 mm and DRFC | 1.923 | 71.5% |
| Rust, 914 mm and FC | 1.985 | 72.1% |

Both Rust paths agree to the displayed precision. Shortening the profile reduced drainage by 0.140 m³. Using FC at the shorter depth increased it by 0.061 m³. Neither explains the remaining excess. Check initial water volume, the definition of saturation and the plot area used to convert depth to volume before interpreting this as a soil process error.

## Wetting from wilting point

Figure 4 on p. 337 reports onset after 42 days for WEPP 2010 and 64 days for WEPP-UI. This experiment used properties estimated by WEPP 2010 in **both** models. Apply the reported bulk density of 1.5 g/cm³, conductivity of 47.63 mm/day and field capacity of 0.26. Keep the Table 1 wilting point and anisotropy as assumptions because the complete matched parameter set is unavailable.

| Soil supply | First lateral flow, 914 mm and DRFC | First donor | Bottom at onset |
|---|---:|---|---|
| 2 mm/h continuous, printed rate | Hour 38 | Layer 1 | Wilting point |
| 1 mm/h continuous, half-rate check | Hour 80 | Layer 1 | Wilting point |
| 2 mm/day spread across 24 hours | Day 124 | Layer 6 | Above threshold |
| 2 mm in the first hour each day | Day 123 | Layer 6 | Above threshold |

At both continuous rates the second 100 mm layer reaches saturation. The first layer can then contribute even though the bottom remains dry. This persists below the saturated conductivity of 1.985 mm/h. Removing the entrapped-air increment or shortening the last layer does not change these first hours. With the two lower daily supplies, the 1,000 mm columns do not produce lateral flow within 125 days. Zero for the onset fields denotes no flow in the window.

Two quantities constrain the interpretation of this discrepancy.

- The text on p. 335 gives 2 mm/h, or 48 mm/day if continuous. Figure 4 approaches 2 mm/day of lateral flow. Applied water, infiltration, return and lateral flux are distinct. The plotted flux does not establish the input duration.
- Even at full saturation, the current single-OFE law caps lateral discharge at `47.63 × 0.914 × sin(atan(0.4)) / 15 = 1.078 mm/day` under the assumed ratio of 1. The plotted plateau cannot be achieved with that set of inputs. The high-rate trial reached this calculated limit.

The historical model at `82b081a8` splits incoming water across the first two layers, then computes vertical transfer bottom-up. For each hour it divides the lesser of daily potential and available excess by 24. The immediate-neighbor test can therefore enable shallow drainage in uniform material. This is a reproducible modeling question. It does not establish that either the historical donor defect or an OFE transfer error is present in Rust.

## Does onset follow numerical layering?

**Yes in this isolated column.** Sixteen additional cases change the first two numerical layer thicknesses in the 914 mm profile under DRFC. The third absorbs any difference to preserve the top 400 mm. Keep all properties per unit depth and the number of layers fixed. Each pair starts at wilting point. Both Rust modes produce the same onset hours and donors.

| Layers 1 / 2, mm | First hour at 2 mm/h | First hour at 1 mm/h | First donor at 1 mm/h |
|---|---:|---:|---|
| 50 / 50 | 19 | 38 | Layer 1 |
| 100 / 100, production split | 38 | 80 | Layer 1 |
| 150 / 150 | 58 | 141 | Layer 1 |
| 50 / 150 | 41 | 307 | Bottom |
| 150 / 50 | 35 | 70 | Layer 1 |

The 50/150 and 150/50 cases preserve the 200 mm total receiving depth and change only the internal boundary. At 1 mm/h, the first donor changes and onset shifts by 237 hours. This sensitivity survives the corrected donor rule. It does not measure the Blackwood effect. The alternative splits are scratch probes outside the production input schema.

The [layer 2 trace](coweeta-steps.csv) shows the sequence. In the production split at hour 80, layer 2 opens at 36.5531 mm above wilting point. It receives 0.5000 mm directly. Its downward flux is limited to (36.5531 + 0.5000 − 21.0000) / 24 = 0.6689 mm. Only after that calculation does it receive 0.4664 mm from layer 1. Redistribution sends 0.1858 mm back up, leaving layer 2 exactly full at 36.6648 mm. That permits layer 1 to contribute. At the same hour the 50/150 split leaves layer 2 at 50.9167 of 54.9972 mm, so that pathway stays closed. The current rule tests the state after redistribution. The amount the receiving layer can pass on within that hour depends on the preceding vertical update.

## Does the shallow pathway occur at Blackwood?

The [May 19, 2005 screen](shallow.csv) counts hours with positive lateral flux and layer 1 as the **only** eligible donor. Standard Rust had 3,959 such OFE-hours on 147 hills, supplying 12,278 of 811,830 m³ of gross lateral flow (1.51%). Distributed Rust had 4,259 on 142 hills, supplying 12,450 of 793,869 m³ (1.57%). The denominator includes internal transfers. This diagnostic excludes hours with several eligible donors. It cannot determine whether shallow drainage was artificial or whether it changed gauge discharge.

**Next check.** Recover the original wetting schedule, actual hydraulic parameters including anisotropy and wilting point, and initial water profile. The [hourly correction and repeat column tests](availability/adoption.md) follow the [Blackwood layer traces](availability/event.md). Keep this distinct from Table 3, which changes horizontal OFE representation and the slopes seen by the solver. Its concave profile shifts from 186 to 49 mm/year of lateral flow and from 48 to 141 mm/year of surface runoff between one and ten OFEs. That finding cautions against transferring a calibration across discretizations. It does not identify an optimal Blackwood ratio.

## Reproduction

From the Rust repository with Cargo and the locked dependencies run

```bash
lp=docs/work-packages/20261223_blackwood_diagnosis/lateral
scratch=$(mktemp -d)
bash "$lp/coweeta.sh" "$scratch/tree" "$scratch/results.csv"
diff -u "$lp/coweeta.csv" "$scratch/results.csv"
diff -u "$lp/coweeta-steps.csv" "$scratch/coweeta-steps.csv"
```

The shell script uses a scratch archive of `82b081a8`. Both column tests passed. The maximum absolute whole-run balance residual was 0.024 mm or less for standard Rust and below 10⁻⁹ mm for distributed Rust. The CSV records the first layer debited, the next layer's stock relative to capacity, and the corresponding bottom ratio at the first withdrawal. Stocks exclude wilting water in these ratios. The supplied PDF has SHA-256 `0b77b7a318ed89d31aa74fd66cb3cdcc16baf368e21387c94b6043faa302ae79`.
