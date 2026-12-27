# Native Forest decision review

27 December 2026 UTC · [D5 surface ice](README.md) · [Compiled branch checks](native.csv) · [Extraction script](native.py)

The [campaign reference](../package.md) for native hydraulics is Forest `86924d1f7728f2d5676e8e0584d0e38326ce1508`. The [earlier winter investigation](../d5_sensitivity/winter.md) also cited `b96bfced25b7388e930100693f5549df93375a99`. Both have a similar thermal branch. They differ from the experimental Rust daily winter gate.

## What the native code can see

At the campaign reference, trace an unflagged first fine cell with no frost front and no separated layers.

1. [CONTIN](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/contin.for#L876-L878) tests snow, minimum temperature and front depth. It has no separate surface-ice term here. Once in [WINTER](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/winter.for#L335-L340), ice of at least 0.010 mm can trigger the hourly frost calculation. The Rust daily decision can also activate on that ice alone.
2. [FRZNG](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/frzng.for#L132-L162) can spend 3,600 seconds freezing ponded water. That transfer increments SLSIC. The loop at line 237 that advances the soil front requires time left in the hour. [WATDST](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/watdst.for#L496-L504) can report zero front for an unflagged profile. The [5 mm fallback](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/frostn.for#L727-L729) requires a nonzero first-cell frost flag.
3. [FROSTN_HOUR](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/frostn.for#L642-L710) selects a process from the depth summary and heat fluxes. The selection block has no SLSIC input. Zero front with positive net heating selects 0, so neither MLTTP nor MLTBTM runs. Branch 3 would normally expose both interfaces. The campaign reference uses a strictly positive front for the single-layer branch. The [other winter reference](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/frostn.for#L630-L675) requires more than 1 mm. Both exclude exactly zero.

## Scope of the comparison

The script reads each pinned blob with Git and compiles just its unmodified fixed-form decision block in scratch with GNU Fortran. The input wrapper supplies zero upper and lower thaw depths, front depth in m and QHTOUT and QDRY in W/m². Both versions return 0 for a zero front at +35 and +2.5 W/m², also for +35 and zero. They return 3 with a 5 mm front and 1 for a zero front under net cooling. Supplying the original Cedar February 10 hour 13 fluxes (+11.972 and +2.559) at zero front returns 0 too.

These checks establish how the selected code behaves when presented with the specified inputs. They do not reproduce the entire native hour, prove reachability in a native deck or establish a native watershed effect. The synthetic synchronized driver has no matching native execution mode. The native tree was read only. Any native change needs its own production-routine reproduction and review.
