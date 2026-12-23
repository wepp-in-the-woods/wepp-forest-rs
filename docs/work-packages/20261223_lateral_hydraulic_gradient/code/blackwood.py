"""Rebuild a read-only observer in a private source tree and replay three hills."""

from pathlib import Path
import subprocess as sp, shutil, hashlib, concurrent.futures as cf

root = Path.cwd()
base = root / "base"
scratch = root / "observer"
cal = Path("/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration")
scratch.mkdir(exist_ok=True)
for f in ["src", "examples", "third_party"]:
    shutil.copytree(base / f, scratch / f, dirs_exist_ok=True)
for f in ["Cargo.toml", "Cargo.lock"]:
    shutil.copy(base / f, scratch / f)
driver = scratch / "src/continuous/driver.rs"
s = driver.read_text()


def replace(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


replace(
    "            let lateral_in = transfer.hourly_volume",
    """            let capture = matches!((d.year,julian),(1997,1)|(2005,139)|(2016,290));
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
sp.run(["cargo", "build", "--locked", "--release"], cwd=scratch, check=True)


def one(pair):
    m, h = pair
    src = cal / "spring/full" / ("standard" if m == "S" else "distributed") / "runs"
    dst = scratch / f"{m}{h}"
    dst.mkdir(exist_ok=True)
    hashes = []
    for f in ["gwcoeff.txt", "pmetpara.txt"] + [
        f"p{h}." + x for x in ("man", "slp", "sol", "cli", "run.toml")
    ]:
        shutil.copy(src / f, dst / f)
        hashes.append(
            f"{m},{h},{f}," + hashlib.sha256((dst / f).read_bytes()).hexdigest()
        )
    with (root / f"raw/{m}{h}.log").open("w") as stream:
        sp.run(
            [scratch / "target/release/wepp-forest-rs", "run", f"p{h}.run.toml"],
            cwd=dst,
            stderr=stream,
            stdout=sp.DEVNULL,
            check=True,
        )
    print(m, h, flush=True)
    return hashes


with cf.ThreadPoolExecutor(6) as pool:
    rows = list(pool.map(one, [(m, h) for m in "SD" for h in (572, 90, 417)]))
(root / "results/inputs.csv").write_text(
    "mode,hill,file,sha256\n" + "\n".join(sum(rows, [])) + "\n"
)
