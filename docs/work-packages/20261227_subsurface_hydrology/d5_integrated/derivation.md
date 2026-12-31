# A face correction based on integrated D4 departures

27 December 2026 UTC · [Decision](README.md) · [D4 analytical solver](../d4/loss.rs) · [Trial kernel](integral.rs)

## Flux calculation

Let W be liquid minus the ice-adjusted mobile threshold, in m. Over one interval of length T hours, take the total local supply I in m/h. It includes the accepted vertical inflow, locally applied water and the upstream lateral volume divided by area and T. The two competing losses in m/h are

    v(W) = min(kv max(W,0), V)
    h(W) = min(kh max(W,0), H)
    dW/dt = I − v(W) − h(W).

The k values are inverse hours. V and H are the existing contact ceilings. In a uniform layer kh is the linear wave speed divided by cell length. Retain the nominal Courant restriction kh T ≤ 1/2 for the reconstruction, whose face ratio lies in [0,2]. Keep the existing D5 cap on vertical receipt based on opening room, simultaneous outflow and known supply. The two empirical tests here are monotonicity and convergence. The Courant restriction alone cannot establish either.

Write D(W,I,k) for the horizontal depth returned by D4 with the horizontal coefficient set to k. For negative W and I > 0 the exact waiting time before either flux is −W/I. No loss occurs when that wait reaches T or when a negative opening has no supply. On the uncapped active branch let t be the remaining time, K = kv + k and M = max(W,0). Then

    D = k/K [M (1 − exp(−K t)) + I (t − (1 − exp(−K t))/K)].

For K = 0 both fluxes vanish. The [D4 solution](../d4/README.md) integrates through cap crossings with the same analytical law. In particular, a cell at threshold can discharge water that arrives during the interval.

1. Read the left, center and right **signed openings** from one synchronized snapshot. Evaluate L, C and R by applying D to each with the center's I, rates and ceilings. These are hypothetical departures under the same forcing. Only the center is advanced. There is no forecast of the downstream cell's actual recharge.
2. For slopes a = C − L and b = R − C with the same nonzero sign, set g to that sign times min(|a|, |b|, |a+b|/4). Use g = 0 at a reversal, plateau, grid edge or contact-property change. If C = 0 use the cascade. This is the monotonized central half-slope in integrated depth units.
3. Limit |g| further to |Wcenter − Wleft| exp[−(kv + kh) T]. Omit kv from this exponent for a sealed vertical outlet. This is the survival bound derived below. Compute k* = kh (C+g)/C. Do not impose C+g as a second withdrawal.
4. For a downward adjustment when Wcenter > 0, preserve the simultaneous drainage already used in assigning vertical room. With P the pore space remaining at opening, the needed horizontal rate is B = max(0, I − P/T − v(Wcenter)). Raise k* if necessary to min(kh, B/Wcenter). This moves the correction toward the cascade. H is unchanged. Incoming supply can already exceed available space in the control. Excess follows the original hourly redistribution and return clock.
5. Solve **one accepted pair** at the actual opening, I, kv, k*, V and H. Debit its two integrals once. The horizontal integral times donor area is the face volume and the receiver gets that same volume. A lower layer gets the vertical debit. The signed Kahan update, evaporation, redistribution, uptake and measured between-hour adjustments follow [the earlier diagnostic](../d5_spatial/methods.md).

The ratio is a numerical prediction from integrated fluxes. The accepted horizontal volume can differ from C+g because the coefficient changes the stock trajectory, cap crossings and vertical competition. Keep that feedback. Synchronized opening data are required in addition to the causal sweep of accepted transfers. The production driver has no such new stencil.

## Why the second bound matters

For two ordered openings under common supply, the total loss law is nondecreasing and Lipschitz with constant at most kv + kh. Divide the difference equation by the positive stock separation and integrate. Thus the two unmodified closing stocks remain separated by at least the opening separation times exp[−(kv + kh) T]. This applies while either trajectory is filling a deficit or on a capped branch as well.

For k* ≥ kh, the accepted trajectory is no wetter than the original. Its vertical integral cannot increase. Conservation then implies that the lateral integral cannot decrease and the closing change is at most the lateral change in magnitude. At each time the new horizontal rate is at most k*/kh times the original because of the stock ordering and unchanged ceiling. The reversed inequalities hold for a reduction, including the zero-rate limit. Consequently the lateral change and the closing change are each bounded by |g|. The room safeguard only reduces this bound.

On a homogeneous increasing ramp with common external source, identical vertical law and a matched plateau inlet, successive face volumes are ordered. To see this, the preceding corrected departure cannot exceed the D4 prediction for the next opening under the preceding supply. The next supply is at least as large by induction, and its correction is nonnegative. Therefore the next unmodified closing stock retains at least the survival bound relative to the preceding one. The next correction cannot lower it past the preceding corrected stock. Reverse the inequalities for a falling ramp. Flat endpoints preserve the plateau bounds. This argument concerns ordered data and common forcing. It gives no general order guarantee for heterogeneous vertical supplies, contact changes or complete hillslope histories.

The unprotected integrated ratio violated ordering in [12 stiff cases](failures.csv). With 20/h vertical loss, 1/h horizontal loss and a quarter hour interval, the surviving difference can be as little as exp(−5.25) of its opening value. The face correction could move more than that. The bound uses the analytical decay rate, with no fitted trigger. Over December 16–31 the 1 m Blackwood input has kv up to 2.020/h and kh up to 0.397/h. At 8/h on even the 0.125 m soil grid, (kv + kh) T ≤ 0.65 and kh T < 0.397. The sensitivity of D to its opening is at most kh T. Thus the decay bound exceeds that sensitivity here. The added safeguard is important for stiff tests and does not explain the matched December improvement.

## How exact is the timing?

The activation time is exact for a constant total local rate. The upstream link still sends an interval total, credited uniformly during that same interval. A downstream cell can see water before the actual donor begins to release it. [Two cells](pair.rs) isolate this approximation with flat reconstruction. A donor at −0.5 mm receives 8 mm/h for one hour. The receiver starts at threshold. Both loss coefficients are 1/h, neither ceiling binds. The donor activates at 0.0625 h. With A = 1 − 0.0625 h expressed numerically in hours, the donor and receiver closing mobile depths are 4(1 − exp(−2A)) and 2[1 − (1+2A) exp(−2A)] mm by convolution.

[Errors relative to that solution](lag.csv) show roundoff in the donor. The receiver is low by 0.002995 mm at eight intervals/h and 0.0000133 mm at 120/h. The toe is high by 0.001498 and 0.00000666 mm respectively. The approximation remains conservative. A small local error does not imply accurate arrival timing over many cells.
