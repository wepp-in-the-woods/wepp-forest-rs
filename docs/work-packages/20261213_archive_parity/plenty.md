# FRSOIL skips the second frozen layer after a shallower OFE

**Held for Forest repair.** The current OFE's soil, crop, ice and
geometry must determine its frozen conductivity. Another OFE's last
heat calculation cannot decide whether to use unfrozen conductivity.

[Symptomatic Plenty P8](../../../diagnostics/hillslopes/cloud/sy/symptomatic-plenty/wepp/runs/p8.run)
and [P17](../../../diagnostics/hillslopes/cloud/sy/symptomatic-plenty/wepp/runs/p17.run)
are inventory 1458 and 1467. Both use Dayton 2 SE WA weather, four OFEs,
soil 7778, KSFLAG 1, management 98.4, initial saturation 0.75, a
0.01 mm/h restrictive layer and hourly balance. Stage the archived
sidecars including the empty `wepp_ui.txt`. No chemistry is requested.
Run 1990–2010 in order with Forest `d4fde907ed61838e5b1c88cd76497b2472f9912f`
and Rust `9fdc688aaefef44c04ffe7578b9a6ddbd71c6c56`.

## First failure

On 1990/357 at hour 24, P8 FROSTN locates the lower front for OFEs
1 through 4 in layers 2, 2, 2 and 1. The last call uses a depth of
46.9761901 mm. In Forest `src/cpfrst.inc`, LNFRST is a scalar in
COMMON /PFRST/. FROSTN writes it at `src/frostn.for:388` before
the hourly updates. The next day's SOIL calls FRSOIL before WINTER.
At `src/frsoil.for:83`, every layer below LNFRST gets the unfrozen
conductivity without inspecting its ice.

On **1990/358, OFE 1**, the P8 front is 113.480769 mm deep. The
second 100 mm layer has 2.18478357 and 1.02788431 mm of ice in
its first two 10 mm cells. Both exceed the existing FRSOIL ice
criterion. P17 has 2.11601402 and 1.33106566 mm in the same cells.

The [scratch observer](plenty_trace.diff) calls production FRSOIL
twice. First it uses LOCATE on this OFE's FRDP, then restores the
incoming index and runs the original call. Only the latter supplies
SOIL. At each date below the index changes from 1 to 2 for the
controlled call. All other inputs stay fixed.

| Deck | OFE 1 date | FRDP (mm) | Original layer 2 SSCV (m/s) | Local layer 2 SSCV (m/s) |
|---|---|---:|---:|---:|
| P8 | 1990/358 | 113.480769 | 8.99999941e-6 | 5.19856647e-9 |
| P17 | 1990/358 | 115.385443 | 8.99999941e-6 | 7.71179298e-9 |
| P8 | 2009/350 | 166.895509 | 8.99999941e-6 | 7.10019821e-9 |
| P17 | 2009/350 | 166.897327 | 8.99999941e-6 | 7.28910798e-9 |

For an independent check, use the ten ice depths printed in metres.
Each cell is 0.01 m thick. For ice above 0.001 m, use the greater
of the crop floor (unfrozen K times 1e-5) and
`2.64860137e-6 * (1 - ice / (0.01 * 0.384817034))^(3 + 2 * 3.58552241)`.
Other cells use unfrozen K. Divide the layer thickness by the sum of
cell thickness divided by cell K. For P8 this gives 5.198574e-9
and 7.100202e-9 m/s in double precision on the printed inputs.

## Runoff on the unmodified histories

The largest daily runoff differences occur on OFE 1 on 2009/350.
On 2009/349 P8 has 20.40 mm of snow water and 103.97 mm of profile
water in Forest, versus 20.400002 and 103.97279 mm in Rust. On day 350
both receive about 11.02 mm of liquid. Before the storm the P8
suction terms agree within 0.00000002 m. The respective infiltration
conductivities are 4.08521883e-9 and 3.1730867e-9 m/s.

| Deck | Forest (mm) | Rust (mm) | Absolute gap (mm) | Forest sum (mm) | Rust sum (mm) |
|---|---:|---:|---:|---:|---:|
| P8 | 4.114054 | 4.7330194 | 0.6189654 | 320.185702976 | 322.54577397 |
| P17 | 3.137843 | 3.7246737 | 0.5868307 | 268.880317863 | 270.961826071 |

Each sum spans 30,680 OFE-days and counts routed water more than
once. See [output precision](package.md#baseline-coverage-and-results)
and the [12 fields per deck](melt_impact.csv). The controlled calls
establish the conductivity error. Quantifying its contribution to
runoff requires a full replay after repair.

## Reproduce the hold

Run the [replay](plenty_trace.sh) from the Rust repository root.
Supply a Forest clone containing the revision above. Both source
trees are extracted into a new directory. The script checks the
first differing vertical conductivity in each history, compares
WAT and ELEMENT byte for byte and verifies all 24 metric rows.

```bash
work=$(mktemp -d)
bash docs/work-packages/20261213_archive_parity/plenty_trace.sh "$work/pair" ../wepp-forest
```

The [scratch Rust check](plenty_rust.diff) reads the four sets of
layer thickness, unfrozen conductivity, crop factor, Saxton parameters
and fine ice depths from the native observer. Rust
`Frost::conductivity` evaluates the current profile's cells.
All four layer 2 results matched the controlled native calls exactly
as `f32`. Both decks passed the byte and metric comparisons.

The next Forest work-package should remove FRSOIL's dependency on
another OFE's last front. Use the current layer's fine ice as the
physical check, preserve the unfrozen path for ice-free layers and
test independence from call order. Retain the existing conductivity
law. Check both full histories and the archive after repair.
