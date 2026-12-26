# Blackwood hill 180 · Rejected deposition integral

26 December 2026 · [N5 design](plan.md) · Rust `69ba651b` · [Input, failure and trials](h180.txt)

**The distributed legacy watershed could not be routed as shipped.**
The error is reproducible with or without the snow observer. Replay
from 1 January 1980. On 20 February 1986, OFE 11, minute 111, the
one-minute inflow was 0.002065965912437521 m²/s and the incoming
load was 7.1866046418676675 kg. The publication mass identity passed.
The independent integral of the sediment rate failed. No pass was
published.

The [solver](../../../../third_party/openwepp/erosion/erosion_continuity.rs)
evaluates the analytic deposition rate by combining a linear term,
a constant and a power. The inflow nearly equals the outflow.
Here the scaled flow coordinate q is −9,241,845.2624 and φ is
−100,000. Rounding the ratio of the shifted coordinates near unity,
then exponentiating and subtracting large terms, loses precision.
The load is calculated from that rate. Differencing neighboring loads
on a finer grid exposes more of the rounding error.

| Sediment intervals | Relative integral discrepancy |
| ---: | ---: |
| 25,600 (production limit) | 77.65% |
| 51,200 | 76.17% |
| 102,400 | 90.49% |
| 204,800 | 92.80% |
| 409,600 | 90.25% |
| 100, centered evaluation | 2.12 × 10⁻⁸% |

## Independent check

Let u be the wet region inlet, h = x − u, k the transport ratio,
a and b the quadratic and linear capacity coefficients, θ the interrill
input and Dᵤ the actual inlet rate. With s = 2ak, write the same
integration constant and rate around u.

```text
C = Dᵤ − φ/(1+φ) [su + bk − θ − s(u+q)/(2+φ)]
D = Dᵤ + sφh/(2+φ) + C expm1(−(1+φ) log1p(h/(u+q)))
```

[70-digit evaluation](precision.py) of the original equations at the
inlet and the final 100 stations gives a toe rate of −0.005201507190628.
The direct binary64 formula gives −0.005201504227784. The maximum
absolute dimensionless rate error over these points drops from
1.63 × 10⁻⁸ to 2.33 × 10⁻¹⁶ with the centered form.

The [scratch trial](centered.py) starts a new solve only after the
full production sweep rejects that rate integral. It keeps the original
0.5% limit and all other acceptance checks. This experiment addresses
wet deposition on the recorded input. It does not qualify a general
repair for changing flow support, the dry endpoint, a singular exponent
or the partially wet Newton branch. Keep production unchanged pending
review. A repair should carry the actual inlet rate explicitly, test
the wet and drying branches and compare paired production decks.

## Reproduce

After [staging](methods.md) use a new scratch directory for each trial.
The first two hill commands are expected to return a failure.

```sh
D="$W/blackwood/D-legacy"
"$W/model" hillslopes "$W/parent180" "$D/runs/p180.run.toml" --threads 1
"$P" -B "$K/diagnostic.py" "$W/refine"
"$W/refine/target/release/wepp-forest-rs" hillslopes "$W/fine180" "$D/runs/p180.run.toml" --threads 1
"$P" -B "$K/centered.py" "$W/refine"
"$P" -B "$K/finish.py" "$W" blackwood/D-legacy 180
"$P" -B "$K/precision.py" "$K/h180.txt"
```

The replay completed all 16,802 days. Only this minute required the
centered calculation. All 11,331 sparse snow records through the
rejection matched byte for byte. The largest absolute daily hill
water residual was 1.28 × 10⁻¹⁰ m³. The other 600 hillslopes completed
without this intervention. Keep the rejected history in the original
case and assemble the complete diagnostic watershed under `retry/`.
