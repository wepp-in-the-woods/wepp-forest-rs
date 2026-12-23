// Insert just before Job::route calls Reach::solve in a scratch checkout.
// Each reach emits one file in the scratch working directory per window.
let window = match (d.year, d.mon, d.day) {
    (1996, 12, _) | (1997, 1, 1..=8) => "jan97",
    (2005, 12, _) | (2006, 1, 1..=8) => "dec05",
    (2016, 12, _) | (2017, 1, 1..=14) => "jan17",
    (2018, 3, _) | (2018, 4, 1..=14) => "apr18",
    (2021, 9, _) | (2021, 10, 1..=31) => "oct21",
    _ => "",
};
if !window.is_empty() {
    let mut bytes = Vec::new();
    macro_rules! put {
        ($($v:expr),+)=>{$(bytes.extend_from_slice(&$v.to_le_bytes());)+};
    }
    let r = &state.reach;
    if d.day == 1 && matches!(d.mon, 12 | 3 | 9) {
        let g = &state.geometry;
        put!(g.width, g.length, g.slope, g.rough, g.focal, (state.parents.len() as u32));
        for p in &state.parents { put!((*p as u32)); }
        for h in &state.hills { put!((*h as i32)); }
        put!(r.prev_side, r.prev_top, r.prev_outlet, r.prev_ref, r.undershoot,
             r.storage, (r.capped as u32), (r.nodes.len() as u32));
        for v in &r.nodes { put!(v); }
        put!(r.reference.step, (r.reference.peaks.len() as u32));
        for &(i,v) in &r.reference.peaks { put!(i,v); }
    }
    put!((d.year as i32), (j as u32));
    for v in sources.head[1..].iter().chain(&sources.side[1..]) { put!(v); }
    for v in flux.exchange_m3.iter() { put!(v); }
    for v in &sources.amounts { put!(v); }
    let mut file = fs::OpenOptions::new().create(true).append(true).open(format!("snap/{window}-{index}"))?;
    file.write_all(&bytes)?;
}
