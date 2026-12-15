# Blackwood channel erodibility by stream order and contributing area

**Completed.** We tested increasing bed armoring downstream by reducing
channel erodibility K as corrected upstream drainage area increases.
The tenfold gradient reduced export between storms by 55% but dropped
the validation count within ±50% from 10 to 5 of 17. Stream order and
area produced the same event classifications in both decreasing trials.
Retain uniform K as the reference for the next experiment.

## What the hypothesis explains

| Downstream change in K | Training hits | Validation hits | No hillslope runoff¹ | Two largest floods | All-day bias |
| --- | ---: | ---: | ---: | ---: | ---: |
| Observed | — | — | 177 t | 5,228 t | — |
| Uniform | 5/19 | 10/17 | 1,463 t | 473 t | +7.4% |
| Area, ÷3.16 | 4/19 | 8/17 | 961 t | 438 t | −17.5% |
| Area, ÷10 | 4/19 | 5/17 | 664 t | 421 t | −31.9% |
| Order, ÷3.16 | 4/19 | 8/17 | 943 t | 437 t | −18.5% |
| Order, ÷10 | 4/19 | 5/17 | 643 t | 420 t | −33.0% |

¹ Validation totals in metric tonnes. The column covers the 1,729 days
outside observed events with zero hillslope surface runoff. USGS 10336660
measures suspended load. WEPP reports total outlet export. All-day bias
covers all 2,464 validation days.

The moderate decline restored the 9 April 1989 event to the band but
pushed three events below 50% of observed, starting 21 April 1986,
6 May 1991 and 22 May 1991. The stronger decline lost three more events
starting 14 May 1986, 25 April 1987 and 8 May 1987. The last reached
49.8% with the area rule. [All predictions](events.csv) use the same
windows and observed loads.

The [uniform 19 Pa reach histories](sources.csv) show why this tradeoff
is plausible. Fourth-order channels supplied 30.9% of gross channel
detachment between storms on days without hillslope surface runoff,
36.7% during all validation events and 56.3% during the two largest floods.
These shares exclude incoming hillslope mass. The two floods already
had a large shortfall in hillslope supply and discharge.

The [reverse controls](scores.csv) increased K downstream. The training
ranking favored the tenfold increase by area with 9/19 events in range,
winning the tie with order on median absolute log ratio. It scored 8/17
in validation, with a +104% all-day bias. Event count alone is a poor
basis for adopting a spatial rule here.

## Design and reproduction

The earlier [corrected Bieger study](../20261214_blackwood_widths/package.md)
supplies the rock25 hillslope histories, 19 Pa routing deck and original
detachment trace. All nine Rust runs use the same 586 passes and 306
channel geometries. We changed K in both channel inputs in scratch.
Discharge and peak series matched, both channel water reports were
byte-identical and the uniform outlet replay matched the prior file
byte for byte. These are Rust sensitivity runs. The earlier native
comparison applies to the uniform baseline only.

* [Coefficients](coefficients.csv) use normalized stream order or log
  upstream area, scaled from 0 to 1 across the network. For a downstream
  decline, weights are 10 raised to −0.5 or −1 times this coordinate.
  Reverse controls use the opposite sign. Divide by the length-weighted
  mean weight and multiply by 1e-6. This preserves the mean per metre
  while redistributing erodibility. The half and full decades are
  sensitivity contrasts based on the prior uniform decade experiment.
  They are not measured material properties. The full area rule runs
  from 1.398e-6 at 0.0495 km² to 1.398e-7 at 28.8873 km².
* [Daily outlet values](daily.csv) are kg. Warm-up was 1980–81,
  training 1982–85 and validation January 1986 through 29 September
  1992. These dates have been examined in prior studies. The scores
  include the largest daily change and full 4,749-day total for each
  trial. The full area decline reduced export by 24,249 kg on 18 June
  1982, its largest daily change.
* From Rust `20c1661b8a0c6e6513a010e713e9131e36616aa5`, run
  `bash docs/work-packages/20261214_blackwood_erodibility/run.sh /path/to/width-workspace`
  with the prior runner's scratch directory containing `rust/t19` and
  `trace/t19/log`. [Checks](check.py) reconstruct all 324 event scores
  and verify the coefficient gradients and mean.

**Next test.** Separate resistance to initiating motion from the rate of
detachment after motion starts. Hold K fixed and test a downstream
increase in critical shear against uniform shear controls. Require
improvement between storms without further reducing flood loads.
