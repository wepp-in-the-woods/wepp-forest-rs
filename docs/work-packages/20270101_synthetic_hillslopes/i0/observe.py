from pathlib import Path

p = Path("src/continuous/driver.rs")
s = p.read_text()


def add(anchor, code):
    global s
    assert s.count(anchor) == 1, anchor
    s = s.replace(anchor, code + "\n" + anchor)


add(
    "            let transit_in = state.event.transit.volume();",
    """            let observe = |h: usize, c: &soil::Column| {
                let scale = mineral * f64::from(area_m2);
                let sum = |f: fn(&soil::Layer) -> f64| c.layers.iter().map(f).sum::<f64>();
                let water = scale * soil::stock(c);
                let room = scale * sum(|l| (f64::from(l.ul) - f64::from(l.ice) - f64::from(l.st)).max(0.));
                let capacity = scale * sum(|l| f64::from(l.ul) + f64::from(l.dz) * f64::from(l.wp));
                let depth = sum(|l| f64::from(l.dz));
                let ice = scale * sum(|l| f64::from(l.ice).abs());
                let least = c.layers.iter().map(|l| f64::from(l.st)).fold(0., f64::min);
                eprintln!("S,{julian},{index},{h},{mineral},{water},{room},{capacity},{depth},{ice},{least}");
            };
            if julian <= 14 {
                observe(0, column);
            }
            if julian == 1 {
                eprintln!("G,{index},{},{},{},{:?},{},{}", plane.fwidth,plane.slplen,plane.azm,
                    plane.elevation,plane.points[0].slpinp,plane.points.last().unwrap().slpinp);
            }""",
)
add(
    "                        pending = (0., 0.);",
    """                        if julian == 7 && h == 5 { observe(6, column); }""",
)
add(
    "                transfer.direct_m2 = partition.direct.map(|x| x * f64::from(length));",
    """                if julian <= 14 {
                    let trace = history.as_ref().unwrap();
                    let a = f64::from(area);
                    for h in 0..24 {
                        let input = trace.intake.iter().filter(|v| (v.at_s / 3600.) as usize == h).map(|v|v.volume()).sum::<f64>();
                        eprintln!("H,{julian},{index},{h},{},{},{},{},{},{},{},{},{}", partition.rain[h]*a, f64::from(partition.soil[h])*a,
                            partition.direct[h]*a,trace.rock_m[h]*a,trace.returns_m3[h],input,lateral_in[h],lateral_out[h],line.unwrap().exchanges(h));
                    }
                }""",
)
add(
    "                transfer.audit.plane(",
    """                if julian <= 14 {
                    eprintln!("D,{julian},{index},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                       a,f64::from(net)*a,f64::from(entered)*a,h.intake.iter().map(|x|x.volume()).sum::<f64>(),
                       (opening.mobile_m+opening.retained_m)*a,(surface_stock.mobile_m+surface_stock.retained_m)*a,
                       transit_in,state.event.transit.volume(),flow.water.iter().sum::<f64>()*a,
                       h.returns_m3.iter().sum::<f64>(),lateral_in.iter().copied().map(f64::from).sum::<f64>(),to_m3(lateral),
                       to_m3(deep),to_m3(tile),if mineral==0. {0.} else {et*a},initial_soil*a,mineral*soil::stock(column)*a);
                }""",
)
add(
    "                    let event = volume > 0.;",
    """                    if julian <= 14 { eprintln!("M,{julian},{det},{dep},{mass}"); }""",
)
p.write_text(s)
