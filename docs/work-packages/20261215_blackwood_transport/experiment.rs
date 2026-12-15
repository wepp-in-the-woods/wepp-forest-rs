// Sensitivity experiment only. Keep the MC4 hydrograph for water routing.
// For daily sediment use the volume and peak above bed capacity. Keep
// the original spatial shape (head to side ratio) and all incoming mass.
let controls = EXPERIMENT.get_or_init(|| {
    let t = std::env::var("BED_T").unwrap().parse::<f64>().unwrap();
    let mode = std::env::var("MODE").unwrap();
    assert!(t.is_finite() && t >= 0.);
    (t,mode)
});
let g = &state.geometry;
let capacity = controls.0 * f64::from(g.width) * f64::from(g.slope);
// Source accounting bounds. Estimate the daily mixed fraction of
// each component using the discharges from immediate parents. The
// mixture does not track residence time. No hydraulic rerouting.
let exclude = match controls.1.as_str() {
    "exclude_base" => Some((false, true)),
    "exclude_lateral" => Some((true, false)),
    "exclude_both" => Some((true, true)),
    _ => None,
};
let mut fraction = 0.;
let (active, active_peak) = if let Some((lat, base)) = exclude {
    let from_parents = upstream.clone().map(|v| f64::from(v.volume)*v.fraction).sum::<f64>();
    let from_hills = h.iter().map(|v| {
        (if lat {f64::from(v.lateral)} else {0.}) + (if base {f64::from(v.base)} else {0.})
    }).sum::<f64>();
    let input = upstream.clone().map(|v| f64::from(v.volume)).sum::<f64>()
        + h.iter().map(|v| f64::from(v.surface)+f64::from(v.lateral)+f64::from(v.base)).sum::<f64>()
        + f64::from(local);
    if input > 0. {
        fraction = ((from_parents+from_hills)/input).clamp(0.,1.);
    }
    let keep = (1.-fraction) as f32;
    (volume*keep,peak*keep)
} else if capacity == 0. {
    (volume, peak)
} else {
    // Same trapezoid rule as route_network. Water below capacity is
    // still in the channel. No change to groundwater or outlet discharge.
    let q = |v: f32| (f64::from(v)-capacity).max(0.);
    let v = out.windows(2).map(|p| (q(p[0])+q(p[1]))*0.5*f64::from(DT)).sum::<f64>();
    ((v as f32).min(volume), q(peak) as f32)
};
let sources = [
    h.iter().map(|v| v.surface as f64).sum::<f64>(),
    h.iter().map(|v| v.lateral as f64).sum::<f64>(),
    f64::from(admitted_base),
    f64::from(local),
];
let upstream_surface = upstream.clone().map(|v| v.surface_input).sum::<f64>();
let surface_input = upstream_surface + sources[0] + sources[3].max(0.);
let bed_k = state.bed.erodibility;
if (controls.1 == "no_surface" && surface_input == 0.) || controls.1 == "no_erosion" {
    // Source diagnostic only. Preserve transport of incoming sediment.
    state.bed.erodibility = 0.;
}
let top = h[2].surface + upstream_volume;
let side = profile_lateral(top, volume - top);
let head = std::array::from_fn(|k| h[2].classes[k]+incoming_classes[k]);
let sides = std::array::from_fn(|k| h[0].classes[k]+h[1].classes[k]);
let supplied = head.iter().sum::<f64>() + sides.iter().sum::<f64>();
let mut stranded = 0.;
let sediment = if capacity == 0. && exclude.is_none() {
    sediment_reach(g,&h,upstream_volume,incoming_classes,volume,peak,
        section.chntcr*0.021,section.chnnbr,&state.particles,&mut state.bed)?
} else if active <= 0.001 || active_peak <= 0. {
    // Same daily activity threshold as sediment_reach. Account for all
    // impinging load explicitly as terminal deposition in this diagnostic.
    stranded = supplied;
    ReachSediment { deposited_kg: supplied, ..Default::default() }
} else {
    sediment_step(g,head,sides,top,side,active,active_peak,
        Clock::Daily(f64::from(active/active_peak)),section.chntcr*0.021,
        section.chnnbr,&state.particles,&mut state.bed)?
};
state.bed.erodibility = bed_k;
let intervals = None;
let diagnostic = [sources[0],sources[1],sources[2],sources[3],surface_input,capacity,
    f64::from(active), f64::from(active_peak), stranded];
