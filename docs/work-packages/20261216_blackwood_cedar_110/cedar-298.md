# Cedar Creek hillslope 298 in 1.1.1

**Repaired at [995f11f](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/995f11f9765b94e21a9133ca19d907532b3684c9).** The [original 1.1.0 experiment](replay.md#cedar-hillslope-298) remains tied to its released-source candidate. This follow-up keeps the inputs and solver coefficients fixed.

## A positive ratio is a valid operand

The released 1.1.0 Linux candidate stopped on 26 November 1990, day 330, hour 17, OFE 3. The mean slope shear was 0.03160940994 Pa and end shear was 0.00362399831 Pa. At their mean, only primary clay exceeded the threshold for movement. A small positive transport capacity was physically possible. The soil was frozen, melt supplied no interrill sediment, and no sediment arrived from above. Export had to be zero.

The [original openWEPP validation](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/direct_runtime/erosion_continuity.rs#L2098) imposed a generic minimum of 10⁻¹² on the dimensionless transport ratio. [Forest PARAM](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/param.for#L215-L234) normalizes two TRCOEF results. TRCOEF substitutes a floor only for an exactly zero coefficient. Neither operation establishes a positive lower bound on their ratio.

The [Rust validator](../../../third_party/openwepp/erosion/erosion_continuity.rs) now requires a finite, strictly positive ratio. It preserves the original value in both the capacity and enrichment equations. The shared tolerance, transport law, zero-coefficient rule and runoff calculations are unchanged.

## Verification

Run the [focused tests](../../../src/continuous/erosion.rs) with `cargo test --locked --lib cedar_298`. Both physical cases fail on the parent validator at `erosion.wave1.ktrato`. With the repair, all three tests pass, including zero, negative and nonfinite rejection.

* At the captured ratio of 5.030414343 × 10⁻¹³ and at the adjacent floating point values below, on and above the former minimum, the frozen receiver carries water. Transport capacity scales with the ratio. Sediment generation, deposition and export are zero.
* The additional upstream-load control has a uniform slope, half as much inflow as outflow and a dimensionless settling parameter of one. For ratio *r* and normalized distance *x*, capacity is *r*(1 + *x*)/2. Integrating the deposition equation gives outlet load (*L*₀ + 3*r*/4)/2. The numerical load agrees to four machine epsilons relative to this solution. None of the five classes exceeds its supply.
* A scratch driver linked the pinned Forest `trcoef.for`, `yalin.for` and `shield.for` with the captured shear stresses and particle properties. Native REAL arithmetic gives 1.12982 × 10⁻¹² at the mean stress. Moving the mean down one representable step gives 7.23087 × 10⁻¹³. Promoting REAL to eight bytes for diagnosis gives 5.030414338 × 10⁻¹³. All three have positive capacity confined to the first class. Only the original precision is a native reference.

## Complete histories

Use the [archived Cedar frost fit](replay.md#matched-inputs-and-observations), 0.25 times original bedrock conductivity and 0.12/day baseflow. Keep the 1980–2003 history, hourly PMET, soil 7778 with frost on, 100/250 kg/m³ snow densities and −2 °C phase threshold. Change the five coefficients in `pmetpara.txt` from 1.10 to 1.00. The staged input digest is `03cd477a673a61936245d55e732d421f39f6e71f4bb153d8f4a6ae0abfe86ecc`.

The Linux pair from [run 49965079262](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49965079262) completed 864 hillslopes using the Forest source layout. All 307 passes already completed by the interrupted 1.1.0 trial matched byte for byte. All 864 passes at 1.10 and the H298 controls at 0.99, 1.01 and 1.05 also matched 1.1.0. The first completed trial routed 8,766 days through outlet 1235, totaling 1,288.117 million m³ and 2,444.56 t.

| Kcb 1.00 at 1.1.1 | Days | KGE | NSE | Volume bias |
| --- | ---: | ---: | ---: | ---: |
| 1982–94 | 4,748 | 0.7142 | 0.5353 | −6.31% |
| 1995–29 September 2003 | 3,194 | 0.8348 | 0.6915 | +0.27% |

The [original 1.10 reference](flow.csv) scores 0.8275 on the later dates. Changing Kcb alters evapotranspiration. This parameter contrast measures sensitivity. No paired 1.1.0 score exists at 1.00.

## Native comparison and next investigation

Run the pinned `wepp_261207_hill` from Forest `b96bfced25b7388e930100693f5549df93375a99` with the original `p298.run` on standard input in a separate copy. Use the same soil, climate, management and sidecars. Compare Rust `run p298.run.toml --output daily` against the water balance file by OFE, calendar year and Julian day. Compare `--output element` against the element file using its simulation year and month/day. Keep the native seven significant digits for runoff, 0.001 kg/m sediment precision and full Rust text precision.

All 26,298 daily keys matched. On the failed date, OFE 3 had runoff of 3.486465 mm in Forest and 3.421436 mm in Rust. Both reported zero sediment. Full-period OFE 3 runoff was 44,111.433 and 44,090.790 mm. The largest daily gap was 19 November 1996 at 123.9577 and 9.984665 mm.

The element files have 12,678 native rows and 12,510 Rust rows, with 450 native-only and 282 Rust-only keys. Summing each model's reported OFE 3 rows yields 3.061 and 27.000 kg/m. The largest matched sediment gap was 29 October 1997 at 0 and 2.942752 kg/m. At Kcb 1.01 the totals were 3.030 and 24.025 kg/m, with identical daily and element files in Rust 1.1.0 and 1.1.1. Trace the first divergent forcing and stocks in that unchanged control before interpreting absolute erosion. The guard repair does not resolve this discrepancy.
