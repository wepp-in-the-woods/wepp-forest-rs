"""Read-only hourly tracing for the independently propagated histories.
Adapted from the previous Blackwood observer. Operates on scratch source only.
"""

from pathlib import Path

scratch = Path("tracer")
driver = scratch / "src/continuous/driver.rs"
s = driver.read_text()


def replace(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


replace(
    "            let lateral_in = transfer.hourly_volume",
    """            let capture = d.year==2005 && (109..=146).contains(&julian);
            let mut initial = Vec::new();
            let mut after_vertical = Vec::new();
            let mut water_in = 0.;
            let lateral_in = transfer.hourly_volume""",
)


def begin(x):
    return (
        """if capture {
                assert!(column.flows.is_none() && phase.pipe.is_none());
                initial=column.layers.clone(); column.flows=Some(vec![]);water_in="""
        + x
        + """;
            }
            """
    )


def finish(h, pre):
    return (
        """if capture {
              let flows=column.flows.take().unwrap();
              for (j,l) in initial.iter().enumerate(){
                let mut down=0.; let mut up=0.; let mut lat=0.;
                for flow in &flows {match *flow {
                  super::Flow::Down(i,x) if i==j=>down+=x,
                  super::Flow::Up(i,x) if i==j=>up+=x,
                  super::Flow::Lateral(i,x) if i==j=>lat+=x,_=>()}}
                let row=[d.year as f64,julian as f64,(index+1) as f64,("""
        + h
        + """+1) as f64,(j+1) as f64,area as f64,gradient as f64,length as f64,water_in as f64,l.dz as f64,l.st as f64,l.ice as f64,l.wp as f64,l.fc as f64,l.ul as f64,l.threshold as f64,l.frost_k as f64,l.lateral_k as f64,l.hk as f64,l.coca as f64,l.cpm as f64,l.rock as f64,down,up,lat,flux.1 as f64,column.layers[j].st as f64,after_vertical[j].st as f64,"""
        + pre
        + """[j].st as f64];
                eprintln!("BW,{:?}",row);
              }
            }
            """
    )


a = "deep += column.percolate(supply as Depth + lateral_in[h] / area as Depth)?;"
replace(
    a,
    begin("supply as Depth + lateral_in[h] / area as Depth")
    + a
    + " if capture {after_vertical=column.layers.clone();}",
)
a = "drainage.post(h, flux, area as Depth, true);"
replace(a, finish("h", "after_vertical") + a)
a = "deep += column.percolate(hour_input)"
replace(a, begin("hour_input") + a)
a = "                if hour + 1 == substeps {"
replace(a, "if capture {after_vertical=column.layers.clone();}\n" + a)
a = "                let flux = if hourly_balance {"
replace(a, "let before_lat=if capture {column.layers.clone()}else{vec![]};\n" + a)
a = "                // Daily WATBAL posts return at day close."
replace(a, finish("hour", "before_lat") + a)
driver.write_text(s)

# Record the lateral demand and its physical upper limit before the debit.
# Apply this to both versions after copying the uninstrumented sources.
for source in ("original.rs", "tree/src/continuous/soil.rs"):
    text = Path(source).read_text()
    start = text.index("        let lateral = if conducting_depth > 0.")
    end = text.index("        let mut left = lateral;", start)
    old = text[start:end]
    assert old.count(".min(drainable)") == 1
    replacement = old.replace("let lateral =", "let request =").replace(
        "                .min(drainable)\n", ""
    )
    replacement += """        let lateral = request.min(drainable);
        eprintln!("LC,{request},{drainable},{lateral}");
"""
    Path("trace", Path(source).name).write_text(text[:start] + replacement + text[end:])
