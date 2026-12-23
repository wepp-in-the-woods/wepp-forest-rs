# A surface reference for lateral conductivity

December 23, 2026 · [S12](../../package.md) · [Conductivity controls](README.md) · [Literature](../literature.md)

The proposal connects the management-adjusted surface conductivity
to a deep value. The curve applies directly to lateral saturated
conductivity. It replaces the ratio-based calculation in a scratch
build for H417 and H572. **The three watershed controls use the
unmodified executable.** No outlet score is attributed to the curve.

## Where the surface value comes from

In the [7778 writer](methods.md#identify-the-source-of-the-step),
WEPPcloud assigns the lookup's `avke` to the conductivity of the upper
horizons. All 2,335 Blackwood OFE headers have eight fields.
The [7778 parser](../../../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/soil.rs)
sets the omitted ninth field `avke` to zero. Reading that field would
lose the intended reference. Use the top mapped soil conductivity
at initialization. On the eight OFEs without a cover replacement,
this uses the original upper value. Time-varying cover policies in
other soil versions would require a separate decision.

Define $S$ as the top mapped vertical conductivity and $B$ as the
deepest mapped soil conductivity. $B$ excludes the restrictive bed.
Using a single deep reference keeps the curve continuous across soil
horizons. This choice gives the deepest soil a role throughout the
profile. Both quantities are in mm/h here.

$$
K_h(z) = A_d B + (A_s S - A_d B) e^{-z/\lambda}.
$$

For a layer with bounds $a,b$ in mm, the [scratch implementation](curve.sh)
uses the exact mean

$$
\overline{K_h} = A_d B + (A_s S-A_d B)
\frac{\lambda}{b-a}(e^{-a/\lambda}-e^{-b/\lambda}).
$$

The proposed run-file layout groups the switch with the parameters.
It is **design only**. The scratch script fixes the values below and
the current run-file reader does not accept this table.

```toml
[inputs.anisotropy]
use_internal_anisotropy = true
surface_ratio = 25.0
deep_ratio = 1.0
decay_length_mm = 200.0
```

## Predicted changes before running the model

[Mapped layer means](curve-layers.csv) · [Full-column changes by area](curve-area.csv)

| Interval, mm | H417 OFE 2 reference | H417 trial | H572 OFE 1 reference | H572 trial |
| --- | ---: | ---: | ---: | ---: |
| 0–100 | 1,500 | 1,276 | 996 | 1,202 |
| 100–200 | 1,500 | 951 | 996 | 769 |
| 200–400 | 11,250 | 694 | 100.8 | 426 |
| 400–600 | 11,250 | 540 | 100.8 | 220 |

All entries are lateral saturated conductivity in mm/h. The value
at exactly 200 mm on H417 is 836 mm/h. A modeled layer averages over
depth, so neither adjacent layer takes that point value.

Integrating through the entire mapped column gives saturated lateral
transmissivity. On H417 OFE 2 it falls from 4.800 to 0.470 m²/h.
On H572, including its deeper layers through 1,000 mm, it rises from
0.280 to 0.379 m²/h. At H572 the existing ratio is already 1 on the
source material crossing 200 mm. The surface influence extends farther
down under the proposed curve.

All 808 shallow OFEs lose transmissivity. Of 1,527 deeper OFEs, 952
lose it and 575 gain it. Those 575 occupy 25.84% of the modeled basin.
On 22 OFEs (0.52% by area), $A_s S < A_d B$, so lateral conductivity
**increases with depth**. A severe treatment reducing $S$ could cause
more profiles to behave this way. This is a property of the proposed
equation. There is no evidence here to justify clamping the endpoints.

## What happened over 46 years of weather

[Two-hill results in m³](curve-flows.csv) · Scratch distributed Rust at
[4587bff7](../../package.md#reproducing-the-model-revisions), using the
same calibrated inputs from January 1980. Totals exclude 1980–81.

| Hillslope and window | Reference lateral | Curve lateral | Reference surface | Curve surface |
| --- | ---: | ---: | ---: | ---: |
| H417 · November 8, 2002 | 19,462 | 1,854 | 2,533 | 2,263 |
| H417 · November 6–12 | 45,354 | 13,387 | 2,533 | 2,263 |
| H417 · Following 21 days | 1,077 | 26,687 | 0 | 0 |
| H417 · April–July, all years | 5,455,521 | 5,019,825 | 1,856 | 461,456 |
| H417 · Full scored record | 11,202,192 | 9,838,732 | 26,612 | 752,014 |
| H572 · May 19, 2005 | 143 | 169 | 0 | 0 |
| H572 · Full scored record | 323,885 | 325,258 | 830 | 830 |

On H417 the curve delayed much of the November pulse. Outside the
20 largest observed November–December flood weeks, total delivery
actually rose from 1.455 to 1.529 million m³. Across all scored dates
the surface share rose from 0.24% to 7.10%. H572 behaved differently.
Its May 19 pulse strengthened while full-record total delivery rose
only 0.41%. These are hillslope exports with no local flow observations.

A smoother profile alone gives no assurance of better watershed timing.
A future comparison should separate the shape of the profile from the
large change in its integral. Compare profiles with matched column
transmissivity before fitting the decay length. Check the response to
cover changes separately before using the same parameters on treated
and untreated slopes.

## Reproduce the scratch comparison

Use the [same archived inputs](methods.md#manual-reproduction) and
the original `drainage/mapped.csv` from the [mapping check](../methods.md).
Run from the repository root with the same variables as the main
experiment. The [analysis](curve.py) checks the integral independently
over each column and compares the two scratch profiles with their
calculated layer means. Only the lateral property changes after layer
construction. The vertical soil properties, weather, channel, snow
and sediment equations are unchanged. Altered water storage can still
affect subsequent infiltration and percolation.

```sh
bash "$g/curve.sh" "$w" "$t"
"$p" -B "$g/curve.py" "$w" "$t" "$t/results"
```
