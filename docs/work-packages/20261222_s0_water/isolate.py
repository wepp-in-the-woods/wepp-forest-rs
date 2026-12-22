"""Scratch-only removal of distributed mineral and chemistry consumers."""

from pathlib import Path

from build import cut, sub


def isolate(src):
    f = src / "hourly.rs"
    sub(
        f,
        "    pub water_steps: usize,",
        """    pub water_steps: usize,
    pub minutes: Vec<f64>,
    pub direct: Vec<(f64,f64,f64,f64)>,""",
    )
    cut(
        f,
        "                                if !history.record(",
        "                            },\n                        );",
        """                                history.water_steps += 1;
                                settling=strips.iter().any(|s|s.mobile>0. || s.spill>0.);
                                if depth>0. {
                                    history.direct.push((now+offset, at_s,step,depth*area));
                                }
                                let spill=strips.iter().map(|s|s.spill).sum::<f64>()/strips.len() as f64;
                                if spill>0. {
                                    if history.minutes.is_empty(){history.minutes.resize(1440,0.);}
                                    history.minutes[((now+offset)/60.) as usize]+=spill;
                                }
""",
    )
    f = src / "peakflow.rs"
    sub(
        f,
        "h.steps.iter().any(|s| s.strips.last().unwrap().out > 0.)",
        "!h.direct.is_empty()",
    )
    cut(
        f,
        "        let mut depths = [0.; DAY_MIN];\n        for step in history.steps",
        "    } else {\n        if !active",
        """        history.minutes.as_slice().try_into().ok()?
""",
    )
    f = src / "precipitation.rs"
    cut(f, "    pub sediment:", "\n")
    cut(f, "            sediment: super::erosion::timed::State::new", "\n")
    cut(f, "        let (mobile, transit, bed) = self.sediment", "\n")
    sub(f, " mobile_kg={mobile:?} transit_kg={transit:?} bed_kg={bed:?}", "")
    sub(f, "            || self.sediment.unfinished()", "")
    f = src / "erosion/timed.rs"
    with f.open("a") as out:
        out.write((Path(__file__).parent / "geometry.rs").read_text())
    f = src / "driver.rs"
    sub(
        f,
        "    let distributed = DISTRIBUTED;",
        '    let visibility=std::fs::read(path.parent().unwrap().join("report.bits"))?; let distributed = DISTRIBUTED;',
    )
    sub(f, "    top_width_m: f64,", "    top_width_m: f64,\n    overnight_q: f64,")
    sub(
        f,
        "            top_width_m: f64::from(rill_width_m),",
        "            top_width_m: f64::from(rill_width_m),\n            overnight_q: 0.,",
    )
    sub(
        f,
        "        let mut chain = erosion::HourlyChain::default();",
        "        let mut upstream_q = (0.,0.);",
    )
    sub(
        f,
        "        let mut timed_chain = erosion::timed::Chain::default();",
        "        let mut arrivals = None;",
    )
    cut(
        f,
        "            let peak = if let Some(flow) = &day.flow {",
        "            if final_day && reports.is_none()",
        """            let flow=day.flow.as_ref().unwrap();
            let history=day.history.as_ref().unwrap();
            let last=index+1==days.len();
            let (updated,hydraulic,q,rows)=erosion::timed::water(
                &slope.ofes[index],plane.initial,day,flow,history,
                &mut state.top_width_m, state.overnight_q.max(upstream_q.0), last, visibility[day_index*days.len()+index]!=0)?;
            state.overnight_q=upstream_q.1;
            upstream_q=q;
            arrivals=rows;
            state.rill_width_m=updated;
            boundary=hydraulic;
            let peak=flow.peak()*(local_area/profile_area);
""",
    )
    cut(
        f,
        "            } else if final_day {\n                // Completed soil additions",
        "            let geometry = &slope.ofes[index];",
        "            }\n",
    )
    cut(
        f,
        "                    let masses = if day.history.is_some()",
        "                                    (volumes, masses)",
        "                    let masses=[0.;24];\n",
    )
    cut(
        f,
        "                                let mut rows = if day.history.is_some()",
        "                                for (bins, &volume)",
        "                                let mut rows=arrivals.take().unwrap();\n",
    )
    cut(
        f,
        "                            if day.history.is_some() && !forest_sources {",
        "                            let state = hbp::states(",
    )
    sub(
        f,
        "                    if final_day {\n                        hill.loss(day)?;\n                    }",
        "",
    )
    # Water-quality configuration is omitted at staging. Do not allow a fallback.
    sub(
        f,
        "    let with_quality = quality.is_some();",
        "    assert!(quality.is_none() && distributed);\n    let with_quality = false;",
    )
    f = src / "parquet.rs"
    sub(f, ", loss: Loss,", ",")
    cut(f, "    pub(super) fn loss(", "    pub(super) fn pass(")
    cut(f, "        if event_day {\n            event.add(", "        if !element_day")
    cut(
        f,
        "        if let Some(b) = boundary {\n            for (mass, f)",
        "        self.rows.push(Event {",
    )
    cut(f, "            ir_det: profile.", "        })\n    }")
    cut(f, "            // Internal erosion and settling", "            gwbfv:")
    cut(f, "        let [sedcon_1,", "        if !self.panel.is_empty()")
    sub(f, "            enrich: boundary.map_or(0., |b| b.enrichment),", "")
    sub(f, "            sedleave: sediment,", "")
    cut(f, "            // SEDOUT unit scaling", "            rilwid:")
    cut(f, "            ki: adj.kiadjf,", "            saturation,")
    sub(f, "        let adj = erosion::factors(d, soil)?;", "")
    f = src.parent / "interchange/schema.rs"
    cut(f, '    ki: f64 => "Ki", "frac"', "    saturation:")
    cut(f, '    ki: f64 => "Ki", "10^6', "    rilwid:")
    cut(f, "    enrich: f64 =>", "    keff:")
    cut(f, "    sedleave: f64 =>", "    qrain:")
    cut(f, "    ir_det: f64 =>", "\n}")
    cut(f, "    tdet: f64 =>", "    gwbfv:")
