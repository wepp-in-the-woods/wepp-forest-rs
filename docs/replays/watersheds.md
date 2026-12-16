# Watershed comparisons

[Comparison index](README.md) · [Current CLI](../user-guide.md)

These results apply to the revisions identified below. Run commands from the repository root.

- [Subtle-shipowner watershed](#subtle-shipowner-watershed)
- [Fractious-injustice watershed](#fractious-injustice-watershed)
- [Palouse harvest daily channel peaks](#palouse-harvest-daily-channel-peaks)

## Subtle-shipowner watershed

The local WEPPcloud archive has 37 hillslopes feeding 15 channels in their original left, right and top slots. The replay verifies the SHA-256 manifest of 316 source files, recreates all 37 binary passes with the dated Forest hillslope executable at `b96bfced`, and runs its matching watershed executable. Supply the original archive with `--source /path/to/wepp/runs` when it is outside the default `/wc1/runs/su/subtle-shipowner/wepp/runs`.

```sh
python3 tools/replay_subtle_network.py ../wepp-forest /tmp/subtle-network-new
```

Rust `pass-boundary` reads 202,723 distinct hill, receiving element and date combinations over 1986–2000. The replay compares each surface volume against the corresponding single-OFE WAT runoff depth times area, using WSHPAS's 1 mm surface-event threshold. There are 857 positive handoffs. The largest difference from the printed WAT fields is 0.001144 m³ on 1996 day 38 for hill 27 feeding element 41. The dated watershed produced 5,479 outlet dates, 3,101 positive daily volumes and 3,716.32 kg summed daily printed sediment. The boundary CSV contains the direct hillslope contributions to each element.
The watershed command routes all 15 channels, carrying timestep discharge,
soil drainage and five sediment classes through the confluences. With dated
Forest passes, Rust preserves every outlet date and every positive printed
sediment-export date. The producer loop records the first unsupported
management schedule separately for each Rust hillslope pass.

### P1 winter-wheat herbicide disposition

**Corrected in Forest `9bc732337`.** In the third simulation year (1988),
yearly scenario 6 plants winter wheat on day 274. Its herbicide date, day
115, passed while scenario 5 was active. The former `src/ptgra.for` guard skipped growth on
every day later than a nonzero herbicide date, including days after the new
wheat planting. The guard was present in the initial tracked version
(`c70bad57b`, 2020) and reproduces at `b25af23d8`. Rust now accepts annual herbicide schedules and tracks termination through the next planting.

To reproduce, stage two copies of the Subtle Shipowner P1 inputs listed in
`tools/replay_local.py`, each with sibling `runs/` and `output/` directories.
Keep the archived management in the first copy. In the second copy's
`p1.man`, change only yearly scenario 6's residue management option from
1 to 6 and remove its following herbicide date (115). Keep scenario 5's
day-115 treatment in both. Run the same `b25af23d8` hillslope executable
with `wepp_hill < p1.run` from each `runs/` directory.

| Observation on P1, OFE 1 | Archived management | Scenario 6 control |
| --- | ---: | ---: |
| Nov 15, 1988 canopy cover (%) | 0.000 | 23.062 |
| Nov 15, 1988 live biomass (kg/m²) | 0.000 | 0.050 |
| Dec 29, 1988 runoff (mm) | 1.781 | 1.683 |

Both runs finish all 5,479 days. The first differing printed daily water
record is day 288 of 1988. Corrected Forest produces identical water, element, outlet and pass files for both schedules. Rust matches all 5,479 daily, 395 element and 37 outlet keys against corrected Forest and generates the binary pass. On November 15 it gives 23.0622% cover and 0.050477 kg/m² biomass. On December 29 it gives 1.683344 mm runoff. The largest remaining daily runoff difference is December 11, 1995, at 4.679610 mm in Rust and 4.996750 mm in Forest. [Forest work-package and model references](https://github.com/wepp-in-the-woods/wepp-forest/blob/9bc732337/docs/work-packages/20261211_annual_herbicide_replant/package.md)

## Fractious-injustice watershed

The original Pullman, Washington project has 145 hillslopes and 63 channels.
The replay stages 1,177 local inputs, including the archived chemical and management sidecars, from
`/wc1/runs/fr/fractious-injustice/wepp/runs` and verifies manifest SHA-256
`8b5eb8958ffdf27b645513366a039574f1195da42990545ea45ad65c6c954fb6`.
It generates both sets of hillslope passes and records producer failures
by hill. For a routing stop, `result.json` includes the actual error, the
next outlet date, and water, peak and sediment comparisons on the complete
preceding dates. The local project files stay outside the repository.

```sh
python3 tools/replay_fractious_network.py ../wepp-forest NEW_DIR --candidate-watershed /tmp/rec-fix-both
```

The dated Forest pair at `b96bfced` completed 1986–2024 with 14,245 outlet
dates at element 208, 14,192 positive daily volumes and 173 positive daily
printed sediment exports. The daily printed exports sum to 6,673,843.87 kg.
On 1992-07-19 native CHNRT entered CASE34 III at channel 11, element 156,
endpoint 11. All five downstream capacity values were at or below their
potential loads. The fifth capacity was zero. The other four capacities
were each 2.0958627e−31 lb/s. At Rust checkpoint `cb7b833` the same native
passes reached the matching stop in segment 10 after 2,391 outlet dates.
On the first date Rust routed 62.30 m³ at the outlet and Forest routed
61.30 m³. The two runs had the same 38 positive printed sediment days in
the common history. The largest daily printed export difference there was
0.07 kg on 1989-03-06. Supply `--require-complete` to make any incomplete
Rust history fail the command.

To repeat the branch measurement after staging the deck, run the dated
executable under GDB. At this binary address the count of downstream
capacities at or below potential load equals the number of particle classes.

```sh
(cd NEW_DIR/forest/runs && gdb -nx -batch ../../wepp_261207 \
    -ex 'break *0x40ef00' -ex 'run < pw0.run' -ex 'bt 3' \
    -ex 'print tcl(1:5)' -ex 'print potld(1:5)' -ex 'disable 1' \
    -ex finish -ex 'print cases' -ex continue)
```

## Palouse harvest daily channel peaks

The six-year `palouse-harvest-local-20261202` project sends hills 2, 3 and 1 into a single channel in that order. Its `chan.inp` selects the daily peak time and rate (`ichout=1`) at a 600 s routing interval. WSHCHR scans the positive-time samples first, then accepts the entering discharge if it is strictly greater. A day with zero discharge reports a peak time of 0 s.

```sh
python3 tools/replay_palouse_network.py ../wepp-forest /tmp/palouse-network-new --candidate-watershed /tmp/rec-fix-both
```

The replay verifies input manifest SHA-256 `eba24418ac0c1998040ccb4a06410b8a56beed22d26abc4f0abccdeb85f561be` from the local WEPPcloud archive, regenerates the three dated Forest passes, and compares all 2,192 days through 2013-12-31. Rust and both Forest watersheds sum to 0.27 kg in daily printed sediment. The unrounded Rust export is 0.268709 kg. On 2008-01-06 at 08:00, cold surface conditions contributed −13.81777 W/m² to a bottom thaw receiving 14.35958 W/m² from below. The signed MLTBTM heat balance increased Rust's end-of-day ice from 1.667 to 2.048 mm (Forest 2.07 mm). On the next day outflow moved from 43.69 to 46.44 m³ and loss from 10.58 to 7.73 m³, against 46.64 m³ and 7.51 m³ in both references. The largest remaining daily volume differences are 0.34 m³ against the candidate on 2012-12-10 and 0.47 m³ against the dated release on 2008-06-22. Across six years the sum of absolute outflow residuals against the candidate fell from 12.80 to 4.62 m³. On the P23 baseline the largest additional residual is 0.05 m³ on 3/344. The preceding frozen conductivity moved from 3.695e-8 to 1.389e-11 m/s, matching the candidate, while the amount of overflow from saturated soil still differs.

Palouse hillslopes 1 and 3 use the same established, uncut bromegrass management.
On January 1, 2008 the plant transfers 0.0495105 kg/m² of live biomass to
standing residue when mean minimum temperature falls below 1.1 °C. On day
139, cumulative heat crosses the 30 °C·day emergence threshold. At the
start of day 140, Rust and the dated Forest trace give 0.00127596 kg/m²
biomass, canopy fraction 0.0177048 and leaf area index 0.0421984.

Both Rust hillslopes generate six-year binary passes and preserve all 2,192
daily keys, 144 and 145 element keys, and one and two outlet events
respectively. On December 15, 2009 P1 runoff is 5.54335 mm against
5.54541 mm in Forest. P3 gives 8.33828 mm against 8.11942 mm. On that
date P3 enters GRNA with conductivity 3.07571e-10 m/s in Rust and
4.35476e-10 m/s in Forest. The largest soil-water differences are +2.03 mm
on P1 and +1.81 mm on P3 on October 22, 2008.

On February 15, 2012 at 24:00 the Palouse channel snow depth is exactly 1 mm
in Forest default REAL. At that depth FROSTN excludes snow from thermal
resistance. The candidate gives a surface temperature of −0.809505 °C and
heat flux of −283.327 W/m² over a 5 mm soil path. Both references print
2.09 mm of frozen water. The same threshold occurs in the P23 sediment
control on 3/52 hour 2 and 3/60 hour 10.

The P23 limited 2/88 replay now routes 79.70469 m³ at 0.009719603 m³/s.
Its second DETACH trial has excess 0.4695104. Holding water at the earlier
79.704895 m³ and 0.009719627 m³/s reproduces excess 0.4695545. Both trials
leave an accepted floor depth of 2952.583 ft and print 67.96 kg at the outlet.

Rust now produces all three original Palouse passes. The six-year run has
2,192 outlet keys with either producer. With Rust passes the Rust, release
and candidate watersheds each sum to 0.28 kg printed export. With Forest
passes all three sum to 0.27 kg. The corresponding Rust raw exports are
0.278467 and 0.268703 kg. The replay reports daily peak time, rate,
transmission loss, storage, signed water balance and sediment separately
for each producer/consumer pairing.

Two post-fire P1 archives exercise the V9002 saturation adjustment without
a lower conductivity limit. On January 1, 2002, incorporate-cerebrum enters
INFPAR at 4.1666676e-6 m/s and leaves at 1.5998314e-6 m/s. Rust computes
1.5998312e-6 m/s. All 8,035 daily and 1,517 outlet records match by date.
On mdobre-arcane-conformation, Forest's near-uniform melt distribution
produces a runoff event on February 13, 1991. Using Forest precision in
EQROOT and DBLEX restores that date and all 2,242 outlet keys across
1980–2024. On October 14, 1980 the Rust peak falls from 4.2883 to
2.9363 mm/h and sediment from 75.053 to 58.793 kg/m. The dated release
prints 2.935 mm/h and 58.763 kg/m.

The archived replay also compares transpiration, soil plus residue evaporation,
and deep percolation. Its `water_history` section uses millimetres over
each individual OFE. From the second day onward it sums precipitation and
runon, subtracts runoff leaving the OFE, lateral flow, evaporation,
transpiration and deep drainage, then subtracts the change in reported soil
and snow storage. This includes Forest irrigation and both models’ tile drainage when
present. Interception carry is outside these reported stores.

On May 11, 2022, P325 OFE 5 receives 2.50 mm of precipitation and exhausts
6.13828 mm of snow water. Rust routes 8.638279 mm of liquid and ends the
day with 947.1296 mm of soil water. The selected Forest reference prints
8.64 and 947.13 mm, respectively. Over six years the largest daily signed
soil-plus-snow residual on OFE 5 is +0.000308 mm in Rust and +0.020053 mm
in Forest's rounded WAT output.
