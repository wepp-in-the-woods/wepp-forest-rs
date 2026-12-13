# Nitrate removal and isotope dilution

Rust a887445 with the [pre-incubation assumptions](../20261212_preincubation/package.md)
and Forest 4c46152c fixture archive. No relevant isotope or nitrate kernel
was found in pinned openWEPP ce22bcd. This study runs in isolated Rust cores.

**Decision.** The fresh N destination affects isotope enrichment far more
than nitrate remaining. Test configurable parameters for N and C together
against the ±50% calibration target. An isotope match alone is insufficient.

![Nitrate, isotope enrichment and nitrate fertilizer label](wheat.png)

## Source and limits

[Qiu et al.](https://doi.org/10.1080/00103624.2015.1044112),
[Table 2 and Figure 2a–b](https://iarrp.caas.cn/en/docs/2021-07/20210709144816727926.pdf).
[qiu.csv](qiu.csv) gives nitrate N in mg/kg dry soil and ¹⁵N in atom %.
Low, medium and high are 1,000, 2,500 and 5,000 mg wheat C/kg. Values
after day zero are approximate manual graph readings except high day 56
(1.1 ± 0.4 in the text). Adjacent early points overlap. Fertilizer N
in nitrate equals concentration times p = (atom % − 0.35)/(60.21 − 0.35).
These products of means approximate independent samples from different jars.
Low straw day 1 gives about 87.6 label against 74.9 initially in nitrate.
Avoid forcing exact conservation across these observed means.

I found no matching gross mineralization series for these jars. The
[regional gross N study](https://pubmed.ncbi.nlm.nih.gov/38825209/) follows
six years of field treatments. The previous [independent wheat check](../20261212_preincubation/profiles.csv)
measures nitrate-derived remineralization under different conditions.
Instead compare zero added native release with a controlled sensitivity
of (24 − 15.8)/56 = 0.1464 mg/kg/day from the unfertilized, no-straw
control's **net** nitrate increase. Debit that amount from unlabeled
washed N into either NH₄ or NO₃ before growth. This isolates native supply
without claiming the actual gross flux, priming, or native C respiration.

## Experiment

Four starts, two turnover rates and three DON delays follow the previous
package. Cross these with three native supply cases, three doses and six
pathways. Base sends 80% of released fresh N to nitrate. The NH₄ tests
divert 25%, 50%, 75% or all of that mineral fraction to ammonium before
uptake. All five keep 20% in active organic matter. Split_net is the
prior two-pool net-demand alternative. Carbon and other forcing stay fixed.

[Samples](samples.csv) and [flux windows](windows.csv) show the dissolved
start with 0.05 turnover and immediate return. Units are mg N/kg except
atom % and dose. Window totals exclude the starting day and include the
end day. The figure shows high straw without extra native supply. Both
the base and 75% NH₄ trajectories retain about 55 nitrate N at day 14
against ~25, outside ±50%. Atom % moves from 30.71 to 42.97 against
~43.5. Day 56 base gives 52.12 nitrate against 1.1 despite atom % of
13.35 against ~14.5. Extra native N through NH₄ raises nitrate to 59.55.

Base day 7 starts from 92.9 nitrate, adds 19.68 from straw, loses
39.78 to biomass and 1.65 to gas, leaving 71.15 against ~50. The
75% NH₄ route adds only 4.92 directly plus 0.67 oxidized, but biomass
takes only 25.74 from nitrate, leaving 71.10. Preferential NH₄ uptake
offsets the lower nitrate input. Over 56 days the base takes up 60.68
label from the opening mineral stock for the first time and recaptures
42.20 from organic returns, including opening DON. Recapture counts
events and can include the same atom repeatedly. First uptake is
independently checked against remaining and lost original mineral label.

[Ranges](ranges.csv) report marginal extrema across 72 histories per
mode and dose. All high-dose day-56 predictions exceed 1.65 mg/kg.
The complete daily file and scores (mean absolute errors across eight
dates) are generated locally. Inventory error and isotope error have
different units and are kept separate.

## Conditional check independent of starting biomass

Assume a well-mixed nitrate stock with proportional loss, no fractionation
and only unlabeled nitrate inputs over a window. For opening and closing
stocks M₀, M₁ with fertilizer fractions p₀, p₁, adding all unlabeled N
last gives the minimum input M₁(1 − p₁/p₀). Adding it first gives the
maximum M₀(p₀/p₁ − 1). With constant fluxes the input is the logarithmic
mean of the stocks times ln(p₀/p₁). See [isotope pool dilution assumptions](https://pmc.ncbi.nlm.nih.gov/articles/PMC6774780/).
Labeled inflow or tracer recycling can invalidate this calculation.

[Successive intervals](intervals.csv) leave infeasible estimates blank.
[From day zero](bounds.csv) shift final atom % by ±1 percentage point
for sensitivity. At high dose on days 7–14, concentration roughly halves
while atom % changes from 44.5 to 43.5. The conditional input is
0.57–1.16, versus 15.20 fresh nitrate in base. The selected base run
oxidizes no ammonium in that interval. This check concerns the route
and timing of gross input. It cannot identify the actual nitrate sink.

## Reproduction

```sh
work=$(mktemp -d)
python3 tools/replay_dilution.py "$work/iso"
python3 tools/plot_dilution.py "$work/iso"  # optional, needs matplotlib
```

Ten probe tests passed. The 1,296 trajectories checked 72,576 daily
updates for N, C, label and first uptake within 1e−9. The prior 144
histories, litter evidence and eight hillslope summaries reproduced
byte for byte. Cargo workspace tests passed (272, one ignored).
