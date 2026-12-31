# What controls lateral stormflow on a forested hillslope?

27 December 2026 UTC · Research review · [Hourly snowpack investigation](../package.md) · [Lateral transfer evidence](../lateral/README.md) · [Article collection](#article-collection)

**Test whether water can move downslope above a slowly draining horizon while the soil below is still unsaturated.** This is the most direct way to investigate Cedar Creek’s missing October response. It also makes a prediction we can check. Water should accumulate above a vertical conductivity contrast, move laterally while that contrast limits drainage, then recede as downward leakage catches up. If the modeled profile shows no such contrast or accumulation, this explanation loses support.

There are three distinct questions. What generates lateral flow within an overland flow element (OFE)? Which layer supplies that water to its neighbor? How far can the response propagate in an hour? The Cedar and Blackwood tests constrain the second question well. The first and third deserve separate experiments.

**Follow-up, 27 December 2026 UTC.** The [contact investigation](../contacts/README.md) tested this prediction. The apparent accumulation in Cedar hill 1 disappeared with time-step refinement. The only internal vertical conductivity decrease in the prepared Cedar sample was at the surface treatment boundary.

## What the current evidence can explain

This review uses the [paired histories](../lateral/history.csv) documented at Forest-RS revision `76ea16ec`. Those experiments ran a scratch build of Rust `69ba651b` with [partial bottom cells](../partial/README.md), prepared retention, active frost and fixed N5 Both settings. They cover 44 Cedar hillslopes in 1980–2003 and 31 Blackwood hillslopes in 1980–2025. Distributed hydrology is primary. Standard provides an independent check on the effect of the change within the same model family. No new simulation or parameter fit was made for this review.

| Distributed result | What it tells us | What remains open |
| --- | --- | --- |
| Cedar, 26–27 October 1994. Soil gained 261.89 of 266.63 mm of liquid. Only 0.48 mm crossed internal boundaries as lateral flow. | Changing receiver placement raised two-day delivery by just 0.026 mm. Most of the liquid was still in the donor profiles. | How much rapidly connected pore space actually existed during autumn wet-up? |
| Cedar, 25 November 1999. Restricting storage to the estimated fine-earth volume raised daily delivery from 28.57 to 153.31 mm with the same whole-soil retention. | The wet storm was sensitive to available storage. The same assumption cost nearly 100 mm/year in ET. | How much water can roots access in summer and how much of that volume participates in storms? |
| Blackwood, 1 January 1997. Removing both bottom adjustments raised delivery from 204.19 to 228.62 mm. Preserving donor depth brought it to 228.11 mm. | The receiver change offsets little of the depth effect. The earlier full watershed simulation already exceeded observed discharge that day. | Does an alternative mechanism preserve flood timing, recession and summer ET after routing? |

See the [event accounts](../lateral/events.csv), [internal transfers](../lateral/transfers.csv), [storage treatments](../partial/README.md#flood-response) and [earlier outlet observations](../recharge/README.md#what-separates-the-basins). Internal crossings can count a parcel repeatedly. Delivery is export to channels over the sampled area. Neither quantity is gauged discharge. The October event comes from the earlier fit period. November is a validation event.

### How the donor decides

[Dun et al. (2009, p. 48)](https://doi.org/10.1016/j.jhydrol.2008.12.019) describe adding upstream lateral water to the receiving OFE’s water input. The [Forest hourly routine](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/watbal_hourly.for#L705-L719) treats the bottom as supported and requires saturation immediately below other donors. The [Rust column](../../../../src/continuous/soil.rs) combines eligible transmissivities into a demand, then withdraws water from eligible layers in order from the surface down. A layer that supplies the conductivity for that demand may contribute little of the water actually removed.

The [controlled donor test](../lateral/pulse.rs) illustrates the distinction. Raising the bottom layer from one representable value below saturation to saturation doubled contributing thickness from 200 to 400 mm and shifted the entire withdrawal to the layer above. Both numeric precisions reproduced it. This is a property of the rule. A nonlinear response in a real catchment would not, by itself, establish that this particular switch is appropriate.

On [Cedar hill 1](../lateral/layers.csv), hour 3 of 27 October, the 200–400 mm layer held 113.03 mm above the wilting reserve before redistribution. Its limit was 100.22 mm. Excess moved up. The now full layer could support the overlying layer’s 0.20 mm lateral draw, yet could not itself drain laterally because the layer beneath it held only 55.19 of 114.31 mm. The [sample-wide maximum of 176.4 mm above threshold in unsupported layers](../lateral/transfers.csv) is a stock at one instant. It gives no estimate of attainable discharge without conductivity, gradient and connectivity.

## Mechanisms worth testing

[McGuire, Klaus and Jackson (2024, §§2–3)](https://doi.org/10.1002/hyp.15263) distinguish percolation limitation, transmissivity feedback and anisotropy. They can coexist along one slope. Each predicts a different relationship between vertical flux, water level and downslope discharge.

### 1. Perching above a leaky horizon

If water arrives faster than it can cross a restrictive contact, storage builds immediately above it. A transient perched zone can drain laterally even while water continues to leak down into a relatively dry profile. [Jackson, Bitew and Du (2014)](https://doi.org/10.1002/hyp.10158) show why this leakage limits the upslope distance that can contribute to a stream. [Meles Bitew et al. (2020)](https://doi.org/10.1002/hyp.13778) modeled this with a variable contributing length on a South Carolina hillslope. Their continuous simulation correlated more strongly with trench flow (0.85) than with perched water depth (0.35). A good hydrograph can coexist with a poor representation of the internal state.

**First diagnostic.** For each contact, reconstruct water received from above, vertical transmission capacity, actual downward flux, upward excess and lateral discharge. Compare the mapped horizon boundaries with the computational layers. Verify whether the receiving material limits vertical transmission in the existing calculation. A wet simulated layer can also result from update order or the hourly time step. Repeat the same forcing at finer diagnostic steps before inferring a restrictive interface.

**Evidence against this explanation.** If sustained excess supply and an independently credible hydraulic contrast are both absent, a perched-water model adds little explanatory value. Keep the mapped depth and field capacity fixed for this test.

### 2. Transmissivity feedback as the water table rises

A rising saturated zone can intersect roots, macropores or a more permeable surface horizon. The integrated ability of the soil to transmit water then increases rapidly. [Brooks, Boll and McDaniel (2004, paragraphs 27–28 and Table 3)](https://doi.org/10.1029/2003WR002858) inferred a particularly sharp decline in lateral conductivity through the upper 100 mm above an Idaho fragipan. [Pirastru et al. (2017, §4.2)](https://doi.org/10.3390/w9110862) measured large contrasts between horizons in soil monoliths. Neither supplies a transferable anisotropy ratio for Cedar or Blackwood. The [earlier S12 review](../../20261223_blackwood_diagnosis/drainage/literature.md) explains the scale problem.

For saturated thickness within each layer, a useful reference calculation is

$$
T = \sum_i K_{h,i} b_i, \qquad Q = W T J.
$$

Here lateral conductivity $K_h$ is in m/h, connected saturated thickness $b$ and flow width $W$ in m, and hydraulic gradient $J$ is dimensionless. Transmissivity $T$ is in m²/h and discharge $Q$ in m³/h. A partially saturated layer can contribute a fraction of its thickness. The fraction must come from a stated storage–water-table relationship. A bulk moisture fraction does not uniquely locate a water table.

**Test.** Keep integrated saturated transmissivity fixed while redistributing it with depth. Compare a uniform profile with the existing horizon conductivities. Track when the wet zone reaches the upper 100 and 200 mm. This isolates the depth trend from changing the total flow capacity. [Wigmosta, Nijssen and Storck (2002, §2, Eqs. 2.47–2.48)](https://www.pnnl.gov/publications/distributed-hydrology-soil-vegetation-model) provide a distributed model precedent. The [anisotropy proposal](../../../backlog/20261223-internal-anisotropy.md) remains deferred.

### 3. Unsaturated flow along preferential directions

In layered soil the downslope conductivity can exceed the conductivity normal to the slope. A wetting front can move mainly downward while appreciable downslope flux occurs elsewhere. [Harr (1977)](https://doi.org/10.1016/0022-1694(77)90097-X) observed predominantly unsaturated conditions with intermittent subsoil saturation during 14 winter storms on a steep Oregon forest slope. That evidence makes the assumption of exclusively saturated lateral flow worth testing. It does not establish an unsaturated lateral flux for Cedar.

**Test.** Use a two-dimensional reference calculation on a short layered slope with prescribed initial water content, a conductivity contrast and known boundary heads. Compare integrated vertical and downslope fluxes against a simpler layer model. Include a homogeneous isotropic control. A slope-only gravity calculation can drain a profile that a compensating matric gradient would hold in equilibrium. A continuous moisture multiplier alone cannot resolve that issue.

### 4. Preferential pathways, connectivity and shortcuts

Three additional mechanisms can produce rapid runoff without filling the mean profile. Each needs independent evidence.

| Mechanism | Field evidence | Distinguishing observation |
| --- | --- | --- |
| A small network of fast pathways exchanges water with a larger soil matrix. | [McGuire and McDonnell (2010)](https://doi.org/10.1029/2010WR009341) found rapid tracer response and much longer storage times during wet-up at H.J. Andrews, Oregon. | Compare the first discharge response with tracer arrival and soil wetting at multiple depths. Pressure changes can mobilize older water before new rain reaches the stream. |
| Saturated patches connect as depressions in the bedrock surface fill and spill. | [Tromp-van Meerveld and McDonnell (2006)](https://doi.org/10.1029/2004WR003800) documented this at Panola, Georgia. | Look for discontinuous perched heads followed by connected flow. A site-specific rainfall threshold cannot be transferred directly. |
| A road cut or ditch intercepts flow before it reaches the natural toe. | [Wemple and Jones (2003)](https://doi.org/10.1029/2002WR001744) documented intercepted subsurface contributions in a steep Oregon catchment. | Check the historical road network, cut depths, drainage outlets and stream connections before attributing a rapid response to intrinsic soil properties. |

These are alternatives for explaining observations. No local tracer, perched-head or road-interception measurements have been established by this review.

## Why the number of OFEs matters

[Kebebew et al. (2026, Table 2, p. 8)](https://doi.org/10.1002/hyp.70720) evaluated WEPP-UI in Phelps Creek, Washington, using observations from 2021–2024. The paper reports modeled flux shares as the discretization changes. The [Forest-RS uniform experiment](../lateral/uniform.csv) held an 80 m plane at 20% slope, width 160 m, with replicated Cedar hill 1 materials. It reports annual depths for 1982–2002. Compare the **direction** within each experiment. The units, geometry, scale, forcing and model versions differ.

| OFEs | Phelps runoff share | Phelps lateral share | Uniform surface, mm/year | Uniform lateral, mm/year |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 29% | 47% | 322.51 | 1,618.84 |
| 4 | 36% | 42% | 261.95 | 1,720.98 |
| 10 | 43% | 39% | 271.30 | 1,731.78 |

With more OFEs the Phelps Creek model resolves concave and convex terrain differently. The uniform plane has no curvature to resolve. It still changes because each segment has its own storage, withdrawal and surface routing. Preserving withdrawal depth further increases its one-to-ten lateral export difference to 149.71 mm/year. The uniform result establishes a separate segmentation effect. It cannot quantify how much of the Phelps Creek change came from the transfer algorithm. [Brooks et al. (2016, §3.1.1)](https://doi.org/10.1016/j.jhydrol.2015.12.004) describe how OFEs were constructed for earlier Tahoe simulations, including Blackwood.

### Volume, travel time and discretization

For a uniform plane of length $L$ and width $W$, a lateral discharge $Q$ crossing the downslope face during $\Delta t$ corresponds to an equivalent drainage depth $Q\Delta t/(WL)$. Shortening the plane raises this depth at fixed discharge. That scaling is physically consistent. It says nothing about the time it takes water to cross several faces.

A conservation reference for a connected mobile store is

$$
\frac{\partial (W s)}{\partial t}
+ \frac{\partial Q}{\partial x} = W(r-\ell).
$$

Here $s$ is mobile water depth in m, $x$ is downslope distance in m, and $r$ and $\ell$ are recharge and leakage rates in m/h. [Troch et al. (2003)](https://doi.org/10.1029/2002WR001728) show how bed slope and hillslope shape influence the adequacy of a kinematic approximation. For steep slopes, start with a slope-controlled flux. On gentler convergent toes, compare it with a water-table gradient reference. A shared layer index across two profiles does not guarantee equal hydraulic head.

Two numerical rules can both distort timing. Passing all outflow immediately through successive OFEs can transmit a response too quickly. Holding all incoming water until the next hour imposes a delay per boundary. Compare both against a fixed physical routing grid independent of management boundaries. In a uniform kinematic benchmark with constant speed $v$, the reference travel time is $L/v$ regardless of OFE count. Separately measure hydrograph response and the arrival of tagged water.

## What the follow-up resolved

The [donor and timing study](../donor/README.md) at `90896aef` tested proportional withdrawals and a one-hour delay across each internal boundary. All four combinations delivered about 2.08 mm over the October storm pair. Changing withdrawal depth altered flow paths. Neither change explained the missing flood.

The [fixed-stock diagnostic](../donor/README.md#what-limits-the-october-response) found that supported layers supplied 20.1% of potential transmissivity at Cedar on 27 October and 99.3% at Blackwood on 1 January. Granting support everywhere yielded only 5.23 mm of terminal lateral demand over the two October days. Reusing the original hourly stocks bypasses feedback, so this is a diagnostic of the drainage equation.

In the [isolated pulse](../donor/README.md#one-pulse-and-a-fixed-slope), changing from one to ten OFEs shifted the median exit time by 589 hours. Imposing a one-hour delay per boundary added another nine hours. The absolute times apply to that constructed bottom layer. Compare segmentation at fixed physical resolution before changing transfer timing.

## Recommended experiments

1. **Reconstruct the contact fluxes.** Start with Cedar hill 1 on 26–27 October 1994. It has no upstream OFE. Identify where a pressure-supported perched zone could persist after leakage. Compare to 25 November 1999 and Blackwood on 1 January 1997. Separate material contacts from numerical layer boundaries.
2. **Test competing fluxes on a single column.** As an analytical check, give one physically defined mobile store constant recharge $r$ and linear vertical and lateral loss rates $k_v s$ and $k_l s$ over one hour. For $k=k_v+k_l>0$ the exact close is $s_1=s_0\exp(-k\Delta t)+(r/k)(1-\exp(-k\Delta t))$. Split $s_0+r\Delta t-s_1$ in the ratio $k_v:k_l$. For zero combined rate, retain all recharge. Use this only as an accounting and time-step benchmark. A physical model must identify how water enters that store, how it drains when capacity is reached and how the rates relate to measured conductivities.
3. **Separate routing from segmentation.** Repeat the 1, 2, 4 and 10 OFE tests with identical area, slope, soil and forcing. Hold the physical routing grid fixed, then refine it independently. Measure cumulative outflow, pulse centroid, peak, return, final storage and any error in volume at each boundary. Repeat with a concave slope and the [unequal-depth connection](../lateral/step.csv). The 103 sampled natural links have equal depths, so they cannot validate a shallow fallback.
4. **Check transferability before fitting.** Preserve precipitation ×1.20 at Blackwood, the same snow physics and the [shared protection criteria](../qualification.md#shared-melt-physics-and-blackwood-protection). Replay preceding years. Examine summer ET and soil depletion, autumn refill, flood volumes, timing, recession, spring SWE and depth, and both soil and channel balances. An apparent flood improvement purchased with excessive summer drying is a warning. Evaluate routed discharge separately from sampled hillslope export.

Start with existing measured or mapped inputs. Defer new preferential-flow storage, adjustable connectivity functions and site-selectable process switches until observations distinguish them. Keep calibrated performance scores alongside physical evidence.

## Article collection

The [source manifest](sources.csv) records 14 PDFs with retrieval dates, file sizes, page counts, SHA-256 hashes and available DOIs and public download links. Reading copies are stored with Git LFS in the private `hydrology-literature` repository under `lateral-flow/` (snapshot `684aafa`). The Harr file is a scan with facing pages. Its 12 PDF pages differ from the printed pagination. The DHSVM source is a book chapter.

| Read first | Why |
| --- | --- |
| [McGuire, Klaus & Jackson, 2024](https://doi.org/10.1002/hyp.15263) and [Dun et al., 2009](https://doi.org/10.1016/j.jhydrol.2008.12.019) | Process taxonomy and the original WEPP forest adaptation |
| [Harr, 1977](https://doi.org/10.1016/0022-1694(77)90097-X) and [McGuire & McDonnell, 2010](https://doi.org/10.1029/2010WR009341) | Regional field observations during storms and seasonal wet-up |
| [Jackson et al., 2014](https://doi.org/10.1002/hyp.10158) and [Meles Bitew et al., 2020](https://doi.org/10.1002/hyp.13778) | Leaky restrictive layers and effective contributing length |
| [Kebebew et al., 2026](https://doi.org/10.1002/hyp.70720) and [Brooks, Boll & McDaniel, 2004](https://doi.org/10.1029/2003WR002858) | OFE sensitivity in Phelps Creek (Table 2, p. 8) and the scale dependence of lateral conductivity measurements (Table 3, p. 9) |

The operator supplied `kebebew-2026.pdf` and `brooks-2004.pdf`. Their manifest entries identify the papers by DOI and leave the public download field blank.

To verify the reading copies, run from the Forest-RS repository root with the literature checkout alongside it and its LFS files downloaded.

```sh
python3 -B - <<'PY'
import csv
import hashlib
from pathlib import Path

manifest = Path("docs/work-packages/20261226_hourly_snowpack/interflow/sources.csv")
with manifest.open() as stream:
    for row in csv.DictReader(stream):
        pdf = Path("../hydrology-literature/lateral-flow") / row["filename"]
        data = pdf.read_bytes()
        assert data.startswith(b"%PDF-") and len(data) == int(row["bytes"]), pdf
        assert hashlib.sha256(data).hexdigest() == row["sha256"], pdf
        print("OK", pdf)
PY
```
