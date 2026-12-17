//! One frozen hillslope day with zero initial routing storage. Times in
//! seconds after midnight. All depths refer to the entire plane.
pub struct Input<'a> {
    /// Total generated depth in each minute, metres, before diagnostic routing.
    pub excess_m: &'a [f64; 1440],
    pub rain_m: &'a [f64; 1440],
    pub length_m: f64,
    /// Unit discharge q = alpha h^(3/2) in m²/s.
    pub alpha: f64,
    pub slope: f64,
    pub critical_pa: f64,
}

/// Constant outlet flux over [start_s, end_s). Gaps have zero flux.
#[derive(Debug, Clone, Copy)]
pub struct Flux {
    pub start_s: f64,
    pub end_s: f64,
    pub depth_m: f64,
}

#[derive(Debug, Default)]
pub struct Output {
    /// Ordered disjoint intervals within the day.
    pub fluxes: Vec<Flux>,
    /// Water still in transit at midnight, metres.
    pub storage_m: f64,
    /// Accepted hydraulic time steps and rejected attempts.
    pub advances: usize,
    pub rejected: usize,
    /// Optional ordered erosion interval ends in seconds, ending at 86400.
    /// Empty selects the common 300 s grid.
    pub erosion_ends_s: Vec<f64>,
}
