//! Prototype 1D semi-implicit Hillslope-Storage Boussinesq (HSB) solver
//! coupled to D6 layered soil columns.
//!
//! Governance & evidence: `docs/work-packages/20270101_hsb_pressure_gradient/package.md`.
//!
//! Reuses production D6's analytical competing-loss kernel (`d6::losses`) and
//! conservative depth-overlap remapping (`d6::overlap`, `d6::credit`) while
//! replacing the one-way kinematic lateral sweep with an $O(N)$ semi-implicit
//! tridiagonal (Thomas) solve for total piezometric head
//! $H_x = z_{\text{bed},x} + h_x \cos i_x$ following Troch, Paniconi & van Loon
//! (2003, *Water Resour. Res.* 39(11), 1316, Eqs. 4–6).

use super::d6::{self, Layers, Overlap};

pub const MAX_LAYERS: usize = d6::MAX_LAYERS;

/// Hydraulic properties of one soil layer (all depths in m, conductivities in m/h).
#[derive(Clone, Copy, Default)]
pub struct LayerProps {
    /// Layer thickness (m).
    pub dz: f64,
    /// Ice-adjusted mobile threshold / field capacity above wilting point (m).
    pub guard: f64,
    /// Ice-adjusted liquid saturation limit above wilting point (m).
    pub limit: f64,
    /// Unfrozen drainable pore span `ul - fc` (m), matching `soil::Column::drainage_batch`.
    pub span: f64,
    /// Current saturated vertical conductivity (m/h), after frost adjustment.
    pub kv_m_h: f64,
    /// Current saturated horizontal conductivity (m/h), after frost adjustment.
    pub kh_m_h: f64,
}

impl LayerProps {
    pub fn new(dz: f64, fc: f64, ul: f64, kv_m_h: f64, kh_m_h: f64) -> Self {
        Self {
            dz,
            guard: fc,
            limit: ul,
            span: (ul - fc).max(1e-12),
            kv_m_h,
            kh_m_h,
        }
    }

    pub fn span(self) -> f64 {
        self.span.max(1e-12)
    }

    pub fn drainable_porosity(self) -> f64 {
        self.span() / self.dz
    }
}

/// One layered hillslope soil column participating in a 1D HSB / D6 line.
#[derive(Clone)]
pub struct Column {
    pub n: usize,
    pub length: f64,      // downslope length (m)
    pub face_down: f64,   // shared downslope boundary width (m)
    pub area: f64,        // plan mineral area = length * mean_width (m^2)
    pub sin_i: f64,       // sin(atan(grade))
    pub cos_i: f64,       // cos(atan(grade))
    pub z_bed: f64,       // bedrock elevation at column center (m)
    pub total_depth: f64, // sum of layer thicknesses (m)
    pub bed_thick_m: f64, // basal restrictive layer thickness (m)
    pub free_bottom: bool,
    pub layers: [LayerProps; MAX_LAYERS],
    pub state: Layers,  // liquid stock above wilting point (m)
    pub source: Layers, // external surface recharge rate (m/h)
    pub deep_m3: f64,   // cumulative basal drainage volume (m^3)
    pub return_m3: f64, // cumulative saturation-excess surface return (m^3)
    pub outlet_m3: f64, // cumulative net downslope lateral flow across downslope face (m^3)
    pub map_from_up: Overlap,
    pub map_from_down: Overlap,
    /// Precomputed vertical series conductivities at lower interface of layer `i` (m/h).
    pub v_contact: Layers,
}

impl Column {
    pub fn new(
        length: f64,
        width: f64,
        face_down: f64,
        grade: f64,
        z_bed: f64,
        layers_slice: &[LayerProps],
        bed_k_m_h: Option<f64>,
        bed_thick_m: f64,
    ) -> Self {
        let n = layers_slice.len();
        assert!(n > 0 && n <= MAX_LAYERS);
        let mut layers = [LayerProps::default(); MAX_LAYERS];
        let mut total_depth = 0.0;
        for (i, &lp) in layers_slice.iter().enumerate() {
            layers[i] = lp;
            total_depth += lp.dz;
        }
        let angle = grade.atan();
        let sin_i = angle.sin();
        let cos_i = angle.cos();
        let last_k = layers[n - 1].kv_m_h;
        let (free_bottom, actual_bed_k) = match bed_k_m_h {
            Some(k) => (false, k),
            None => (true, last_k),
        };
        let clamped_bed_thick = bed_thick_m.clamp(0.01, 100.0);
        let mut v_contact = [0.0; MAX_LAYERS];
        for i in 0..n {
            if i + 1 < n {
                let ka = layers[i].kv_m_h;
                let kb = layers[i + 1].kv_m_h;
                let da = layers[i].dz;
                let db = layers[i + 1].dz;
                v_contact[i] = if ka > 0.0 && kb > 0.0 {
                    (da + db) / (da / ka + db / kb)
                } else {
                    0.0
                };
            } else if free_bottom {
                v_contact[i] = last_k;
            } else if last_k > 0.0 && actual_bed_k > 0.0 {
                let da = layers[i].dz;
                v_contact[i] =
                    (da + clamped_bed_thick) / (da / last_k + clamped_bed_thick / actual_bed_k);
            } else {
                v_contact[i] = 0.0;
            }
        }
        Self {
            n,
            length,
            face_down,
            area: length * width,
            sin_i,
            cos_i,
            z_bed,
            total_depth,
            bed_thick_m: clamped_bed_thick,
            free_bottom,
            layers,
            state: [0.0; MAX_LAYERS],
            source: [0.0; MAX_LAYERS],
            deep_m3: 0.0,
            return_m3: 0.0,
            outlet_m3: 0.0,
            map_from_up: [[0.0; MAX_LAYERS]; MAX_LAYERS],
            map_from_down: [[0.0; MAX_LAYERS]; MAX_LAYERS],
            v_contact,
        }
    }

    pub fn dz_array(&self) -> Layers {
        let mut dz = [0.0; MAX_LAYERS];
        for i in 0..self.n {
            dz[i] = self.layers[i].dz;
        }
        dz
    }

    pub fn set_uniform_mobile_fraction(&mut self, frac: f64) {
        let f = frac.clamp(0.0, 1.0);
        for i in 0..self.n {
            let lp = self.layers[i];
            self.state[i] = (lp.guard + f * (lp.limit - lp.guard).max(0.0)).min(lp.limit);
        }
    }

    pub fn set_surface_recharge(&mut self, rate_m_h: f64) {
        self.source.fill(0.0);
        if self.n == 1 {
            self.source[0] = rate_m_h;
        } else {
            let split = self.layers[0].dz / (self.layers[0].dz + self.layers[1].dz);
            self.source[0] = (rate_m_h * split).min(rate_m_h);
            self.source[1] = rate_m_h - self.source[0];
        }
    }

    pub fn total_stock_m3(&self) -> f64 {
        let depth: f64 = self.state[..self.n].iter().sum();
        depth * self.area
    }

    pub fn mobile_depth(&self) -> f64 {
        (0..self.n)
            .map(|i| (self.state[i] - self.layers[i].guard).max(0.0))
            .sum()
    }

    pub fn mobile_capacity(&self) -> f64 {
        (0..self.n)
            .map(|i| (self.layers[i].limit - self.layers[i].guard).max(0.0))
            .sum()
    }

    pub fn layer_mobile_fraction(&self, i: usize) -> f64 {
        let lp = self.layers[i];
        ((self.state[i] - lp.guard) / lp.span()).clamp(0.0, 1.0)
    }

    /// Bottom-up piecewise-linear conversion from column mobile water depth `m`
    /// to equivalent phreatic head `h` normal to bedrock (m), plus local
    /// drainable porosity `f_wt = dm/dh` at the water table.
    pub fn head_from_mobile(&self, mobile_depth: f64) -> (f64, f64) {
        let mut rem = mobile_depth.max(0.0);
        let mut h = 0.0;
        let mut f_wt = self.layers[self.n - 1].drainable_porosity();
        for i in (0..self.n).rev() {
            let lp = self.layers[i];
            let avail_cap = (lp.limit - lp.guard).max(0.0);
            let dz = lp.dz;
            f_wt = if avail_cap > 0.0 {
                avail_cap / dz
            } else {
                lp.drainable_porosity()
            };
            if rem <= avail_cap {
                h += if f_wt > 0.0 { rem / f_wt } else { 0.0 };
                return (h, f_wt);
            }
            h += dz;
            rem -= avail_cap;
        }
        (self.total_depth, f_wt)
    }

    /// Effective column transmissivity `T = sum_i K_{h,i} * b_i` (m^2/h)
    /// and per-layer transmissivity vector from current layer mobile stocks.
    pub fn transmissivity_from_layers(&self) -> (f64, Layers) {
        let mut t_lay = [0.0; MAX_LAYERS];
        let mut t_tot = 0.0;
        for i in 0..self.n {
            let lp = self.layers[i];
            let theta = ((self.state[i] - lp.guard) / lp.span()).clamp(0.0, 1.0);
            let t = lp.kh_m_h * lp.dz * theta;
            t_lay[i] = t;
            t_tot += t;
        }
        (t_tot, t_lay)
    }

    /// Effective column transmissivity `T(h)` evaluated for a candidate head `h`
    /// measured from the base upward (preserves depth-varying `K_h` feedback).
    pub fn transmissivity_at_head(&self, h: f64) -> f64 {
        let mut rem_h = h.clamp(0.0, self.total_depth);
        let mut t = 0.0;
        for i in (0..self.n).rev() {
            let dz = self.layers[i].dz;
            if rem_h <= dz {
                t += self.layers[i].kh_m_h * rem_h;
                return t;
            }
            t += self.layers[i].kh_m_h * dz;
            rem_h -= dz;
        }
        t
    }

    /// Upward redistribution of any over-limit storage to surface return,
    /// matching `soil::Column::redistribute_excess` + `surface_return`.
    pub fn redistribute_excess(&mut self) -> f64 {
        for i in (1..self.n).rev() {
            let lim = self.layers[i].limit;
            if self.state[i] > lim {
                let ex = self.state[i] - lim;
                self.state[i] = lim;
                self.state[i - 1] += ex;
            }
        }
        let lim0 = self.layers[0].limit;
        if self.state[0] > lim0 {
            let ex = self.state[0] - lim0;
            self.state[0] = lim0;
            let vol = ex * self.area;
            self.return_m3 += vol;
            vol
        } else {
            0.0
        }
    }
}

/// Precompute both downslope and reverse (backwater) depth-overlap maps along a hillslope.
pub fn link_columns(line: &mut [Column]) {
    let n = line.len();
    for x in 0..n {
        if x > 0 {
            line[x].map_from_up = d6::overlap(line[x - 1].dz_array(), line[x].dz_array());
        }
        if x + 1 < n {
            line[x].map_from_down = d6::overlap(line[x + 1].dz_array(), line[x].dz_array());
        }
    }
}

/// Downslope outlet boundary condition for the 1D HSB pressure solve.
#[derive(Clone, Copy, PartialEq, Eq)]
pub enum OutletBc {
    /// Troch (2003) §2.3: Dirichlet `h_out = 0` at channel face (distance `L/2`).
    DirichletZero,
    /// Pure kinematic free outflow (`dh/ds = 0` at outlet face).
    KinematicFree,
}

/// Selectable physics controls for controlled ablation against production D6.
#[derive(Clone, Copy)]
pub struct SolverConfig {
    /// Use physical `k_bot / span_bot` instead of legacy `1/24 h^-1`.
    pub physical_basal_kv: bool,
    /// Include vertical hydrostatic head gradient across restrictive contacts.
    pub vertical_pressure_gradient: bool,
    /// Use 1D semi-implicit HSB pressure-head solve for lateral flow.
    pub use_hsb: bool,
    /// Outlet boundary condition when `use_hsb == true`.
    pub outlet_bc: OutletBc,
    /// Max Picard / active-set iterations per substep.
    pub max_picard: usize,
}

impl SolverConfig {
    pub fn d6_kinematic() -> Self {
        Self {
            physical_basal_kv: false,
            vertical_pressure_gradient: false,
            use_hsb: false,
            outlet_bc: OutletBc::KinematicFree,
            max_picard: 0,
        }
    }

    pub fn d6_basal_fix() -> Self {
        Self {
            physical_basal_kv: true,
            vertical_pressure_gradient: false,
            use_hsb: false,
            outlet_bc: OutletBc::KinematicFree,
            max_picard: 0,
        }
    }

    pub fn hsb_default() -> Self {
        Self {
            physical_basal_kv: true,
            vertical_pressure_gradient: true,
            use_hsb: true,
            outlet_bc: OutletBc::DirichletZero,
            max_picard: 4,
        }
    }
}

/// Reusable scratch buffers for zero-allocation tridiagonal solves.
#[derive(Default)]
pub struct Workspace {
    h_old: Vec<f64>,
    h: Vec<f64>,
    h_next: Vec<f64>,
    t_col: Vec<f64>,
    k_adv: Vec<f64>,
    f_eff: Vec<f64>,
    pinned: Vec<bool>,
    a: Vec<f64>,
    b: Vec<f64>,
    c: Vec<f64>,
    d: Vec<f64>,
    flux_m3: Vec<f64>,
    layer_t: Vec<Layers>,
    in_vol: Vec<Layers>,
    out_vol: Vec<Layers>,
}

impl Workspace {
    pub fn new(n: usize) -> Self {
        let mut ws = Self::default();
        ws.ensure(n);
        ws
    }

    pub fn ensure(&mut self, n: usize) {
        if self.h.len() < n {
            self.h_old.resize(n, 0.0);
            self.h.resize(n, 0.0);
            self.h_next.resize(n, 0.0);
            self.t_col.resize(n, 0.0);
            self.k_adv.resize(n, 0.0);
            self.f_eff.resize(n, 0.0);
            self.pinned.resize(n, false);
            self.a.resize(n, 0.0);
            self.b.resize(n, 0.0);
            self.c.resize(n, 0.0);
            self.d.resize(n, 0.0);
            self.flux_m3.resize(n, 0.0);
            self.layer_t.resize(n, [0.0; MAX_LAYERS]);
            self.in_vol.resize(n, [0.0; MAX_LAYERS]);
            self.out_vol.resize(n, [0.0; MAX_LAYERS]);
        }
    }
}

/// Compute vertical hydraulic gradient `J_{z,i}` at the bottom interface of each layer `i`.
///
/// When `enabled == false`, returns 1.0 everywhere (unit gravitational gradient).
/// When `enabled == true`, applies hydrostatic overburden `J_z = 1 + (psi_above - psi_below) / d_eff`
/// across interfaces where a contiguous saturated zone sits above an unsaturated receiver
/// or a restrictive basal layer with free drainage underneath.
fn vertical_hydrostatic_gradients(c: &Column, opening: &Layers, enabled: bool) -> Layers {
    let mut jz = [1.0; MAX_LAYERS];
    if !enabled {
        return jz;
    }
    let mut psi_face = [0.0; MAX_LAYERS];
    let mut head_above = 0.0;
    for i in 0..c.n {
        let lp = c.layers[i];
        let theta = ((opening[i] - lp.guard) / lp.span()).clamp(0.0, 1.0);
        if theta >= 0.999 {
            head_above += lp.dz * c.cos_i;
            psi_face[i] = head_above;
        } else if theta > 0.0 {
            head_above = theta * lp.dz * c.cos_i;
            psi_face[i] = head_above;
        } else {
            head_above = 0.0;
            psi_face[i] = 0.0;
        }
    }
    for i in 0..c.n {
        if i + 1 < c.n {
            let below = c.layers[i + 1];
            let below_theta = ((opening[i + 1] - below.guard) / below.span()).clamp(0.0, 1.0);
            if below_theta < 0.999 && psi_face[i] > 0.0 {
                let d_eff = 0.5 * (c.layers[i].dz + below.dz);
                let psi_below = below_theta * below.dz * c.cos_i;
                jz[i] = (1.0 + (psi_face[i] - psi_below) / d_eff).max(1.0);
            }
        } else if !c.free_bottom && psi_face[i] > 0.0 {
            jz[i] = 1.0 + psi_face[i] / c.bed_thick_m;
        }
    }
    jz
}

/// Exact reproduction of production D6's one-way causal substep (`d6::integrate`),
/// parameterized by `cfg.physical_basal_kv` and `cfg.vertical_pressure_gradient`.
fn step_d6_kinematic(line: &mut [Column], dt: f64, cfg: SolverConfig) {
    let count = line.len();
    let mut volume = [0.0; MAX_LAYERS];
    for x in 0..count {
        let c = &mut line[x];
        let opening = c.state;
        let mut supply = c.source;
        if x > 0 {
            let add = d6::credit(volume, &c.map_from_up, c.area);
            for i in 0..c.n {
                supply[i] += add[i] / dt;
            }
        }
        let geom = c.sin_i / c.length;
        let mut v_cap = [0.0; MAX_LAYERS];
        let mut kv_arr = [0.0; MAX_LAYERS];
        let mut h_cap = [0.0; MAX_LAYERS];
        let mut kh_arr = [0.0; MAX_LAYERS];

        let jz = vertical_hydrostatic_gradients(c, &opening, cfg.vertical_pressure_gradient);

        for i in 0..c.n {
            let lp = c.layers[i];
            let span = lp.span();
            let side = lp.kh_m_h * lp.dz * geom;
            h_cap[i] = side;
            kh_arr[i] = side / span;
            let vc = c.v_contact[i] * jz[i];
            v_cap[i] = vc;
            kv_arr[i] = if i + 1 < c.n {
                vc / span
            } else if cfg.physical_basal_kv {
                (vc / span).max(1.0 / 24.0)
            } else {
                1.0 / 24.0
            };
        }

        let mut allowed = f64::INFINITY;
        let mut caps = [0.0; MAX_LAYERS];
        for i in (0..c.n).rev() {
            let lp = c.layers[i];
            let w = (opening[i] - lp.guard).max(0.0);
            caps[i] = v_cap[i].min(allowed);
            allowed = ((lp.limit - opening[i]) / dt
                + (kv_arr[i] * w).min(caps[i])
                + (kh_arr[i] * w).min(h_cap[i])
                - supply[i])
                .max(0.0);
        }

        let mut down = 0.0;
        volume = [0.0; MAX_LAYERS];
        for i in 0..c.n {
            let lp = c.layers[i];
            let recharge = supply[i] + down / dt;
            let w = opening[i] - lp.guard;
            let (q, r) = d6::losses(w, recharge, dt, kv_arr[i], kh_arr[i], caps[i], h_cap[i]);
            let down_in = down;
            let before = opening[i] + supply[i] * dt + down_in;
            let side = r.min(before);
            down = q.min(before - side);
            c.state[i] = opening[i] + supply[i] * dt + down_in - side - down;
            volume[i] = side * c.area;
            c.outlet_m3 += volume[i];
        }
        c.deep_m3 += down * c.area;
    }
}

/// Pure vertical drainage pass within a single column (no lateral flow).
fn step_column_vertical(c: &mut Column, dt: f64, cfg: SolverConfig) {
    let opening = c.state;
    let jz = vertical_hydrostatic_gradients(c, &opening, cfg.vertical_pressure_gradient);
    let mut v_cap = [0.0; MAX_LAYERS];
    let mut kv_arr = [0.0; MAX_LAYERS];
    for i in 0..c.n {
        let span = c.layers[i].span();
        let vc = c.v_contact[i] * jz[i];
        v_cap[i] = vc;
        kv_arr[i] = if i + 1 < c.n {
            vc / span
        } else if cfg.physical_basal_kv {
            (vc / span).max(1.0 / 24.0)
        } else {
            1.0 / 24.0
        };
    }
    let mut allowed = f64::INFINITY;
    let mut caps = [0.0; MAX_LAYERS];
    for i in (0..c.n).rev() {
        let lp = c.layers[i];
        let w = (opening[i] - lp.guard).max(0.0);
        caps[i] = v_cap[i].min(allowed);
        allowed =
            ((lp.limit - opening[i]) / dt + (kv_arr[i] * w).min(caps[i]) - c.source[i]).max(0.0);
    }
    let mut down = 0.0;
    for i in 0..c.n {
        let lp = c.layers[i];
        let recharge = c.source[i] + down / dt;
        let w = opening[i] - lp.guard;
        let (q, _) = d6::losses(w, recharge, dt, kv_arr[i], 0.0, caps[i], 0.0);
        let down_in = down;
        let before = opening[i] + c.source[i] * dt + down_in;
        down = q.min(before);
        c.state[i] = opening[i] + c.source[i] * dt + down_in - down;
    }
    c.deep_m3 += down * c.area;
}

/// 1D semi-implicit Finite-Volume HSB lateral step coupled to layered D6 columns.
fn step_hsb_coupled(line: &mut [Column], dt: f64, cfg: SolverConfig, ws: &mut Workspace) {
    let n = line.len();
    ws.ensure(n);

    // Phase 1: Vertical recharge & basal drainage.
    for c in line.iter_mut() {
        step_column_vertical(c, dt, cfg);
    }

    // Extract opening column head h_old, effective drainable porosity f_eff, and layer transmissivities.
    let mut any_mobile = false;
    for x in 0..n {
        let c = &line[x];
        let mob = c.mobile_depth();
        if mob > 0.0 {
            any_mobile = true;
        }
        let (h0, f_wt) = c.head_from_mobile(mob);
        let (t_tot, t_lay) = c.transmissivity_from_layers();
        ws.h_old[x] = h0;
        ws.h[x] = h0;
        ws.f_eff[x] = if h0 > 1e-12 { mob / h0 } else { f_wt };
        ws.t_col[x] = t_tot;
        ws.layer_t[x] = t_lay;
        ws.pinned[x] = false;
    }

    if !any_mobile {
        for c in line.iter_mut() {
            c.redistribute_excess();
        }
        return;
    }

    // Phase 2: Semi-implicit tridiagonal HSB solve with active-set obstacle `h_x <= D_x`.
    let max_iter = cfg.max_picard.max(1);
    for _iter in 0..max_iter {
        for x in 0..n {
            let t = line[x].transmissivity_at_head(ws.h[x]);
            ws.t_col[x] = t;
            ws.k_adv[x] = if ws.h[x] > 1e-12 {
                t / ws.h[x]
            } else {
                line[x].layers[line[x].n - 1].kh_m_h
            };
        }

        for x in 0..n {
            let cap_rate = line[x].area * ws.f_eff[x] / dt;
            ws.a[x] = 0.0;
            ws.b[x] = cap_rate;
            ws.c[x] = 0.0;
            ws.d[x] = cap_rate * ws.h_old[x];
        }

        for x in 0..(n - 1) {
            let ds = 0.5 * (line[x].length + line[x + 1].length);
            let wf = line[x].face_down;
            let dz_bed = line[x].z_bed - line[x + 1].z_bed;
            let slope_bed = dz_bed / ds;

            if slope_bed >= 0.0 {
                let g_adv = wf * ws.k_adv[x] * slope_bed;
                ws.b[x] += g_adv;
                ws.a[x + 1] -= g_adv;
            } else {
                let g_adv = wf * ws.k_adv[x + 1] * (-slope_bed);
                ws.c[x] -= g_adv;
                ws.b[x + 1] += g_adv;
            }

            let t_face = 0.5 * (ws.t_col[x] + ws.t_col[x + 1]);
            let g_diff = wf * t_face / ds;
            let g_l = g_diff * line[x].cos_i;
            let g_r = g_diff * line[x + 1].cos_i;
            ws.b[x] += g_l;
            ws.c[x] -= g_r;
            ws.a[x + 1] -= g_l;
            ws.b[x + 1] += g_r;
        }

        {
            let x = n - 1;
            let wf = line[x].face_down;
            let g_adv = wf * ws.k_adv[x] * line[x].sin_i;
            ws.b[x] += g_adv;
            if cfg.outlet_bc == OutletBc::DirichletZero {
                let g_diff = wf * (0.5 * ws.t_col[x]) * line[x].cos_i / (0.5 * line[x].length);
                ws.b[x] += g_diff;
            }
        }

        for x in 0..n {
            if ws.pinned[x] {
                ws.a[x] = 0.0;
                ws.b[x] = 1.0;
                ws.c[x] = 0.0;
                ws.d[x] = line[x].total_depth;
            }
        }

        // Thomas algorithm: O(N), zero heap allocation.
        for x in 1..n {
            let m = ws.a[x] / ws.b[x - 1];
            ws.b[x] -= m * ws.c[x - 1];
            ws.d[x] -= m * ws.d[x - 1];
        }
        ws.h_next[n - 1] = (ws.d[n - 1] / ws.b[n - 1]).max(0.0);
        for x in (0..(n - 1)).rev() {
            ws.h_next[x] = ((ws.d[x] - ws.c[x] * ws.h_next[x + 1]) / ws.b[x]).max(0.0);
        }

        // Recompute exact conservative face volumes consistent with this solve.
        for x in 0..(n - 1) {
            let ds = 0.5 * (line[x].length + line[x + 1].length);
            let wf = line[x].face_down;
            let dz_bed = line[x].z_bed - line[x + 1].z_bed;
            let slope_bed = dz_bed / ds;
            let q_adv = if slope_bed >= 0.0 {
                wf * ws.k_adv[x] * slope_bed * ws.h_next[x]
            } else {
                -wf * ws.k_adv[x + 1] * (-slope_bed) * ws.h_next[x + 1]
            };
            let t_face = 0.5 * (ws.t_col[x] + ws.t_col[x + 1]);
            let q_diff = wf * t_face / ds
                * (ws.h_next[x] * line[x].cos_i - ws.h_next[x + 1] * line[x + 1].cos_i);
            ws.flux_m3[x] = (q_adv + q_diff) * dt;
        }
        {
            let x = n - 1;
            let wf = line[x].face_down;
            let mut q = wf * ws.k_adv[x] * line[x].sin_i * ws.h_next[x];
            if cfg.outlet_bc == OutletBc::DirichletZero {
                q += wf * (0.5 * ws.t_col[x]) * line[x].cos_i * ws.h_next[x]
                    / (0.5 * line[x].length);
            }
            ws.flux_m3[x] = q * dt;
        }

        let mut active_changed = false;
        let mut max_diff = 0.0_f64;
        for x in 0..n {
            let d_max = line[x].total_depth;
            if ws.h_next[x] > d_max + 1e-12 {
                ws.h_next[x] = d_max;
                if !ws.pinned[x] {
                    ws.pinned[x] = true;
                    active_changed = true;
                }
            } else if ws.pinned[x] {
                let q_in = if x > 0 { ws.flux_m3[x - 1] } else { 0.0 };
                let q_out = ws.flux_m3[x];
                let excess = line[x].area * ws.f_eff[x] * (ws.h_old[x] - d_max) + q_in - q_out;
                if excess < -1e-12 {
                    ws.pinned[x] = false;
                    active_changed = true;
                }
            }
            max_diff = max_diff.max((ws.h_next[x] - ws.h[x]).abs());
            ws.h[x] = ws.h_next[x];
        }
        if !active_changed && max_diff < 1e-11 {
            break;
        }
    }

    // Exact pre-transfer positivity safeguard: ensure every column satisfies
    // `avail_mob_m3 + in_m3 >= out_m3` before committing face volumes.
    for _ in 0..n.min(8) {
        let mut adjusted = false;
        for x in 0..n {
            let avail_m3 = line[x].mobile_depth() * line[x].area;
            let in_up = if x > 0 {
                ws.flux_m3[x - 1].max(0.0)
            } else {
                0.0
            };
            let in_down = (-ws.flux_m3[x]).max(0.0);
            let out_down = ws.flux_m3[x].max(0.0);
            let out_up = if x > 0 {
                (-ws.flux_m3[x - 1]).max(0.0)
            } else {
                0.0
            };
            let supply_m3 = avail_m3 + in_up + in_down;
            let demand_m3 = out_down + out_up;
            if demand_m3 > supply_m3 && demand_m3 > 0.0 {
                let s = (supply_m3 / demand_m3).clamp(0.0, 1.0);
                if out_down > 0.0 {
                    ws.flux_m3[x] *= s;
                }
                if out_up > 0.0 {
                    ws.flux_m3[x - 1] *= s;
                }
                adjusted = true;
            }
        }
        if !adjusted {
            break;
        }
    }

    // Phase 3: Apply conservative face transfers simultaneously across layers.
    for x in 0..n {
        ws.in_vol[x] = [0.0; MAX_LAYERS];
        ws.out_vol[x] = [0.0; MAX_LAYERS];
    }

    for x in 0..n {
        let f_m3 = ws.flux_m3[x];
        if f_m3.abs() < 1e-18 {
            continue;
        }
        line[x].outlet_m3 += f_m3;
        if f_m3 > 0.0 {
            let debits = split_by_transmissivity(&line[x], f_m3, &ws.layer_t[x]);
            for i in 0..line[x].n {
                ws.out_vol[x][i] += debits[i];
            }
            if x + 1 < n {
                for (i, &v) in debits.iter().enumerate() {
                    if v != 0.0 {
                        for j in 0..line[x + 1].n {
                            ws.in_vol[x + 1][j] += v * line[x + 1].map_from_up[i][j];
                        }
                    }
                }
            }
        } else {
            let rev_m3 = -f_m3;
            let debits = split_by_transmissivity(&line[x + 1], rev_m3, &ws.layer_t[x + 1]);
            for i in 0..line[x + 1].n {
                ws.out_vol[x + 1][i] += debits[i];
            }
            for (i, &v) in debits.iter().enumerate() {
                if v != 0.0 {
                    for j in 0..line[x].n {
                        ws.in_vol[x][j] += v * line[x].map_from_down[i][j];
                    }
                }
            }
        }
    }

    for x in 0..n {
        let c = &mut line[x];
        let mut net_vol = [0.0; MAX_LAYERS];
        let mut floor = [0.0; MAX_LAYERS];
        let mut deficit_m3 = 0.0;
        for i in 0..c.n {
            let before = c.state[i];
            net_vol[i] = ws.in_vol[x][i] - ws.out_vol[x][i];
            floor[i] = c.layers[i].guard.min(before);
            let after = before + net_vol[i] / c.area;
            if after < floor[i] {
                let fix_m3 = (floor[i] - after) * c.area;
                net_vol[i] += fix_m3;
                deficit_m3 += fix_m3;
            }
        }
        if deficit_m3 > 0.0 {
            for i in 0..c.n {
                let after = c.state[i] + net_vol[i] / c.area;
                let avail_m3 = (after - c.layers[i].guard).max(0.0) * c.area;
                let take_m3 = deficit_m3.min(avail_m3);
                net_vol[i] -= take_m3;
                deficit_m3 -= take_m3;
                if deficit_m3 <= 0.0 {
                    break;
                }
            }
        }
        if deficit_m3 > 0.0 {
            for i in 0..c.n {
                let after = c.state[i] + net_vol[i] / c.area;
                let avail_m3 = (after - floor[i]).max(0.0) * c.area;
                let take_m3 = deficit_m3.min(avail_m3);
                net_vol[i] -= take_m3;
                deficit_m3 -= take_m3;
                if deficit_m3 <= 0.0 {
                    break;
                }
            }
        }
        for i in 0..c.n {
            c.state[i] += net_vol[i] / c.area;
        }
    }

    // Phase 4: Vertical hydrostatic equilibration (no double recharge or double basal debit)
    // followed by upward excess redistribution to surface return.
    for c in line.iter_mut() {
        let saved_src = c.source;
        c.source.fill(0.0);
        let saved_bot = c.v_contact[c.n - 1];
        c.v_contact[c.n - 1] = 0.0;
        step_column_vertical(c, dt, cfg);
        c.v_contact[c.n - 1] = saved_bot;
        c.source = saved_src;
        c.redistribute_excess();
    }
}

fn split_by_transmissivity(c: &Column, vol_m3: f64, t_lay: &Layers) -> Layers {
    let mut out = [0.0; MAX_LAYERS];
    let t_sum: f64 = t_lay[..c.n].iter().sum();
    if t_sum > 0.0 {
        for i in 0..c.n {
            out[i] = vol_m3 * (t_lay[i] / t_sum);
        }
    } else {
        for i in 0..c.n {
            out[i] = vol_m3 * (c.layers[i].dz / c.total_depth);
        }
    }
    out
}

/// Advance the hillslope by one hour (`steps` internal substeps of length `1 / steps` h).
pub fn advance_hour(line: &mut [Column], steps: usize, cfg: SolverConfig, ws: &mut Workspace) {
    let dt = 1.0 / steps as f64;
    if cfg.use_hsb {
        for _ in 0..steps {
            step_hsb_coupled(line, dt, cfg, ws);
        }
    } else {
        for _ in 0..steps {
            step_d6_kinematic(line, dt, cfg);
        }
        for c in line.iter_mut() {
            c.redistribute_excess();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn build_uniform(
        n: usize,
        l_hill: f64,
        w_top: f64,
        w_bot: f64,
        grade: f64,
        layers: &[LayerProps],
        bed_k: Option<f64>,
    ) -> Vec<Column> {
        let ds = l_hill / n as f64;
        let depth: f64 = layers.iter().map(|l| l.dz).sum();
        let sin_i = grade.atan().sin();
        let mut z_top = 1000.0;
        let mut cols = Vec::with_capacity(n);
        for x in 0..n {
            let w0 = w_top + (w_bot - w_top) * (x as f64 / n as f64);
            let w1 = w_top + (w_bot - w_top) * ((x + 1) as f64 / n as f64);
            let drop = ds * sin_i;
            let z_bed = (z_top - 0.5 * drop) - depth;
            cols.push(Column::new(
                ds,
                0.5 * (w0 + w1),
                w1,
                grade,
                z_bed,
                layers,
                bed_k,
                10.0,
            ));
            z_top -= drop;
        }
        link_columns(&mut cols);
        cols
    }

    fn ledger_residual(opening_m3: f64, input_m3: f64, line: &[Column]) -> f64 {
        let closing: f64 = line.iter().map(|c| c.total_stock_m3()).sum();
        let deep: f64 = line.iter().map(|c| c.deep_m3).sum();
        let ret: f64 = line.iter().map(|c| c.return_m3).sum();
        let out = line.last().map_or(0.0, |c| c.outlet_m3);
        (opening_m3 + input_m3 - closing - deep - ret - out).abs()
    }

    #[test]
    fn hsb_accelerates_low_peclet_toe_drying_and_conserves_volume() {
        let layers = [
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
        ];
        let mut kin = build_uniform(6, 60.0, 100.0, 100.0, 0.05, &layers, Some(0.0018e-3));
        let mut hsb = kin.clone();
        for c in &mut kin {
            c.set_uniform_mobile_fraction(1.0);
        }
        for c in &mut hsb {
            c.set_uniform_mobile_fraction(1.0);
        }
        let open_k: f64 = kin.iter().map(|c| c.total_stock_m3()).sum();
        let open_h: f64 = hsb.iter().map(|c| c.total_stock_m3()).sum();
        let mut ws = Workspace::new(6);
        for _ in 0..4 {
            advance_hour(&mut kin, 8, SolverConfig::d6_kinematic(), &mut ws);
            advance_hour(&mut hsb, 8, SolverConfig::hsb_default(), &mut ws);
        }
        assert!(kin[5].layer_mobile_fraction(0) > 0.99);
        assert!(hsb[5].layer_mobile_fraction(0) < 0.05);
        assert!(ledger_residual(open_k, 0.0, &kin) < 1e-11);
        assert!(ledger_residual(open_h, 0.0, &hsb) < 1e-11);
    }

    #[test]
    fn hsb_is_unconditionally_stable_at_high_cfl() {
        let layers = [
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
        ];
        // N=60 on 60 m with steps=1/h => CFL_diff > 13, CFL_adv > 1.1.
        let mut line = build_uniform(60, 60.0, 100.0, 100.0, 0.05, &layers, Some(0.0018e-3));
        for c in &mut line {
            c.set_uniform_mobile_fraction(1.0);
        }
        let open: f64 = line.iter().map(|c| c.total_stock_m3()).sum();
        let mut ws = Workspace::new(60);
        for _ in 0..24 {
            advance_hour(&mut line, 1, SolverConfig::hsb_default(), &mut ws);
        }
        for c in &line {
            for i in 0..c.n {
                assert!(c.state[i].is_finite() && c.state[i] >= 0.0);
            }
        }
        assert!(ledger_residual(open, 0.0, &line) < 1e-10);
    }

    #[test]
    fn physical_basal_kv_removes_free_drainage_throttle() {
        let layers = [
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
        ];
        let mut legacy = build_uniform(6, 300.0, 100.0, 100.0, 0.30, &layers, None);
        let mut fixed = legacy.clone();
        for c in &mut legacy {
            c.set_uniform_mobile_fraction(1.0);
        }
        for c in &mut fixed {
            c.set_uniform_mobile_fraction(1.0);
        }
        let mut ws = Workspace::new(6);
        advance_hour(&mut legacy, 8, SolverConfig::d6_kinematic(), &mut ws);
        advance_hour(&mut fixed, 8, SolverConfig::d6_basal_fix(), &mut ws);
        assert!(legacy[5].layer_mobile_fraction(0) > 0.90);
        assert!(fixed[5].layer_mobile_fraction(0) < 0.01);
    }

    #[test]
    fn vertical_hydrostatic_overburden_accelerates_pan_drainage() {
        let layers = [
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 0.0),
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 0.0),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 0.0),
            LayerProps::new(0.1, 0.00276, 0.03327, 0.002, 0.0), // 2 mm/h pan
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 0.0), // unsaturated subsoil
        ];
        let mut unit = build_uniform(1, 50.0, 100.0, 100.0, 0.0, &layers, None);
        for i in 0..4 {
            unit[0].state[i] = unit[0].layers[i].limit;
        }
        unit[0].state[4] = unit[0].layers[4].guard;
        let mut hydro = unit.clone();
        let open = unit[0].total_stock_m3();
        let mut ws = Workspace::new(1);
        let mut cfg_h = SolverConfig::d6_basal_fix();
        cfg_h.vertical_pressure_gradient = true;
        for _ in 0..4 {
            advance_hour(&mut unit, 8, SolverConfig::d6_basal_fix(), &mut ws);
            advance_hour(&mut hydro, 8, cfg_h, &mut ws);
        }
        assert!(unit[0].layer_mobile_fraction(0) > 0.20);
        assert!(hydro[0].layer_mobile_fraction(0) < 0.01);
        assert!(ledger_residual(open, 0.0, &unit) < 1e-11);
        assert!(ledger_residual(open, 0.0, &hydro) < 1e-11);
    }

    #[test]
    fn troch_convergent_hsb_reduces_forced_surface_return() {
        let layers = [LayerProps::new(0.5, 0.025, 0.175, 1.0, 1.0); 4];
        let mut kin = build_uniform(25, 100.0, 38.2, 5.0, 0.05, &layers, Some(0.0));
        let mut hsb = kin.clone();
        for c in &mut kin {
            c.set_uniform_mobile_fraction(1.0);
        }
        for c in &mut hsb {
            c.set_uniform_mobile_fraction(1.0);
        }
        let open = kin.iter().map(|c| c.total_stock_m3()).sum::<f64>();
        let mut ws = Workspace::new(25);
        for _ in 0..(5 * 24) {
            advance_hour(&mut kin, 8, SolverConfig::d6_kinematic(), &mut ws);
            advance_hour(&mut hsb, 8, SolverConfig::hsb_default(), &mut ws);
        }
        let ret_kin: f64 = kin.iter().map(|c| c.return_m3).sum();
        let ret_hsb: f64 = hsb.iter().map(|c| c.return_m3).sum();
        assert!(ret_hsb < 0.5 * ret_kin);
        assert!(hsb.last().unwrap().outlet_m3 > 2.0 * kin.last().unwrap().outlet_m3);
        assert!(ledger_residual(open, 0.0, &kin) < 1e-10);
        assert!(ledger_residual(open, 0.0, &hsb) < 1e-10);
    }

    #[test]
    fn d6_kinematic_mode_matches_production_d6_sweep() {
        // Verify that `SolverConfig::d6_kinematic()` in `hsb.rs` reproduces
        // production `d6::sweep` to machine precision on an identical column.
        let layers = [
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.1, 0.00276, 0.03327, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
            LayerProps::new(0.2, 0.00553, 0.06655, 0.270, 6.75),
        ];
        let mut hsb_line = build_uniform(2, 100.0, 100.0, 100.0, 0.30, &layers, Some(0.0018e-3));
        for c in &mut hsb_line {
            c.set_uniform_mobile_fraction(1.0);
        }

        let mut d6_line: Vec<d6::Batch> = hsb_line
            .iter()
            .map(|c| {
                let mut b = d6::Batch::new(c.n, c.area, None);
                let geom = c.sin_i / c.length;
                for i in 0..c.n {
                    let lp = c.layers[i];
                    let side = lp.kh_m_h * lp.dz * geom;
                    b.dz[i] = lp.dz;
                    b.state[i] = c.state[i];
                    b.rates[i] = d6::Rates {
                        guard: lp.guard,
                        limit: lp.limit,
                        kv: if i + 1 < c.n {
                            c.v_contact[i] / lp.span()
                        } else {
                            1.0 / 24.0
                        },
                        kh: side / lp.span(),
                        vertical: c.v_contact[i],
                        horizontal: side,
                    };
                }
                b.set_input(0.0);
                b
            })
            .collect();

        let mut ws = Workspace::new(2);
        advance_hour(&mut hsb_line, 8, SolverConfig::d6_kinematic(), &mut ws);
        d6::sweep(&mut d6_line);

        for (c, b) in hsb_line.iter().zip(&d6_line) {
            for i in 0..c.n {
                assert!(
                    (c.state[i] - b.state[i]).abs() < 1e-15,
                    "layer {i}: {} vs {}",
                    c.state[i],
                    b.state[i]
                );
            }
            assert!((c.deep_m3 / c.area - b.deep).abs() < 1e-15);
            assert!((c.outlet_m3 / c.area - b.lateral()).abs() < 1e-15);
        }
    }
}
