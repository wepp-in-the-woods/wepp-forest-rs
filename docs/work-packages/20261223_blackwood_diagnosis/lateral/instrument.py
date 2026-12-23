"""Scratch-only counterfactuals at the May 19 soil boundary, after the original history."""

from build import change


def instrument(src):
    change(
        src / "daily_et.rs",
        "pub(super) struct DailyEt {",
        "#[derive(Clone)]\npub(super) struct DailyEt {",
    )
    soil = src / "soil.rs"
    text = soil.read_text()
    method = text[
        text.index("    pub fn drain_hourly(") : text.index("\n}\n\n// Forest INFPAR")
    ]
    probe = (
        method.replace("fn drain_hourly(", "fn measure(")
        .replace(
            "    ) -> (Depth, Depth, Depth) {",
            """        legacy: bool,
    ) -> ((Depth, Depth, Depth), Depth, Depth, usize) {
        let mut unsupported = 0.;
        let mut mask = 0usize;""",
        )
        .replace(
            "wet_depth += l.dz as Depth;", "wet_depth += l.dz as Depth; mask |= 1 << i;"
        )
        .replace(
            """        for i in 0..self.layers.len() {
            if !self.has_lateral_drainage_support(i) {""",
            """        for i in 0..self.layers.len() {
            let eligible = self.has_lateral_drainage_support(i);
            if !legacy && !eligible {""",
        )
        .replace("left -= draw;", "left -= draw; if !eligible { unsupported += draw; }")
        .replace(
            "(lateral - left, surface, tile)",
            "((lateral - left, surface, tile), wet_depth, unsupported, mask)",
        )
    )
    assert "if !legacy" in probe and "mask |=" in probe
    change(soil, method, method + "\n" + probe)
    driver = src / "driver.rs"
    change(
        driver,
        "            let lateral_in = transfer.hourly_volume",
        """            let observe = d.year == 2005 && julian == 139;
            let before = if observe { soil::stock(column) } else { 0. };
            let lateral_in = transfer.hourly_volume""",
    )
    change(
        driver,
        "                deep += column.percolate(supply as Depth + lateral_in[h] / area as Depth)?;",
        """                let input = supply as Depth + lateral_in[h] / area as Depth;
                let percolation = column.percolate(input)?;
                deep += percolation;""",
    )
    change(
        driver,
        "                let flux = column.drain_hourly(entered, gradient, length, phase.pipe.as_ref());",
        """                let flux = if observe {
                    let (flux,wet,bad,mask) = column.measure(entered, gradient, length, phase.pipe.as_ref(), false);
                    eprintln!("P,D,{},{},{},{},{},{},{},{},{},{},{},{},{},{}",index+1,h+1,area,input,lateral_in[h],0,percolation,flux.0,flux.1,wet,bad,mask,soil::stock(column),supply);
                    flux
                } else {column.drain_hourly(entered, gradient, length, phase.pipe.as_ref())};""",
    )
    text = driver.read_text()
    loop = text[
        text.index("            for hour in (if distributed") : text.index(
            "            let Drainage {"
        )
    ]
    assert loop.count("column.drain_hourly") == 1
    shadow = (
        loop.replace(
            "for hour in (if distributed { 23 } else { 0 })..substeps {",
            """for hour in (if distributed { 23 } else { 0 })..substeps {
                let mut input = 0.;
                let mut percolation = 0.;
                let ret = if distributed {0.} else {transfer.hourly_return_volume[hour] as Depth};
                let incoming = match variant {
                    "R" => ret + transfer.lateral_volume as Depth / 24.,
                    "Z" => ret,
                    _ => lateral_in[hour]
                };""",
        )
        .replace("f64::from(transfer.hourly_volume[hour])", "f64::from(incoming)")
        .replace("lateral_in[hour] / area", "incoming / area")
        .replace(
            "partition.as_ref().unwrap().soil[hour] as Depth",
            '(if variant.starts_with("U") { fin as Depth / 24. } else { partition.as_ref().unwrap().soil[hour] as Depth })',
        )
        .replace(
            "deep += column.percolate(hour_input)",
            "input = hour_input; percolation = column.percolate(hour_input)",
        )
        .replace(
            "                let flux = if hourly_balance {",
            """                deep += percolation;
                let flux = if observe {
                    let (flux,wet,bad,mask) = column.measure(daily_fin, gradient, length, phase.pipe.as_ref(), variant.ends_with("B"));
                    eprintln!("P,{variant},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",index+1,hour+1,area,input,incoming,ret,percolation,flux.0,flux.1,wet,bad,mask,soil::stock(column),input-incoming / area as Depth);
                    flux
                } else if hourly_balance {""",
        )
    )
    # Shadow copies restore the opening layers and ET state before the actual post.
    wrapped = (
        """            let tests:&[&str] = if !observe { &["S"] } else if distributed { &["D"] } else { &["U","B","UB","R","Z","S"] };
            for &variant in tests {
                let shadow = !matches!(variant, "S" | "D");
                let old = shadow.then(|| (column.layers.clone(), daily_et.clone(),daily_fin));
"""
        + shadow
        + """
                if observe {
                    let mut copy = column.layers.clone();
                    let water=super::uptake::water_use(plant,&mut copy,ep,plant_int,crop.residue_line[3]);
                    let closing:f64=copy.iter().map(|l| f64::from(l.st) + f64::from(l.ice) + f64::from(l.dz)*f64::from(l.wp)).sum();
                    eprintln!("A,{variant},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",index+1,area,before,closing,fin,funded,deep,drainage.lateral,drainage.returnflow,es,water.et,water.carry,plant_int,net,interception,transfer.storm_volume,storm_volume,plane.fwidth,length,entered);
                }
                if let Some((layers,et,value))=old {
                    column.layers=layers; *daily_et=et; daily_fin=value;
                    deep=0.; drainage=Drainage::default();
                }
            }
"""
    )
    change(driver, loop, wrapped)
    change(
        driver,
        "                transfer.audit.plane(",
        """                if observe {
                    eprintln!("W,{},{},{},{},{},{},{},{},{},{}",index+1,initial_soil,soil::stock(column),opening.mobile_m+opening.retained_m,surface_stock.mobile_m+surface_stock.retained_m,transit_in,state.event.transit.volume(),h.intake.iter().map(|x| x.volume()).sum::<f64>(),flow.water.iter().sum::<f64>()*a,et);
                }
                transfer.audit.plane(""",
    )
    change(
        driver,
        "        if let Some(origin) = transfer.group_origin {",
        """        if d.year == 2005 && julian == 139 {
            eprintln!("END,{}",planes.len()); std::process::exit(0);
        }
        if let Some(origin) = transfer.group_origin {""",
    )
