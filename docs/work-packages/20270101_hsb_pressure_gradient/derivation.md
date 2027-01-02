# Mathematical formulation: 1D semi-implicit HSB coupled to layered D6

1 January 2027 · [Work package](package.md) · [HSB module](../../../src/continuous/hsb.rs) · [Coupled D6 integration](../../../src/continuous/d6.rs) · [Benchmark runner](../../../examples/hsb_benchmark.rs)

## 1. From Troch et al. (2003) to conservative finite volumes

Troch, Paniconi & van Loon (2003, Eqs. 4–5) write subsurface continuity and Darcy discharge along a hillslope of width $w(x)$ and bedrock angle $i$ (with $x$ measured upslope from the channel outlet) in terms of storage $S = f w \bar{h}$:

$$\frac{\partial S}{\partial t} = -\frac{\partial Q}{\partial x} + N w, \qquad Q = w K_h \bar{h}\left(\sin i + \cos i\,\frac{\partial \bar{h}}{\partial x}\right).$$

Expanding $\bar{h} = S/(fw)$ produces Troch Eq. (8) with explicit $\partial w/\partial x$ and $\partial^2 w/\partial x^2$ terms. Switching to downslope coordinate $s = L_{\text{hill}} - x$ and integrating continuity over column $x$ of length $L_x$, mean width $\bar{w}_x$, area $A_x = \bar{w}_x L_x$, and shared downslope face width $w_{x+1/2}$ yields the conservative finite-volume balance:

$$A_x f_x \frac{h_x^{n+1} - h_x^n}{\Delta t} = Q_{x-1/2}^{n+1} - Q_{x+1/2}^{n+1} + A_x(N_x - q_{\text{bot},x}) - R_x.$$

Because $h_x$ is intensive (per unit width) while $Q_{x+1/2}$ scales with the shared face width $w_{x+1/2}$, all width-convergence and divergence terms of Troch Eq. (6) emerge automatically without differentiating $w(s)$. Generalizing to variable bedrock slope and soil-depth steps (Hilberts et al. 2003) writes the face flux from total piezometric head $H_x = z_{\text{bed},x} + h_x\cos i_x$:

$$Q_{x+1/2}^{n+1} = w_{x+1/2}\left[ K_{\text{adv},x+1/2}\frac{\Delta z_{\text{bed}}}{\Delta s_{x+1/2}}\,h_{\text{up}}^{n+1} + \frac{T_{x+1/2}}{\Delta s_{x+1/2}}\left(h_x^{n+1}\cos i_x - h_{x+1}^{n+1}\cos i_{x+1}\right)\right]$$

where $\Delta s_{x+1/2} = \tfrac{1}{2}(L_x + L_{x+1})$, $\Delta z_{\text{bed}} = z_{\text{bed},x} - z_{\text{bed},x+1}$, and $T_{x+1/2} = \tfrac{1}{2}(T_x + T_{x+1})$. For constant $K_h$ and $i$, $T_{x+1/2}(h_x - h_{x+1})/\Delta s = K_h \frac{h_x^2 - h_{x+1}^2}{2\Delta s}$, matching the conservative form of $\partial(h^2/2)/\partial s$.

Boundary conditions follow Troch (2003) §2.3:
- **Divide ($x = 0$):** zero-flux Neumann $Q_{-1/2} = 0$.
- **Channel outlet ($x = N-1$):** Dirichlet seepage-face head $h_{\text{out}} = 0$ at distance $L_{N-1}/2$ downslope, giving
  $$Q_{N-1/2}^{n+1} = w_{\text{out}}\left[K_{\text{adv},N-1}\sin i_{N-1} + \frac{\frac{1}{2}T_{N-1}\cos i_{N-1}}{L_{N-1}/2}\right] h_{N-1}^{n+1}.$$

## 2. Semi-implicit M-matrix solve and saturation obstacle

Explicit Boussinesq diffusion requires $\Delta t \le f\Delta s^2 / (2 K_h D \cos i)$, which drops to 0.6–2.3 minutes on 1 m rocky soils (violating D6's 7.5-minute substep). Treating $h^{n+1}$ implicitly with lagged iterate transmissivities $T(h^{(k)})$ and upwinded bedrock advection yields a tridiagonal system:

$$a_x h_{x-1}^{n+1} + b_x h_x^{n+1} + c_x h_{x+1}^{n+1} = d_x$$

with $b_x > 0$, $a_x \le 0$, $c_x \le 0$, and strict column diagonal dominance (an **M-matrix**). Solving via the $O(N)$ Thomas algorithm (zero heap allocation via `Workspace`) guarantees:
1. **Unconditional stability** for any $\Delta t$, $\Delta s$, $K_h$, and $f$ (verified in `convergence.csv` at $\text{CFL}_{\text{diff}} = 13.26$, $\text{CFL}_{\text{adv}} = 1.11$).
2. **Nonnegativity** ($h_x^{n+1} \ge 0$).
3. **Simultaneous surface return & backwater ($h_x \le D_x$):** An active-set Picard loop (up to 4 iterations) pins any column with $h_x > D_x$ to Dirichlet $h_x^{n+1} = D_x$ (and unpins if its mass-balance residual becomes negative). Saturated toes therefore hold full positive head $h_x = D_x$, exerting physical backwater upstream while converting net excess directly into surface return $R_x \ge 0$.
4. **Machine-precision volume conservation:** Face volumes $Q_{x+1/2}^{n+1}\Delta t$ are evaluated from the exact same `k_adv` and `t_col` used in the final tridiagonal solve so debits and credits cancel identically.

## 3. Coupling to D6 layered columns

To preserve D6's depth-varying anisotropy ($K_{h,i}$), vertical series resistance ($K_{v,i}$), and depth-overlap remapping (`overlap()` in `src/continuous/d6.rs`) without solving a 2D $(N \times M)$ system, each substep executes four phases:

1. **Vertical recharge & basal seepage:** Each column advances vertical percolation using D6's analytical `losses()` kernel with optional physical basal rate `kv_bot = k_bot / span_bot` (replacing inherited `1/24 h⁻¹`).
2. **1D tridiagonal HSB solve:** Column mobile depth $m_x = \sum_i \max(S_i - \text{fc}_i, 0)$ maps bottom-up to phreatic head $h_x$ via piecewise-linear layer capacities `head_from_mobile`, and depth-varying $T_x(h)$ preserves transmissivity feedback.
3. **Conservative layer transfer:** Face volumes $Q_{x+1/2}\Delta t$ are split across donor layers by transmissivity share $T_{x,i}/T_x$, mapped into the receiving column via `overlap()` (both downslope and reverse backwater when $Q_{x+1/2} < 0$), and applied simultaneously so advective $\text{CFL} > 1$ does not throttle throughflow.
4. **Vertical hydrostatic equilibration & return:** A zero-recharge, zero-basal internal vertical pass pulls upper-horizon water down into pore space opened by deep lateral outflow (limited by actual layer $K_v$, so low-$K_v$ pans retain perched water), followed by upward excess redistribution to surface return.

## 4. Vertical hydrostatic overburden across restrictive contacts

When `vertical_pressure_gradient` is enabled, contiguous saturated overburden $\psi_{i+1/2} = \sum_{j=k}^i dz_j \cos i$ above a lower-conductivity interface over an unsaturated layer (or above a restrictive basal layer of thickness $d_{\text{bed}}$ with free drainage underneath) increases the vertical hydraulic gradient from unit gradient to:

$$J_{z,i+1/2} = \max\!\left(1,\; 1 + \frac{\psi_{i+1/2} - \psi_{\text{below}}}{d_{\text{eff}}}\right).$$

Subtracting $\psi_{\text{below}}$ ensures that a fully saturated column resting on an impermeable base does not receive a spurious vertical boost.
