# Mineral fate during loss and return of mobile water

**Archived research.** [Sediment recovery](../../backlog/20261222-sediment-recovery.md)
is a separate scientific question outside the hydrology campaign.

Started 22 December 2026 from e67f5147.
[Original pulse results](../20261222_coupled_pulses/decision.md) ·
[Water and forcing](../20261222_coupled_pulses/methods.md).
Manual scratch experiment only. Leave production and mesh selection unchanged.

## Protocol before results

1. Share the preceding solver's actual water transfers, contact and clock.
   Replay strips 201 and 256 of the 256-strip short 1641 pond case
   independently with their original incoming water and five-class loads.
   Check the passive case against the prior trace before propagating
   changed suspension between strips.
2. Contrast passive transport with proportional transfer of well-mixed
   mobile suspension to depression storage or to a stranded surface
   inventory on direct infiltration. When held water enters soil, strand
   its share of captured material. No mineral enters the soil with water.
   Keep W06 settling and local detachment. Settled material stays put.
3. Test no release, release of captured material only and release of both
   inventories when an empty mobile stock becomes positive at successive
   step ends. Also test complete release on immediate refill within one
   step to expose any dependence on the order of splitting. Transfer only
   material present before accepting the new parcel. No fitted cap or
   small-water cutoff. Treat these rules as sensitivity tests.
4. Repeat the two pulses with local erosion on and off. Use both
   profiles, no-loss and isolated loss controls, short and long gaps,
   a disconnected wet patch, and independent spatial and temporal
   sweeps focused on the 1641 short pond case. Keep the four-transit
   observation tail. Record throughflow, stocks, timing and the previous
   particle-to-water volume diagnostic.
5. Require unchanged water and no-loss responses, nonnegative finite
   stocks and closure to 10⁻⁷ relative by source and class. Compare
   complete export and deposition histories through refinement.
   Keep the choice of release law open pending independent evidence.
   Leave P11, A06 and held decks separate.

## Result

Completed 22 December 2026. **Selection held.** Proportional retention
eliminated concentrated outlet transfers in these trials. Immediate
release produced extreme concentrations within the slope. Keep
retention as a reference and test release over finite contact under
available transport capacity. [Decision](decision.md) ·
[Offline comparison](fate.html) · [Reproduction and tables](methods.md).
