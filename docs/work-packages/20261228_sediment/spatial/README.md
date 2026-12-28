# What changed when Forest began routing sediment by interval?

28 December 2026 · [Sediment baseline](../package.md) · [Blackwood event viewer](../blackwood.html) · Archived D10 and wepp_260430, plus isolated R3 calculations

**The channel calculation lost spatial detail. The archived shortfall starts upstream of the flat reach.** D10 delivers more hillslope sediment to the network than native over the ten complete years. The difference in outlet delivery comes from the channel balance. Subdivision alone has no consistent effect on sediment export in the controlled examples. Local gradients and the competition between loose sediment and fresh erosion deserve separate tests.

## What the two models resolve

The [D10 deck](../../20261227_subsurface_hydrology/d7a/methods.md) and [native deck](../../20261223_blackwood_diagnosis/calibrated/methods.md) have byte-identical structure, channel parameters and channel slope files including widths. Both have 601 hillslopes and 315 reaches. They differ in hydrology, snow, soil preparation, anisotropy, erosion timing and channel exchange. Comparing their histories locates differences but cannot isolate one cause.

| Calculation | wepp_260430, dac3c950 | Forest-RS D10, ae3db413 |
|---|---|---|
| Hillslope sediment | 101 reporting stations per OFE in [SEDSTA](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950/src/sedsta.for#L61) | 101 reporting stations per OFE in [Wave-1](../../../../third_party/openwepp/erosion/erosion_continuity.rs). [Distributed erosion](../../../../src/continuous/erosion/timed/distributed.rs) uses 60, 5 or 1 minute groupings and can refine internally. The 2 m surface strips serve water routing. |
| Channel sediment | [CHNCON](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950/src/chncon.for#L83-L134) prepares 11 stations. [CHNERO](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950/src/chnero.for#L126-L141) and [CHNRT](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950/src/chnrt.for) step through ten segments with local hydraulic calculations and an event duration. | [Interval routing](../../../../src/channel_interval.rs) uses a mean outlet discharge for each accepted 600 s interval. [R3](../../../../src/channel_r3.rs) uses one section, a reach mean grade, a loose bed inventory by particle class and origin, and two 300 s exchange updates. |

R3 integrates settling distance analytically. With settling exposure x, the fraction surviving from the head is exp(−x). Uniform lateral supply has mean passage (1 − exp(−x))/x. At constant discharge and grade, ten head passages exp(−x/10) multiply to exactly the one-reach passage. Changes under uniform subdivision can still arise when capacity binds, material deposits and moves again, or different sections exhaust their supply. A single mean grade also removes variation in shear and capacity along the reach.

The [early interval comparison](../../20261215_interval_channel/package.md) retained the segmented calculation. The [storage revision](../../20261215_channel_sediment_storage/package.md) introduced one mixed section per reach. [R3](../../20261217_default_r3/package.md) subsequently revised the exchange law. Those studies used different decks. The old ten-segment path still appears in [channel.rs](../../../../src/channel.rs), which can make the current hourly execution path easy to misread.

## The gap is already present before reach 821

[Paired reach totals](annual.csv) cover calendar years 1982–1991, the ten full years inside the sediment comparison. Both simulations ran continuously from January 1980. This comparison excludes the partial 1992 record. Totals are metric tonnes. Net channel contribution equals downstream export less parent exports and direct hillslope supply. Summing over the network cancels internal transfers.

| Boundary or balance | wepp_260430 | D10 |
|---|---:|---:|
| All hillslope delivery | 1,824.5 | 2,705.1 |
| Net channel contribution | +3,475.8 | −1,743.3 |
| Outlet export | 5,300.3 | 961.7 |
| Hillslope delivery above 821 | 1,700.5 | 2,317.4 |
| Net contribution of 217 channels above 821 | +4,653.3 | −907.0 |
| Parent exports entering 821 | 6,353.8 | 1,410.4 |
| Export leaving 821 | 4,996.1 | 641.7 |

The gap entering 821 was 4,943.4 t. It shrank to 4,354.4 t across that reach. Native retained less as a fraction of incoming mass (21% versus 55%) and removed more in absolute terms. Local hill 181 delivered zero at annual reporting precision. Treat native net contributions as boundary differences. Its annual yield is printed to 0.1 t per reach-year. Its [soil loss field](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950/src/chnrt.for#L726-L765) sums positive segment changes. D10 reports fresh detachment and separately tracks recycled bed material. Those two loss fields have different meanings. Native lacks the corresponding persistent bed ledger.

The largest positive differences in net contribution, ranked by native minus D10, point to reaches with similar cumulative discharge across runs.

| Reach | Mean slope | Native water, million m³ | D10 water, million m³ | Native net, t | D10 net, t |
|---|---:|---:|---:|---:|---:|
| 759 | 22.75% | 8.96 | 9.13 | +465.0 | +24.0 |
| 739 | 3.13% | 111.72 | 116.45 | +242.1 | −132.9 |
| 812 | 26.00% | 8.90 | 9.34 | +422.1 | +51.3 |

### Why 821 accumulates sediment

In the [daily archive](network.csv), January 1982 through September 29, 1992, 821 accumulated 770.78 t with zero gross pickup. It represents just 30 m of 85.66 km of channel and is the only reach below the [minimum routing grade](../../20261218_channel_routing_minimum/package.md). [Window records](windows.csv) show how its retention varied.

| Window | Incoming from parents, t | Export, t | Bed gain, t |
|---|---:|---:|---:|
| Feb 13–22, 1986 | 158.24 | 18.68 | 139.56 |
| Mar 6–11, 1986 | 26.36 | 15.16 | 11.20 |
| May 24–Jun 5, 1986 | 33.64 | 29.75 | 3.89 |

The [terrain samples](terrain.csv) place element 821 on a single 30 m pixel, TOPAZ 974. The original DEM rises by 0.317 m to the next pixel. The conditioned surface falls by 0.00043 m, giving a grade of 0.00001433. Both slope files round this to zero. Forest-RS routes it at 0.0001, so preserving more decimals alone would give the same routing grade. These elevations provide little evidence of the actual streambed slope. Subdividing the flat profile cannot recover that information. The static reach geometry also cannot respond to many years of modeled accumulation.

## Isolate spatial resolution at fixed flow

[Pulse results](pulse.csv) · [Input profiles](profiles.txt) · [Rust experiment](probe.rs) · [Scratch builder](probe.py)

The experiment exercises the production R3 exchange with one, two, five, ten, twenty and forty equal cells. First keep the original mean slope everywhere. Then integrate the piecewise linear slope file over each cell and apply the existing lower bound locally. Cell lengths sum to the original length to f32 precision. The local bound can slightly increase the integrated grade where the profile approaches zero. Reach 821 has only the uniform treatment.

Hold discharge constant across space and time. Begin with an empty loose bed. Apply a 600 s pulse followed by 600 s of clear water at the same discharge. Pass output directly to the next cell within each 300 s exchange. Add input once at the head or distribute it evenly along the reach. Use the channel soil mixture for the imposed sediment, the archived widths, 19 Pa critical stress and the original erodibility. Cross 0.01, 0.1, 1, 10, 30 and 60 m³/s with zero input or 100, 1,000 and 10,000 kg. These are synthetic stresses. The full range need not occur at each site. No new water routing, transient suspension storage or travel time is simulated here.

**A change of spatial support can change the source mix.** At 759 with uniform slope, 10 m³/s and 10,000 kg of lateral sediment, one cell detached zero fresh material. Ten detached 57.39 kg and forty detached 63.55 kg. Yet cumulative total export fell from 9,999.74 to 9,885.35 and 9,887.81 kg. Local erosion increased while more sediment remained in the bed.

**Local grade can matter much more.** For a 1,000 kg pulse at the head and 10 m³/s, the following amounts of that pulse left by the end of the flush. Fresh channel material is excluded.

| Profile | 1 cell, kg | 10 cells, kg | 20 cells, kg | 40 cells, kg |
|---|---:|---:|---:|---:|
| 821 flat | 97.72 | 94.09 | 93.90 | 93.81 |
| 826 mean slope | 591.69 | 591.69 | 591.69 | 591.69 |
| 826 local slopes | 591.69 | 399.33 | 132.57 | 83.35 |

At 826 the low-gradient inlet becomes restrictive as the cells shorten. The differences remain substantial even below the terrain resolution. Forty cells do not establish the correct answer. Applying a long low-grade section inferred from interpolated ordinates could worsen the export deficit.

**Fresh erosion can collapse without changing resolution.** At 759, 1 m³/s and uniform grade, clear water detached 22.46 kg in one cell and 23.47 kg in ten. Adding a 1,000 kg pulse at the head reduced both values to zero at identical shear. R3 lets deposited material participate in pickup immediately. Actual pickup uses the erosion allowance before fresh substrate can supply more sediment. This explains a mechanism in the test. Its importance in the real histories remains open.

All 2,268 cases closed total mass within 6.49 × 10⁻¹² kg. Each update retained the production class and origin checks. All one-cell cases matched the unmodified two-update kernel exactly for loose stocks and substrate debits and within 10⁻⁹ kg for export. Two independent scratch builds reproduced the pulse table byte for byte.

## Decision

Keep the fast one-reach calculation pending a matched history test. Prioritize **759 and 739**. On fixed accepted hydraulic intervals and identical incoming class loads, compare fresh erosion allowance, actual pickup of prior deposits, redeposition of new arrivals, capacity rejection and export. Use one section and ten uniform sections first, then restore local slopes separately. Retain the actual opening bed from continuous histories, and separate changes in event duration from changes in spatial support. Resolve the 821 grade with independent terrain evidence before changing it. No production option, calibration change or full watershed replay was introduced.

## Reproduction

[Input names and SHA-256 digests](inputs.txt) · [D10 reduction](reaches.py) · [Annual comparison](annual.py) · [DEM extraction](terrain.py)

From repository root with the project environment and the archived decks, use a fresh output directory. The pulse test also works independently from the committed profiles with cached Cargo dependencies. Its scratch source revision f0c9aac0 has the same channel exchange files as ae3db413.

```sh
study=docs/work-packages/20261228_sediment/spatial
case_dir=/workdir/scratch/forest-d7a.ice44/base/blackwood/D-both
native=/workdir/blackwood-three-TOsLHmyQ/260430
project=/wc1/runs/gr/graceful-ratification
out=$(mktemp -d)
.venv/bin/python -B "$study/reaches.py" "$case_dir" "$out" > "$out/inputs.txt"
.venv/bin/python -B "$study/annual.py" "$case_dir" "$native" "$out" >> "$out/inputs.txt"
uv run --isolated --offline --locked --group geo --group analysis python -B "$study/terrain.py" "$project" "$out" >> "$out/inputs.txt"
for f in inputs.txt profiles.txt network.csv windows.csv annual.csv terrain.csv; do cmp "$out/$f" "$study/$f"; done
.venv/bin/python -B "$study/probe.py" "$out/probe"
cmp "$out/probe/pulse.csv" "$study/pulse.csv"
```
