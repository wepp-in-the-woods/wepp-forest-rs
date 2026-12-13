# Surface establishment and soil-derived nitrogen

**Decision** Keep the lag in scratch. A delay on poor-quality stems
reduces the early excess of residue N. It also attenuates the dose
response. Even with all six N endpoints in range, the model reverses
the high-dose tracer ranking between mixtures and leaves. The next
question concerns access to newly released straw N versus soil N.

## Evidence and scope

Use the [prior wheat experiment](../20261212_surface_retention/package.md)
and [Frey, chapter 3](https://api.mountainscholar.org/server/api/core/bitstreams/c91e19aa-79f9-47ae-ad8e-95112b3112ce/content#page=94).
[Observations](observations.csv) use Tables 3.1 and 3.3 for material
and endpoints, Table 3.6 for estimated total transfer, and approximate
bar heights from [Figure 3.5B](https://api.mountainscholar.org/server/api/core/bitstreams/c91e19aa-79f9-47ae-ad8e-95112b3112ce/content#page=105)
for tracer flux. The [associated study](https://doi.org/10.1016/S0038-0717(99)00205-9)
motivates testing slower establishment on stems. No measured onset
time is available. Figures and tables represent the same treatments.

The 30-day assay uses the measured final dry mass and linear daily
loss. For each gram of initial residue use 0.1 kg soil, 1.094 mg native
mineral N as nitrate, and 1 or 10 mg fertilizer N as ammonium. Test
the same amount as nitrate as a sensitivity to the earlier assay's
simplification. No background reactions, crop, sorption or transport.
Initial C equals measured C:N times initial N. The internal 44% dry
mass conversion cancels. Observed total N remaining is the product
of mean dry mass remaining and final/initial N concentration, expressed
as percent of initial N. Low-dose stem concentration has one replicate.

### Establishment hypothesis

[Scratch code](run.py) applies a potential growth efficiency of
0.4 × (1 − immature fraction) to the surface only. New material starts
with fraction clamp((C:N − 109)/78, 0, 1). These endpoints come from
the mixture and stem compositions. They deliberately isolate stems
while leaving mixture and leaves unchanged. Each active day multiply
the fraction by exp(−activity/lag) before growth. Lag is an e-folding
time in days at unit activity. Zero bypasses the adjustment. Test
7, 14 and 28 days as sensitivities. There is no fitted rate.

New inputs mix with loose material by C mass. A single fraction
represents the surface, including the response of queued substrate
when it thaws. No cohorts are tracked. Physical loss stays prescribed.
Less growth sends more C to implied respiration, so this experiment
cannot distinguish delayed colonization from lower growth efficiency.

### Source accounting

The [test-only tracer](tracer.rs) follows native mineral, fertilizer
and original straw N independently. Each donor mixes its accessible
opening fraction with that day's credits. Withdraw each source in
proportion to its share of the donor, using the actual ammonium-first
and nitrate-second withdrawals from the Rust reaction. Track live
biomass, turnover, ammonium return and active organic transfers by
origin. Recycled N keeps its label. Check every source total and
reconstruct every stock each day within 1e-10 mg N/g initial residue.

[Assay results](assay.csv) give days 7, 14 and 30. N stocks and
cumulative uptake are mg N per g initial residue except total N in
percent. Respiration is cumulative mg C per g initial residue.
Live soil N equals native plus fertilizer N. Gross soil uptake can
count the same N again after turnover. For example, high-dose stems
without delay take up 3.007 mg soil N/g cumulatively, retain 2.219
in live biomass and send 0.394 to active soil N. Another 0.394
returns to the mineral pool over the interval. Only live biomass
holds soil-derived N on the surface in this variant.

## What the assays resolve

With ammonium fertilizer, full access, fast C share 0.39 and fast N
share 0.71, the stem response is sensitive to the establishment time.

| Lag | Stem N remaining, low → high (%) | High minus low (points) | High-dose live soil N on day 7 → 30 (mg/g) | All N endpoints within ±50% |
| --- | ---: | ---: | ---: | ---: |
| Observed | 93.4 → 108.3 | 14.8 | unavailable | |
| 0 | 152.3 → 168.0 | 15.7 | 0.657 → 2.219 | 4/6 |
| 7 | 139.8 → 151.8 | 12.0 | 0.275 → 1.828 | 6/6 |
| 14 | 127.1 → 135.3 | 8.2 | 0.161 → 1.432 | 6/6 |
| 28 | 111.9 → 115.5 | 3.6 | 0.088 → 0.958 | 6/6 |

Longer delays bring stem stocks closer but flatten the response.
At 14 days giving both fractions equal C:N improves the high-minus-low
response of the mixture from +21.8 to +35.8 points (observed +42.7)
and leaves from −0.9 to +10.2 (observed +12.2). These changes still
leave the tracer discrepancy.

| Material | Estimated transfer low → high (mg N/g residue) | Modeled live soil N low → high (mg N/g remaining) | Modeled live fertilizer N low → high (mg N/g remaining) |
| --- | ---: | ---: | ---: |
| Stem | 0.89 → 3.44 | 1.16 → 1.65 | 0.96 → 1.65 |
| Mixture | 1.21 → 5.05 | 2.17 → 4.75 | 0.98 → 4.75 |
| Leaf | 0.54 → 3.04 | 2.33 → 7.65 | 1.07 → 7.65 |

This comparison uses lag 14 and fast N 0.71. Table 3.6 estimates
transfer via isotope dilution. It cannot be treated as an exact final
stock. For instance the high-dose stem estimate of 3.44 mg/g exceeds
the mean final total concentration of 3.0 mg/g. Do not calibrate a
retained pool to that number.

For a direct contrast, compare fertilizer N in the mixture relative
to leaves within the same dose. Common label enrichment and duration
cancel assuming no isotope discrimination and equal recovery. Figure
3.5B gives about 3.2/1.9 = **1.68** at high dose. The model gives
**0.62** per remaining mass and **0.72** per initial mass. With ample
ammonium all microbial demand is met from that ion. Released straw N
enters nitrate and is bypassed. The live fertilizer ratio per initial
mass therefore follows processed C, approximately
(109 × 3.8 × 0.237)/(41 × 9.9 × 0.338) = 0.72. This also explains
why changing the fast N share alone has no effect on this ratio.

[Scores](scores.csv) test both donor forms, 100% or 1% daily access,
two fast N shares and four lags. Restricting ammonium access to 1%
brings the ratio to 0.87 per remaining mass. The nitrate sensitivity
with 1% access and fast N 0.71 reaches 1.13 at high dose but still
reverses the low-dose comparison. The low-dose graph readings are
small and less precise. These are diagnostic contrasts, without
independent measurements of the evolving NH₄ and NO₃ split.

## Complete histories and reproduction

Rust 4c071f80a10300f3a75e9056e3267769df7aa243 and Forest fixtures
4c46152ccd91a7de8a55fc417b9dbc20814c527e via replay_wq. The tracer
is confined to the closed assays. The [release histories](history.csv)
test the growth change on annual and silage p1 OFE 1, 2005–07, with
the [example composition](../20261212_surface_implementation/surface.toml)
and full access. These are sensitivity tests without measured harvest
targets. Fluxes are kg of the named element per local ha.

| Lag | Annual harvest N | Silage harvest N | Annual surface uptake N | Silage surface uptake N |
| --- | ---: | ---: | ---: | ---: |
| 0 | 12.798 | 12.008 | 26.864 | 26.023 |
| 7 | 13.190 | 12.389 | 21.588 | 20.436 |
| 14 | 13.609 | 12.749 | 19.034 | 18.003 |
| 28 | 14.130 | 13.197 | 15.995 | 15.204 |

Largest daily harvest differences for every nonzero lag occur on
2006 Julian day 227. At 14 days annual harvest rises from 1.869862
to 2.310022 and silage from 2.023916 to 2.428568. Period surface
respiration rises from 1150.390 to 1224.755 and 1005.068 to 1080.196
kg C/ha respectively. A harvest-only calibration would miss that cost.

From the Rust root use a fresh destination.

```sh
pkg=docs/work-packages/20261212_surface_establishment
work=$(mktemp -d)
python3 "$pkg/run.py" ../wepp-forest "$work/check"
python3 "$pkg/check.py" "$work/check"
for file in assay history scores
do
    cmp "$pkg/$file.csv" "$work/check/$file.csv"
done
```

Five focused tests passed. The [checks](check.py) compare earlier
untagged controls, verify unaffected substrates and compute contrasts.
Two scratch builds reproduced all three files. Each zero-lag history
matched the original daily, budget, surface and layer C outputs byte
for byte. All eight histories passed the audits. Maximum absolute
surface residual was below 2.28e-13 kg/ha. No production changes.

**Next action** Test preferential recycling of newly released residue
N before external mineral uptake, alongside measured mineral speciation
or a bounded nitrification sensitivity. Check both tracer contrasts,
dose responses and respiration before introducing a lag parameter.
