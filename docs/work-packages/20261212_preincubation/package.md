# Can the starting biomass and dissolved N explain the wheat tracer?

**Decision.** Keep the changes in the Rust incubation experiments. Starting
biomass explains much of the day-one signal. Neither the starting allocations
nor a delay through dissolved organic N (DON) reconcile the subsequent
biomass, mineral and washed organic measurements. Keep the production
executable, Forest and carbon transport unchanged.

Based on Rust 16d0a23 and [the preceding litter tests](../20261212_litter_supply/package.md).
Pinned openWEPP ce22bcd had no matching microbial or DON routine.
Forest 4c46152c supplies the underlying archive and hillslope fixtures.
All masses below are mg N/kg dry soil unless specified. Label denotes
fertilizer-derived N inferred from isotope enrichment.

## What was measured before straw addition?

[Qiu et al. (2015)](https://doi.org/10.1080/00103624.2015.1044112)
pre-incubated the nitrate-treated soil for two weeks before adding
straw. See [Tables 2–3, methods and Figures 3–5](https://iarrp.caas.cn/en/docs/2021-07/20210709144816727926.pdf).
For each pool we multiply concentration by (atom percent in fertilized
soil − control) / (60.21 − control). The reported means imply

| Day-zero pool | N | Atom % | Control atom % | Label |
| --- | ---: | ---: | ---: | ---: |
| Nitrate | 92.9 | 48.59 | 0.35 | 74.866 |
| Ammonium | 1.3 | 1.18 | 0.69 | 0.011 |
| Washed organic residue | 1,000 | 0.41 | 0.37 | 0.668 |

The recovered total of 94.6 exceeds these components by **19.055**.
This is a difference between measurements. Its chemical identity is
unknown. In particular, the washed isotope excess of 0.04 percentage
points is the size of the reported standard error on the treated mean.

The authors washed the organic residue after mineral extraction.
Biomass came from fumigation-extraction and DON from unfumigated
extracts. Neither has a day-zero measurement in Figures 3–4. Their
first samples were taken on day one. POM was measured separately by
sieving. Adding all four assay values as independent stocks could
count the same N twice.

[Opening alternatives](openings.csv) assign the same inventory to all
three doses within each scenario. In every case the unused part of
94.6 stays outside the reacting pools. The physical N budget covers
only pools with an assigned carrier.

* **empty** reproduces the earlier zero-live control plus a passive
  washed starting stock.
* **nested** moves 60 N and the entire 0.668 label out of washed residue
  into live biomass. This favors a fully nested interpretation.
* **separate** uses 60 live N with 12 label outside the washed stock.
  These are approximate first-day proxies, leaving 7.055 label unassigned.
* **dissolved** also initializes 6 DON with 0.6 label using the same
  first-day approximation. This leaves 6.455 unassigned.

At low straw, base chemistry, standard turnover and immediate return,
predicted day-one live label rises from 0.42 in empty to 11.74 in
dissolved. Proximity to the day-one observation follows from the
initialization and supplies no independent validation.

## What does the model do with that nitrogen?

The [isolated Rust core](../../../tools/preincubation.rs) follows all three
wheat doses for 56 days. It compares the prior coupled transfers (base)
and the nitrogen-limited split with direct use of donor N (split_net).
Both retain C:N 8 and the prior 44% residue C, 0.95% N, 80 mm oxidation
geometry, 18 °C and 50% water-filled pore space. The paper reports
43.3% straw C and jar density 1.3 g/cm³. The existing geometry and
composition keep the comparison with prior simulations controlled.

Each day the opening live N and label turn over proportionally at
0.05 or 0.10 times the temperature and moisture response. Half goes
to nonliving organic N with no further decay during this assay. The
other half either reaches ammonium immediately or enters DON. In the
delayed runs, opening DON releases 1 or 1/7 of its stock per day before
growth, so a new addition waits at least one day. In the immediate
case opening DON clears on day one. This isolates one possible source
of DON. There is no soluble input from native organic matter or litter
and no leaching. Live C turns over into the unresolved ledger. Neither
mobilization nor stabilization of that C is implied.

[Endpoints](endpoints.csv) contain all 144 runs. Washed minimum includes
the assigned nonliving stock and retained turnover. Maximum adds all
surviving live label. The range represents uncertainty in what washing
recovers. Mineral and loss columns track label. Loss includes simulated
denitrification and volatilization. The paper measured N₂O alone.
The [dose differences](contrasts.csv) subtract low from high.

### High straw, 5,000 mg added C/kg

With the dissolved initialization and standard turnover, the main
responses are as follows. All columns except DON total are label.

| Path and delay (days) | Live 14 | Live 56 | Mineral 56 | Washed 56 range | DON total 56 | DON label 56 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Observed | ~24 | ~18 | 0.4 | 73.3 | <7 | No reported signal after day 14 |
| Base 0 | 49.46 | 30.90 | 11.40 | 42.66–73.56 | 0 | 0 |
| Base 1 | 49.77 | 30.95 | 10.72 | 42.85–73.79 | 1.37 | 0.57 |
| Base 7 | 51.30 | 30.77 | 6.99 | 43.46–74.23 | 10.79 | 4.48 |
| Split net 0 | 14.68 | 5.28 | 63.31 | 11.48–16.76 | 0 | 0 |
| Split net 1 | 15.16 | 5.50 | 62.71 | 11.83–17.34 | 1.07 | 0.10 |
| Split net 7 | 18.17 | 6.94 | 58.48 | 14.15–21.09 | 8.35 | 1.07 |

Across the 24 high-dose base cases the lowest day-14 live label was
30.33. Across 24 high-dose split cases the greatest possible washed
label was 24.49. The closest mineral result (base, empty, 0.05,
seven-day delay) was 0.487, with 48.13 in live biomass at day 14
and 4.23 as DON label at day 56. The missing reported DON signal has
no quantitative detection limit here. Treat it as a qualitative check.

## Separating gross turnover from label recovery

[Shindo and Nishio (2005)](https://doi.org/10.1016/j.soilbio.2004.07.027)
used isotope dilution to estimate remineralization of nitrate-derived
N after straw addition. Their flux declined from 0.71 to 0.55 to 0.29
mg N/kg/day at days 7, 28 and 54. This measures mineral return, only
one destination of gross microbial turnover. The [daily profiles](profiles.csv)
separate those fluxes. At high dose with the dissolved start and immediate
return, base gives 0.63, 0.90, 0.60 and split net gives 0.25, 0.20, 0.10.
The comparison checks timing and scale across studies. Different soils,
doses and histories preclude a calibration or a matched validation.

A separate [recovery calculation](recovery.csv) uses the interpolated
[measured high-minus-low live label](../20261212_litter_supply/biomass.csv).
Under equal starting conditions and a common turnover fraction, the
starting stock cancels from the difference once the observed live series
is supplied. Summing proportional loss from daily opening differences
and retaining half gives **8.08** outside living biomass. Full inclusion
of surviving live label in both treatments raises predicted washed
difference to **15.08**, against **53.4** measured. Even recovering all
high-dose live label and none at low dose yields only 26.08.

Final total label recoveries differ across destructive samples (99.0
high and 95.1 low versus 94.6 initially). Scaling both final washed
means to 94.6 gives a sensitivity target of 50.25. Doubling turnover,
retaining 100%, and including living biomass only at high dose can
reach 50.32. Full retention eliminates this pathway's mineral return.
Those joint assumptions have no independent support. The difference
alone cannot establish an additional sink.

## Verification and next test

From the Rust root, use a new output directory.

```sh
work=$(mktemp -d)
python3 tools/replay_preincubation.py "$work/tracer"
python3 tools/replay_litter.py ../wepp-forest "$work/cores"
python3 tools/replay_litter_decks.py ../wepp-forest "$work/decks"
cargo test --workspace --locked
cargo build --release --locked
```

The first command after setup writes the five evidence tables and a
full daily file. Eight probe tests passed. All 8,064 daily transitions
closed total assigned N, fertilizer label and tracked C within 1e−9
in assay units. The Python replay independently checks live, retained
and dissolved label transfers. Six empty-start controls reproduce prior
live, organic and mineral label within 1e−6 after deducting starting
washed label. The earlier incubation tables and eight pesticide-treated
hillslope summaries reproduced byte for byte. Workspace tests passed
(272 passed, one ignored) and the release build succeeded.

Next compare total nitrate and its isotope dilution through time
(Figure 2) with gross mineralization measurements from matched soil
and straw treatments. Distinguish native N release, immobilization and
recycling before introducing another retention pathway. Keep the
unassigned measurement difference unavailable to reactions.
