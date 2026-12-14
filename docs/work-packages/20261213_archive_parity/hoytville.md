# Hoytville 1605 corrected replay

**All 1,826 daily tile withdrawals agree at single precision.** The
first consequential error was how Rust recovered the correction for
air trapped in soil pores. The [earlier matched DRAIN runs](tile1605.md)
established that both implementations withdraw the same water for
the same inlet. Neither the wet criterion nor the pipe changed.

## Reproduce

Use [1605 and its five p2 inputs](tile1605.md#verify) unchanged. Replay
OFE 1 from 2014/001 through 2018/365 with daily balance, Hoytville
2006.2, KSFLAG 1 and no overrides. The [runner](hoytville.sh) archives
Forest `cf5f9ddac6ffef8ef74bdda574194024524b6591` and three Rust revisions.

| Run | Rust revision | Change from preceding run |
| --- | --- | --- |
| parent | `054b5c4616b990730fde66da6d10e17e9e3fdcfb` | After the Penman fix |
| air | `0f50a0ce0c40345d7e9435a90697bbf6734f2ae0` | Retain SCON's COCA |
| revised | `6950b2f151117b8617f751b9a8efaad2a9dc29a2` | Match winter and residue precision |

Run from the Rust repository with a fresh scratch path.

```bash
pkg=docs/work-packages/20261213_archive_parity
cargo test --locked --lib hoytville
bash "$pkg/hoytville.sh" /tmp/hoytville-replay /path/to/wepp-forest
```

Each Rust revision gets a separate build directory. The runner compares
the uninstrumented and observed WAT, ELEMENT and daily CSV byte for
byte. The [Forest](hoytville_native.diff) and [Rust](hoytville_rust.diff)
changes apply only in scratch. The [checker](hoytville.py) joins X
(balance entry) and I (61 DRAIN inputs) by year and Julian day.
It also compares D (native withdrawal in m) converted to single
precision mm against Rust CSV read back as single precision.

## First soil difference

Both SCON records (S) start at 1252.85913 kg/m³, porosity
0.501948059 m³/m³ and air correction 0.952060223. Before applying
the management density, Rust divided the rounded porosity by
`(2650 - density) / 2650`, giving 0.952060282. Forest keeps COCA
from `src/scon.for` line 224. Each time density changes, `src/soil.for`
lines 564–567 multiply the new pore fraction by the stored COCA.
Rust now reads this field from the same layer used for drainage.

On 2014/001 both tilled layers reached 1200.53894 kg/m³. The INFPAR
trace (V) gives porosity 0.520744979 in Forest and 0.520745039 in
parent Rust. The depth-weighted average AVPOR differed on 857 days.
The air correction alone eliminates all 857 differences.

By 2014/222 the two densities still matched at 1198.52051 and
1235.11536 kg/m³. AVPOR was 0.514896452 versus 0.514896512.
On 2014/223 DECOMP saw the same water fraction 0.184648290, but
the optimum water fractions were 0.308937877 and 0.308937907.
The flat residue index was 0.597687423 versus 0.597687364. At rate
0.00650000013 the two multipliers were 0.996122539 and 0.996122599.
Starting with 0.446758986 kg/m², the ridge held 0.445026696 versus
0.445026726 kg/m² before standing residue fell. Porosity affects
both residue and infiltration. The controls isolate the upstream
state error without assigning the entire effect to either path.

## Two controls

1. On 2016/014, after winter and before the balance, the scratch
   parent takes only Forest's layer one liquid and ice stocks,
   0.0128861377 and 0.00613089930 m. The complete X row then agrees.
   The same tile errors remain on 2016/134, 149 and 172, and the
   maximum profile gap remains 0.71175 mm.
2. Keeping COCA from initialization fixes those three withdrawals
   even with the 2016/014 discrepancy still present. On 2016/134
   layer three enters DRAIN at 40.2997583 mm instead of 40.2994305 mm.
   This crosses the existing 40.2996205 mm wet threshold. All 61
   inlet values match and the pipe withdraws 1.42478512 mm instead
   of 0.71638112 mm. No stock is substituted in this run.

With both corrections the 2016/014 stocks agree. Layer three
storage matches on every inlet. All 61 fields agree on 1,738 of
1,826 dates, up from 563. The remaining differences do not change
withdrawal.

## Independent checks

The consolidation regression fails on the parent. The following
three tests fail after the air fix alone. The [probe](hoytville_native.diff)
records the inputs and results of the production routines. Values
below are Forest followed by pre-fix Rust for identical inputs.

- FRZNG (G and R), 2014/003 hour 2, layer one cell one. With
  initial liquid 0.365947306 m³/m³, ice 1.15700386e-5 m, 0.01 m
  thickness and 1.68097973 W/m² cooling for one hour, ending
  liquid is 0.364140898 versus 0.364140868 m³/m³. Rust now
  computes remaining liquid directly from the unfrozen fraction
  and multiplies before dividing when the front advances. The
  regression checks conservation here and at 2015/333 hour 3,
  where the front reaches 0.00117015664 m.
- TMPADJ (N), 2014/011 hour 9. At 156.032852 kg/m³, conductivity
  is 0.0591182485 versus 0.05911824 W/(m K). TMPADJ and FROSTN
  square relative density first. Winter heat transfer also uses
  Forest's portable exponential, logarithm and seasonal sine.
- DECOMP (C), 2018/239 cohort one. At index 0.831077397,
  rate 0.0130000003 and 0.108936824 kg/m² entering, ridge mass
  before flattening is 0.107766211 versus 0.107766204 kg/m².
  The update uses the portable exponential. DECOMP now shares
  INFPAR's depth fractions for the two tilled layers.

## Five-year results

Maximum absolute daily differences use the printed Forest output.
WAT prints tile and profile to 0.01 mm. Daily values and flux sums
are mm, profile sums are mm-days. The [parent results](tile1605.md)
remain tied to the earlier executable.

| Revised measure | Date | Forest | Rust | Gap | Forest sum | Rust sum |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Tile | 2014/136 | 0.36 | 0.35508314 | 0.00491686 | 379.69 | 378.070007131 |
| Profile | 2017/075 | 519.30 | 519.30505 | 0.00505 | 950185.76 | 950185.85919 |
| Runoff | 2015/190 | 26.81281 | 26.812815 | 0.000005 | 331.91766448 | 331.917669304 |

Before printing, the tile sums at single precision per day are
378.070009293 mm in both models, versus 378.084201278 mm in parent
Rust. Summing rounded WAT values preserves a 1.62 mm bias. The
profile gap includes differences beyond output rounding.

All 389 workspace tests passed. Two full [archive replays](package.md)
agree on all 1,674 outcomes including both expected failures, 20,064
metrics, Rust daily CSV, Forest WAT and ELEMENT. Against the parent,
416 Rust histories and [2,886 metrics across 415 decks](hoytville_impact.csv)
changed. Forest outputs stayed identical. The largest increase in
the daily runoff gap was on 719, from 0.00001 to 0.00058 mm on
1987/036. Its maximum profile gap grew from 0.00535 to 0.0076 mm
on 1989/050. The matched physical updates above justify keeping
the changes. The leading water-only storage cases are 87 and 53.
