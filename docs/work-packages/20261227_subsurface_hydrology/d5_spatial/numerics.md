# Transport limits and rejection of the reconstructed face

[Plan](plan.md) · [Probe](probe.rs) · [All results](probe.csv) · [Numerical checks](metrics.py) · 27 December 2026 UTC

## What should translate?

Let S be liquid depth in m above reserve, G the ice-adjusted field capacity, D the unfrozen capacity span, and m = clamp(S − G, 0, D). For constant width the conservation equation is

    ∂S/∂t + ∂(v m)/∂x = I + q_above − q_below

x is downslope distance in m and t is in hours. Vertical and local terms are m/h. The face flux per unit width is m²/h. In a parallel, uniform D3 layer, v is the projected frost-adjusted horizontal conductivity in m/h times layer thickness divided by D. Divide v by cell length to recover the D4 coefficient k. The wave speed is v in the linear portion and zero on either flat branch. At a discontinuity use the flux jump divided by the storage jump. The law contains no physical spreading term. Translation is an appropriate limit on the mobile branch. These speeds describe storage perturbations, not measured water ages.

At equal width, transfer one integrated outflow depth times donor area to the next column. Preserve [D5 depth overlap](../d5/link.rs) and divide by receiver area. The upslope boundary supplies the specified pulse or test inflow, otherwise zero. The toe freely exports its last flux. Interior volumes enter in the same subinterval. There is no extra bin of delay.

## Independent benchmarks

For a one-hour unit-volume pulse at 1 m/h on 80 m, characteristics give a unit rate over hours 80–81. Integrate each bin uniformly, including Δt²/12 in its second central moment. A cascade of 80/Δx well-mixed cells has exponential residence time per cell with mean Δx/v and variance (Δx/v)². Independent convolutions add those variances to the input variance 1/12. Equivalently, binning the exponential delay after a uniform arrival phase rounds the delay to neighboring bin offsets with probability equal to its fractional part. Its conditional variance is Δt² f(1−f). The exponential density of that fractional part favors the ends after symmetrization, giving at most Δt²/6 per stage.

| Δx, m | Cascade variance limit, h² | Cascade at 120/h | Cascade at 8/h | Limited at 8/h | Limited centroid, h | Limited exported by 80 h |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 320.0833 | 320.0836 | 320.1354 | 74.1167 | 80.160 | 0.512 |
| 2 | 160.0833 | 160.0838 | 160.1875 | 24.9376 | 80.435 | 0.484 |
| 1 | 80.0833 | 80.0843 | 80.2916 | 8.6954 | 80.682 | 0.435 |
| 0.5 | 40.0833 | 40.0852 | 40.4996 | 3.1393 | 80.917 | 0.342 |
| 0.25 | 20.0833 | 20.0870 | 20.9132 | 1.3591 | 81.131 | 0.181 |

The [original D5 probe](../d5/pulse.csv) repeated byte for byte. At 0.5 m and 8/h the cascade exports 0.479 early and retains 0.521. Its peak is 0.063 m³/h. The limited case retains 0.658 and peaks at 0.205 m³/h. Its timing shifts substantially as the clock changes. At 120/h its centroid is 80.428 h and peak 0.207 m³/h. Even at 0.125 m and 120/h the peak is 0.552 m³/h. See [hourly arrivals and cumulative volumes](shape.csv). The probe reports peak at bin resolution, maximum cumulative error, export through 81 h, worst cell and plane residuals and total at 320 h. All pulse volumes close within (bins + cells) double epsilons at 80 and 320 h.

![Hourly pulse comparison](travel.png)

The smooth profile is a raised cosine over 10–30 m, translated for 40 h with a dry head. Integrate its antiderivative over each cell. In the sharp test signed storage starts at +1 over the first 20 m and −0.5 farther down. Feed +1 for 20 h, then zero. The wetting shock travels at 2/3 m/h and the trailing edge at 1 m/h. At 40 h their positions are 46⅔ and 20 m. The [independent numerical check](reference.csv) uses explicit Godunov flux on the clipped branch with Courant number 1/2. Each doubling halves space and time. Its integrated absolute error falls from 0.9504 at 640 cells to 0.1588 at 20,480, with final successive difference 0.0679. It still smears the trailing edge. Use the characteristic solution to measure error, especially on the finest grids.

| Spacing, m | Smooth cascade | Smooth limited | Sharp cascade | Sharp limited | Sharp limited vs numerical reference |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 4.1573 | 0.2387 | 2.9895 | 0.8556 | 0.6979 |
| 0.25 | 2.4979 | 0.0745 | 1.9587 | 0.4824 | 0.3247 |
| 0.125 | 1.3937 | 0.0205 | 1.3793 | 0.3131 | 0.1554 |

Values are L1 errors in normalized depth times m at 120 intervals/h. Constant 0.5 with matched inlet is preserved. Every clock in the probe also checks bounds for the source-free tests. The sharper front improves both reference errors but the pulse remains too broad and its centroid is sensitive to time.

## One conservative reconstruction, two failing source treatments

The [limited linear reconstruction](face.rs) uses three opening mobile depths. With a and b the backward and forward differences, take zero at opposing signs or a flat side. Otherwise take g = sign(a) min(|a|, |b|, |a+b|/4). This monotonized central limiter gives endpoints m ± g and second-order face accuracy on smooth linear gradients. Flatten at boundaries and property changes. Use the right face in the positive downslope direction. Freeze the ratio (m+g)/m for the bin on mobile cells. Multiply k by this ratio in the shared [D4 loss solve](../d4/loss.rs) and retain the original horizontal ceiling. This adjusts face withdrawal and its competition with the vertical loss together. Do not subtract a second horizontal correction. The ratio lies in [0,2]. Require v Δt / Δx ≤ 1/2 so the reconstructed opening rate cannot spend more than the initial mobile depth in one step. This is a necessary safeguard for the trial, insufficient to ensure monotonicity with sources.

[Replay](replay.rs) forms all slopes from the same snapshot before the upstream-to-downstream sweep. Each bin has one causal order because its upstream integrated flux is needed by the next D4 solve. Computing slopes during that sweep would mix old and new states. The synchronous stencil would require rescheduling the day-by-column driver. No lagged downstream state was used. A full receiver can pass simultaneous outflow. Surplus from imposed supply is accounted for in stock until the hourly upward redistribution and surface return. [Contact tests](contacts.rs) cover a repeated run, competition, discontinuous K, a full receiver with 1 mm throughflow and with zero throughflow, a frozen contact returning all 10.1281 mm, and a 200 m² donor split across 130 and 70 mm on three receiver areas. [Volumes](contacts.csv) close exactly in this test. The original 64 dry and wet receipt cases also matched [D5 after correction](../d5/receiver.csv).

**Rejection case.** [Bound test](bounds.rs) and [individual cells](ramp.csv) use 1 m cells, v = 1 m/h, Δt = 1/8 h, D = 100 mm, zero vertical loss and 8 mm/h uniform recharge. Set the inlet to maintain the upstream plateau under the discrete D4 solve. The initial mobile profile in mm is 0.01, 0.01, 0.01, 0.0025, 0, 0, 0. Uniform translation with this recharge must remain nonincreasing within [1, 1.01]. In zero-based cell 3 the right face is initially dry, giving k′ = 0. The calculation withholds even the new water. It closes at 1.067552 mm and cell 4 at 0.940025 mm. The cascade gives 1.003381 and 1.000347 mm. Total mass still closes.

A separate midpoint predictor adds half the local recharge before reconstructing the ratio. It gives 1.003688 and 1.000059 mm on that case. Shift the entire opening profile down by half the applied recharge, crossing field capacity inside the bin. Signed closing stocks must lie in [0.50, 0.51] mm. The predictor now gives 0.519191 and 0.484695. [All 216 trials](bounds.csv) include four contrasts and six clocks from 4 to 120/h. Codes 0, 1 and 2 are cascade, opening ratio and midpoint ratio. The first has zero failures, the others have 27 and 24. Neither ratio passes. A finer clock can shrink these errors without removing the cause. A future method must limit the integrated contribution of incoming water through activation as well as the opening profile. No post hoc clipping was applied.
