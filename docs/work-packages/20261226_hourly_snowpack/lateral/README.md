# Where lateral water enters the next OFE

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Plan](plan.md) · [Partial-depth control](../partial/README.md) · [Reproduction](#reproduction)

**Retaining donor depth is workable. It cannot explain Cedar’s missing October flood.** Over 26–27 October 1994, 266.63 mm of liquid reached the sampled hillslopes and soil storage increased by 261.89 mm. Only 0.48 mm crossed an internal boundary as lateral water. Changing its destination increased two-day delivery to channels by 0.026 mm. The main question is why so little water leaves the donor.

**OFE count matters on a uniform slope.** Splitting the same 80 m slope into ten OFEs increased annual lateral export by 112.93 mm under the current transfer and 149.71 mm when depth was preserved. Retaining depth increased this sensitivity. The change is a useful candidate for further testing. Keep production unchanged.

## The transfer rule

Forest [WATBAL_HOURLY](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/watbal_hourly.for#L493-L580) combines incoming lateral water and infiltration in XFIN and prorates the result over the plow layer. The same routine [requires saturated support](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/watbal_hourly.for#L705-L719) for lateral flow above the bottom. The comments explain the donor assumption. We found no justification there for moving a deep withdrawal to the surface of its neighbor.

Rust [transfers a scalar volume by hour](../../../../src/continuous/driver.rs) and [splits positive input across the first two layers](../../../../src/continuous/soil.rs). Both hydrology modes follow that path. Distributed runs route surface return separately. Standard runs can include return in the incoming volume. The experiment moves only the actual subsurface withdrawals.

| Donor solver layer | Current receiver (top) | Candidate receiver (same) |
| --- | --- | --- |
| 0–100 mm | Split over 0–200 mm | 0–100 mm |
| 100–200 mm | Split over 0–200 mm | 100–200 mm |
| 200–400 mm | Split over 0–200 mm | 200–400 mm |
| 1,400–1,600 mm | Split over 0–200 mm | 1,400–1,600 mm if present, otherwise deepest available layer |

[Scratch instrumentation](build.py) records the liquid actually removed from each solver layer. [The receiver](probe.rs) preserves each draw’s share of the true hourly lateral volume, multiplies by the contributing area when converting depths to volumes and divides by receiving area. Add those credits before percolation and remove their sum from the combined top input. Leave surface supply, return accounting, percolation, upward redistribution, drainage, frost and ET ordering intact. Water can overflow a saturated recipient. It cannot disappear there.

The index is relative to local ground and preserves the two surface sublayers. It does not represent absolute elevation, hydraulic head or continuity along a sloping bedrock contact. Several deep donors may share the last shallow layer. Furthermore, Rust computes a **column-wide** lateral demand and withdraws it from eligible layers from the top down. The recorded withdrawal depth can differ from the layer supplying most of the transmissivity.

## What happened at Cedar

The [event accounts](events.csv) and [hourly transfers](hours.csv) use distributed hydrology and the same partial-depth profiles on both sides. Volumes below are mm over the fixed sampled area. Internal transfers sum every crossing, so a parcel may appear more than once. Delivery sums terminal surface, lateral and groundwater export. No outlet routing was performed.

| Day | Liquid | Soil gain, top | Internal lateral, top | From below 200 mm | Delivery, top | Delivery, same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar 26 Oct 1994 | 124.35 | 121.69 | 0.120 | 0.120 | 0.901 | 0.913 |
| Cedar 27 Oct 1994 | 142.28 | 140.20 | 0.357 | 0.315 | 1.150 | 1.164 |
| Cedar 25 Nov 1999 | 179.33 | 146.74 | 3.364 | 1.047 | 30.128 | 30.064 |
| Blackwood 1 Jan 1997 | 254.77 | 22.23 | 64.363 | 3.299 | 228.619 | 228.106 |

On 27 October the soil opened with 648.31 mm of available room to its modeled upper limit. Frost and snow were absent. The candidate increased terminal lateral export from 0.403 to 0.410 mm. Seven-day delivery increased by 0.109 mm. The [previous full-basin comparison](../recharge/README.md) found an observed 22.12 m³/s against 0.47 m³/s for distributed legacy. That comparison establishes the scale of the problem. The sampled depths above cannot be compared directly to gauge discharge.

**Hill 1 isolates water generation.** It has a single 1,600 mm OFE and therefore no receiving boundary. The [layer trace](layers.csv) records water above the wilting reserve in mm. The storm reached 800–1,000 mm on 26 October and 1,200–1,400 mm on 27 October. Across both days no water percolated across 1,400 mm. The bottom continued to drain its earlier stock.

In hour 3 on 27 October the column accepted 30.06 mm. The 200–400 mm layer temporarily held 113.03 mm against a 100.22 mm upper limit. Upward redistribution filled it to that limit and returned 12.81 mm to the layer above. The 100–200 mm layer then supplied 0.200 mm of lateral flow. The full 200–400 mm layer supplied none because the next layer held only 55.19 of 114.31 mm. That short period was the only non-bottom withdrawal on this hill across both days. A full layer by itself is insufficient under the current support rule.

[Across the sample](transfers.csv), water above the lateral threshold in unsupported layers reached 176.40 mm on 27 October. That is an instantaneous inventory. Much of it can still drain vertically. It is neither a runoff prediction nor evidence that routing that volume sideways would be physical.

## Two controlled tests

### Changing depth across a boundary

All [103 sampled links](links.csv) have matching modeled depths. The panel alone never exercises the shallow fallback. We therefore added an [unequal-depth experiment](step.py) after inspecting the links. On the same uniform slope, use 60 m of the 1,600 mm soil followed by 20 m truncated at 400 mm, then reverse the profiles. Width remains 160 m. Replay all 24 Cedar years.

On 25 November 1999 the deep donor sent 13.926 m³, all from below the receiver’s bottom. The [candidate](step.csv) delivered 4.352 mm to the 200–400 mm layer over 3,200 m². The current rule spreads it over 0–200 mm. Whole-hill delivery changed from 29.264 to 29.248 mm. Reversing the depths sent 183.91 m³ across the link without fallback. Profile order dominates this constructed example.

The [bounded pulse tests](pulse.rs) inject two 0.2 m³ volumes from different depths with 2 mm of surface water. Both modes recover the expected distribution in 400, 970, 1,600 and 1,800 mm receivers. Full receivers conserve input through storage change, deep drainage and surface return.

### Changing only segmentation

[Uniform controls](segments.py) repeat Cedar hill 1 soil and management on an 80 m long, 160 m wide plane at 20% gradient. Each treatment receives the same 1980–2003 weather. The [table](uniform.csv) reports mean annual mm over 1982–2002. All cases have 12,800 m² area. One-OFE passes matched byte for byte between treatments.

| OFEs | Surface top | Surface same | Lateral top | Lateral same | ET top | ET same |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 322.51 | 322.51 | 1,618.84 | 1,618.84 | 977.71 | 977.71 |
| 2 | 280.95 | 279.35 | 1,676.60 | 1,678.92 | 969.93 | 969.68 |
| 4 | 261.95 | 255.76 | 1,720.98 | 1,732.76 | 952.95 | 950.75 |
| 10 | 271.30 | 255.30 | 1,731.78 | 1,768.55 | 941.60 | 927.38 |

At ten OFEs, retaining depth decreased surface export by 16.00 mm, increased lateral export by 36.78 mm and reduced ET by 14.22 mm. Standard gave −19.23, +40.00 and −14.22 mm. The distributed maximum daily delivery fell from 158.29 mm at one OFE to 127.30 mm under top and 124.89 mm under same at ten. The latter maximum moved from 5 January 1983 to 7 February 1996. This tests one uniform plane. It cannot apportion changes in studies that also vary slope and convergence.

**There is an independent length effect.** At equal opening stocks, the hourly donor equation divides transmissivity times hydraulic gradient by OFE length until limited by supply. The [donor test](pulse.rs) uses uniform lateral conductivity of 32.4 mm/h and a 20% gradient. With 400 mm supported, the calculated depth is 0.0318 mm at 80 m and 0.318 mm at 8 m. The tenfold change in depth preserves the instantaneous volume at constant width for a single face. There are more faces, and successive OFEs can process incoming water in the same hour. This calculation alone does not predict the full slope response.

One representable step below bottom saturation, only the bottom 200 mm contributes in that test. At saturation the supported thickness doubles and withdrawal switches entirely to the layer above. Just above saturation, excess moves upward and the same upper layer supplies the draw. Both precisions reproduce the discontinuity. This is inherited model behavior. It identifies a physical assumption to investigate before assigning depth-specific flow paths.

## Transfer and protection checks

Use the fixed [N5 panel](../conductivity/plan.md), 44 Cedar hillslopes and 31 Blackwood hillslopes, 178 OFEs. Keep the [partial](../partial/README.md) geometry with prepared retention and existing pore limit. Preserve frost, corrected percolation, hourly single-layer snow, H–P at zero offset, smoothed temperature, albedo 0.50 and all S12 calibration including Blackwood precipitation ×1.20. Both modes share each deck. Replays span 1980–2003 and 1980–2025 respectively.

- All 150 top passes matched the prior partial-depth run byte for byte. All 84 single-OFE candidate passes also matched. All 66 multi-OFE candidate passes changed. In the output tables, archive and active retain their [previous meanings](../partial/README.md#what-changed). Compare same against top to isolate receiver placement.
- [Annual and seasonal means](windows.csv) show distributed delivery increasing by 1.70 mm/year at Cedar in 1995–2002 and 5.15 mm/year at Blackwood in 1982–2025. ET fell by 1.64 and 5.14 mm/year. Cedar October–November delivery decreased by 0.40 mm. [Seasonal masks](seasons.csv) retain the earlier fitting years separately.
- [Full histories](history.csv) show the largest distributed daily differences on 24 November 1990 at Cedar (64.020 → 63.340 mm) and 19 December 1981 at Blackwood (83.643 → 81.938 mm). Total differences were +40.11 and +237.05 mm. Standard changes for the four highlighted event days in table order were +0.011, +0.013, −0.088 and −0.487 mm.
- Among the [50 observed flood windows](peaks.csv) in Cedar validation and Blackwood all-season, no distributed peak day changed relative to top. Standard moved one Cedar peak. The [shift list](shifts.csv) instead compares to the historical N5 archive. The [1,340-cell ASO means](flights.csv) were unchanged at every sampled close. On 9 April 2022 distributed SWE remained 61.21 mm against 239.80 mm observed. Blackwood January delivery remains well above the earlier frost-enabled active control of 204.19 mm. Retaining depth cannot offset the [effect of profile truncation](../partial/README.md#flood-response).
- All distributed runtime balance checks passed. Peak hill and soil residuals were below 2.94 × 10⁻¹⁰ and 4.12 × 10⁻¹¹ m³. Maximum local snow discrepancy was 0.00137 mm. Fast-water pass and reported surface plus lateral export differed by at most 0.00000632 mm/day. The cumulative [incomplete land account](../partial/README.md#physical-and-numerical-checks) remained within 2.01 mm.
- [Hourly reconstruction](wetting.py) independently compares each traced donor withdrawal times area with the next OFE’s received volume. The initial observer wrongly allowed only one machine epsilon for the volume round trip. It rejected distributed cases during summation. The final observer budgets the depth conversion and multiply, divide and sum operations for ten layers. Both panel arms were restarted. No physical limit or model tolerance changed.
- Hour numbers are one-based. In hours.csv and transfers.csv, external is combined soil input less true lateral inflow. It can include routed surface water and, in standard, upstream return. Internal, below and fallback are crossing volumes expressed as mm over the sample. Below means withdrawn below 200 mm. Fallback counts withdrawals deeper than the last receiver index. Daily room and ice are opening stocks, area fields are maximum hourly percentages and supported and blocked stocks are separate hourly maxima. The traced days are ice-free. The support diagnostic reconstructs stocks after upward redistribution by adding withdrawals and return back to the closing stocks. It is sensitive to reporting precision at exact saturation. In layers.csv, downward is gross percolation before upward redistribution. After-drain precedes end-of-day plant uptake.

## Recommendation

**Follow-up.** The [donor and transfer timing study](../donor/README.md) tests these choices with a single pulse, uniform slopes and paired full histories. See its [next decision](../donor/README.md#verification-and-next-decision).

Keep the same-layer receiver as a research candidate. Before adoption, separate donor transmissivity, withdrawal order and the number of within-hour transfers. Use matched opening stocks, compare simultaneous versus sequential transfers on the uniform slope and track the travel of one water pulse. Trace how often Cedar’s wet but unsupported layers cross the saturation condition. Seek independent evidence of perched flow, shallow restrictions and soil moisture. Preserve both basins, current calibration and the Blackwood checks. No changes to production, sediment transport, nutrient transport or routed watershed claims follow from these tests.

## Reproduction

Start from the [partial-depth archive](../partial/README.md#reproduction) including its runs, passes and daily tables. The scratch observer uses Rust 69ba651b with the N5 observer and partial-depth patch. The isolated run directories contain the treatment selectors. Run from the repository root with Cargo, the [project Python environment](../../../python.md), the N5 archive and the original ASO and terrain inputs. The uniform and unequal-depth cases are synthetic. The tests compile only in a scratch copy.

```sh
set -eu
l=docs/work-packages/20261226_hourly_snowpack/lateral
sp=docs/work-packages/20261223_blackwood_snow/spatial
archive=/home/workdir/blackwood.snowpack.1000/n5
prior=/workdir/scratch/forest-remainder.TLXj3o
black=/wc1/runs/gr/graceful-ratification
work=$(mktemp -d /workdir/scratch/forest-link.XXXXXX)
py=.venv/bin/python
sha256sum --quiet -c "$sp/aso.sha256"
(cd "$black" && sha256sum --quiet -c -) < "$sp/terrain.sha256"
"$py" -B "$l/build.py" "$work/model"
sh "$l/pulse.sh" "$work"
"$py" -B "$l/run_links.py" "$archive" "$prior" "$work" 40
"$py" -B "$l/segments.py" "$work"
"$py" -B "$l/step.py" "$work"
"$py" -B "$l/wetting.py" "$work" "$work"
uv run --offline --locked --isolated --group analysis --group geo python -B "$l/evaluate.py" "$black" "$work" "$work"
for file in "$l"/*.csv; do cmp "$file" "$work/$(basename "$file")"; done
```

[Panel runner](run_links.py) · [Segmentation builder](segments.py) · [Evaluation](evaluate.py) · [Test driver](pulse.sh)
