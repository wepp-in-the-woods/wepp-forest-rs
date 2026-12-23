# Should WEPP vary soil anisotropy with depth?

December 23, 2026 · [S12 Blackwood diagnosis](../package.md) · [Winter lateral flow](README.md) · [Profile calculations](taper.csv)

**Test the depth dependence of lateral conductivity before choosing a depth rule for anisotropy.**
Field studies give good reasons to expect rapid shallow drainage in some
soils. I found no paired, depth-resolved measurements in Blackwood that
establish a transferable curve for the ratio of lateral to vertical
saturated conductivity. A smooth decline in that ratio still leaves a
pronounced increase in lateral conductivity below 200 mm across much of
this watershed.

## What the field studies measured

Let $K_h$ denote lateral saturated conductivity, $K_v$ the vertical
value and $A=K_h/K_v$ the anisotropy ratio. These are properties of a
specified volume of soil. A hillslope drain samples connected pathways
that a small core may miss. Dividing a hillslope estimate by a core
measurement combines that scale difference with flow direction.

- [Brooks, Boll & McDaniel (2004), DOI 10.1029/2003WR002858](https://doi.org/10.1029/2003WR002858)
  inferred lateral conductivity from perched water levels and drainage
  above a fragipan under perennial grass in Idaho. Their double exponential
  describes **lateral conductivity**. It falls most sharply in the top
  100 mm. In Table 3 the A, B and E horizons average 15.1, 2.1 and 0.6 m/day.
  Dividing by vertical core results from within 100 m gives **13.7, 4.1
  and 3.2**. Using Guelph permeameter results instead gives **48.7, 16.8
  and 15.1**. The method changes the numerical guidance substantially.
- [Pirastru et al. (2017), DOI 10.3390/w9110862](https://doi.org/10.3390/w9110862)
  estimated median lateral conductivity of 2,450 mm/h in the A horizon
  and 552 mm/h in the B horizon of large monoliths (§4.2). The paper
  compares those medians with vertical infiltration estimates from a
  separate study. High lateral conductivities are plausible in connected
  macropores. These measurements provide no upper bound for Tahoe.
- [Pirastru et al. (2022), DOI 10.1002/hyp.14649](https://doi.org/10.1002/hyp.14649)
  found that hillslope conductivity inferred from drains rose sharply
  as the water table approached the surface. Connectivity also varied
  with antecedent moisture and rainfall. Water-table depth changes
  during a storm. Its relationship with drainage cannot be read directly
  as a static property of each soil layer.

## What paired measurements tell us

### A large decline in conductivity can coexist with a small change in ratio

[Germer & Braun (2015), DOI 10.2136/sssaj2015.02.0071](https://doi.org/10.2136/sssaj2015.02.0071)
cut one roughly 600 mm tall soil column from an Austrian landslide
slope into two blocks. They measured vertical flow through each block,
then rotated it to measure flow along the downslope axis. Table 1,
experiments 2–5, gives the paired results. Multiply the reported cm/day
by 10/24 to obtain mm/h.

| Block | Vertical, mm/h | Downslope, mm/h | Ratio |
| --- | ---: | ---: | ---: |
| Upper | 402.8 | 237.0 | 0.589 |
| Lower | 165.3 | 83.7 | 0.506 |

From upper to lower block, lateral conductivity fell 65%, vertical
conductivity fell 59% and their ratio fell just 14%. The authors
observed preferential flow through cracks. Cutting the column may
have interrupted flow paths. In particular, the lower section's
vertical estimate was 811.8 cm/day intact and 396.7 cm/day after
cutting. Pairing the intact value with the rotated block would mix
experimental conditions. These two blocks show why a decline in
lateral conductivity alone cannot determine the ratio's depth trend.

### Forest cores show both directions of preferential flow

[Tada & Okumura (2000), DOI 10.20660/applfor.9.2_33](https://doi.org/10.20660/applfor.9.2_33)
sampled four positions on a forested slope in Japan. They measured
vertical flow and then radial horizontal flow through the same cores
(155 mm diameter, 100 mm tall). The radial test combines horizontal
directions. It cannot isolate downslope flow.

Three details from the Japanese text affect interpretation.

1. **Instrument comparison.** On uniform sand the radial apparatus
   could read about twice as high as the vertical one. The authors
   therefore required $K_h/K_v>2$ for clear horizontal preference.
   **24 of 70** cores passed that screen (p. 35). The other 46 include
   uncertain cases and some with strong vertical preference.
2. **Selection for the regression.** After excluding abrupt jumps
   associated with possible pipe or crack flow, the authors analyzed
   18 cores. Figure 4 gives $K_h=1.32K_v^{0.86}$ with both conductivities
   in cm/s and $r=0.94$. This describes a subset selected on the ratio
   itself. Applying it to every WEPP horizon would extend it beyond
   the population measured, and the coefficient depends on units.
3. **Depth and structure.** Seven of the nine cases in the two
   lower particle-density classes in Table 1 occurred at 100 or 200 mm
   sampling depths. The authors associated them with horizontally
   spreading bamboo rhizomes (p. 39). They also describe vertical
   root channels at 300 mm and deeper and stronger horizontal preference near
   600 mm in some clayey subsoil samples (pp. 35–38). The full profiles
   show considerable scatter. Those counts give no probability of
   anisotropy at any particular depth.

Both studies show why imposing a deep ratio of 1 or a monotone decline
would be a modeling choice. A ratio below 1 is possible even when
lateral flow is rapid. Neither study establishes Blackwood values.

## What WEPP studies assumed

| Study | Evidence relevant to Blackwood |
| --- | --- |
| [Dobre, Long, Elliot & Brooks (2021), Tahoe report, p. 39](https://www.trpa.gov/wp-content/uploads/FWHC-Attachment-B-SteepSlopes-Report_11_01_2021.pdf#page=39) | The authors assigned 10 through 400 mm and 1 below. The paragraph immediately precedes the Blackwood results in Table 16. The report gives a regional input convention. |
| [Brooks et al. (2016), DOI 10.1016/j.jhydrol.2015.12.004](https://doi.org/10.1016/j.jhydrol.2015.12.004) | In Blackwood, Ellispeak and Melody together covered 30.6% of the older model's area and supplied 67.7% of its simulated lateral flow (Table 6). Concentration by soil type predates S12. The periods, soils and grouping differ, and the flux split itself was simulated. |
| [Dun et al. (2009), DOI 10.1016/j.jhydrol.2008.12.019](https://doi.org/10.1016/j.jhydrol.2008.12.019) | At Hermada the authors assigned a profile ratio of 25 for a 750 mm soil and calibrated restrictive-layer conductivity. |
| [Srivastava et al. (2017), DOI 10.13031/trans.12035](https://doi.org/10.13031/trans.12035) | In the Upper Cedar River study both calibrations went from 25 to 26 within a search range of 1–30. Restrictive-layer conductivity differed between the two fits (Table 3). The fitted ratio describes a watershed calibration. |
| [Boll et al. (2015), DOI 10.1111/1752-1688.12294](https://doi.org/10.1111/1752-1688.12294) | WEPP-UI allows layer-specific ratios. Its moisture scaling acts on lateral conductivity. The authors used 1 at Coweeta and 10 in the synthetic slope experiment. See the [Coweeta review](../lateral/coweeta.md). |

The Tahoe convention differs from the [WEPPcloud override](https://wepp.cloud/weppcloud/usersum/doc/usersum.weppcloud.wepp_advanced_options)
that separates horizons by bottom depth at 500 mm. Both cutoffs put a
400 mm input profile entirely in the upper class. In [S12](methods.md)
the last horizon extends to 600 mm during numerical mapping. A cutoff
applied to mapped layers would have a different meaning. Also, 550
[input rows](horizons.csv) ending at 200 mm already carry 1. Reassigning
every row solely by its bottom depth would overwrite those values.

## Why a smooth ratio still leaves a sharp change

The H417 OFE 2 source is the Ellispeak–Rock outcrop complex. The
`graceful-ratification` file `soils/1652063.sol` gives 630, 540, 450
and 450 mm/h at horizon bottoms 50, 150, 200 and 400 mm. The forest
variant `1652063-sand loam-forest.sol` gives 60, 60, 60 and 450.
The same Bw material spans the 200 mm split. The change at that depth
appears during cover-specific input preparation, before the S12
replacement of 10 by 25. The [mapped values](examples.csv) preserve it.

Consider the illustrative curve $A(z)=1+24\exp(-z/200)$ with depth
$z$ in mm below the surface. The 200 mm decay length is an example
chosen for this check. For each modeled interval, integrate the product
$K_v(z)A(z)$ over its source horizons and divide by interval thickness.
For uniform $K_v$ between depths $a$ and $b$, the mean ratio is

$$
\bar A=1+\frac{24\times200}{b-a}
\left( e^{-a/200}-e^{-b/200}\right).
$$

| H417 OFE 2, mm | Vertical, mm/h | S12 lateral, mm/h | Mean trial ratio | Trial lateral, mm/h |
| --- | ---: | ---: | ---: | ---: |
| 0–100 | 60 | 1,500 | 19.89 | 1,193 |
| 100–200 | 60 | 1,500 | 12.46 | 747 |
| 200–400 | 450 | 11,250 | 6.58 | 2,961 |
| 400–600 | 450 | 11,250 | 3.05 | 1,374 |

Across the [14 shallow conductivity profiles](taper.csv), **759 of
808 OFEs** retain an increase from 100–200 to 200–400 mm under this
curve. They occupy **94.3% of the shallow area and 32.0% of the modeled
basin**. In 738 OFEs the 200–400 mm value also exceeds the top 100 mm.
This calculation concerns saturated properties only. Water availability,
the hydraulic gradient and the active layers determine actual flow.

For H417 OFE 2, holding vertical inputs fixed, the 200–400 mm layer
has no greater lateral conductivity than the 100–200 mm layer only
when its ratio is at most $60/450$ of the upper ratio. That gives
**3.33** with an upper ratio of 25, or **1.66** with the trial upper
mean of 12.46. These are equality points for this profile. The paired
measurements give no physical reason to force the two layers to match.

## Implications for S12

The subsequent [200 mm experiment](conductivity/README.md) isolates
the conductivity step that complicates interpretation of this taper.
It preserves the upper soil properties across all three trials.
The [backlog decision](../../../backlog/20261223-internal-anisotropy.md)
defers further anisotropy work. If reopened, use the following checks.

1. Keep the [last-horizon 25 to 10 test](README.md#next-experiment)
   as a controlled diagnostic. It isolates the calibration change while
   preserving the cover-specific vertical inputs. Even 10 would give
   4,500 mm/h at the H417 base. This test cannot establish a preferred
   depth function.
2. Track lateral conductivity alongside the ratio and compare the
   saturated transmissivity of the active layers (the sum of conductivity
   times thickness). Check actual lateral export, surface return, storage
   and subsequent release before interpreting outlet NSE and KGE.
3. If the diagnostic helps, compare a smooth profile against a constant
   ratio with equal full-column lateral transmissivity per OFE. This
   separates redistribution with depth from simply reducing total
   conductance. Start with depth below the surface because the field
   studies locate horizons that way. Treat the shape and decay length
   as hypotheses. Keep the explicit soil-file ratios as the reference.

A transferable internal rule would benefit most from paired directional
conductivities at comparable scales above and below 200 mm in Ellispeak
and Melody, or simultaneous perched water levels and hillslope discharge
during wetting and recession. The reviewed literature does not supply
those Blackwood observations.

## Reproducing the property check

Use the [S12 calibrated archive](../calibrated/methods.md) with the
distributed Rust inputs at `fd748085`. The existing three histories
start in 1980 and score 1982–2025. This check reads only static inputs
and the existing [hillslope inventory](hills.csv). It runs no model.
From the repository root run

```sh
g=docs/work-packages/20261223_blackwood_diagnosis/drainage
w=/home/workdir/blackwood-three-TOsLHmyQ
.venv/bin/python -B "$g/taper.py" "$w" | diff -u "$g/taper.csv" -
```

The [calculation](taper.py) uses the [mapped depths](depth.csv),
extending the last source conductivity through 600 mm. Area is slope
width times OFE length, checked against the hillslope inventory.
Each CSV row groups identical source depths and conductivities. The
four `kh` columns are saturated lateral conductivities in mm/h.
