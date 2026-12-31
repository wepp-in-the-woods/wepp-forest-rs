"""Pin inputs, capture hour postings from the intact D6 driver and verify passive output."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "u12"))
from experiment import GROUP, PROFILES, compile_model, deck, launch, sub
from pin import ARCH, path, verify
from reduce import checksame


def sources(w):
    m = w / "model"
    shutil.copytree(GROUP / "model", m, ignore=shutil.ignore_patterns("target"))
    src = m / "src/continuous"
    for p, keys in [
        (src / "wave.rs", ["pub(super) struct Wave", "pub(super) struct Arrival"]),
        (
            src.parent / "event/ponding.rs",
            ["pub(crate) struct Plane", "pub(crate) struct Ponding"],
        ),
    ]:
        code = p.read_text()
        for k in keys:
            code = sub(
                code,
                k + " {",
                "#[derive(serde::Serialize,serde::Deserialize)]\n" + k + " {",
            )
        p.write_text(code)
    return src


def record(w):
    src = sources(w)
    p = src / "scheduled.rs"
    code = sub(
        p.read_text(),
        "&station.arrivals, outlet, hourly::Recording::Sparse,post",
        "&station.arrivals, outlet, hourly::Recording::Sparse,(d.year as i32,julian as i32,index+1),post",
    )
    p.write_text(code)
    p = src / "hourly.rs"
    code = sub(
        p.read_text(),
        "        mut post: impl AsyncFnMut(usize, f64) -> f64,",
        """        id:(i32,i32,usize),
        mut post: impl AsyncFnMut(usize, f64) -> f64,""",
    )
    i = code.index("    pub async fn synchronized(")
    code = code[:i] + sub(
        code[i:],
        "        let mut accepted_m3 = opening.volume();",
        """        let mut tape=selected(id.0,id.1).then(||Tape{
            id,opening:surface.clone(),plane,area,storage,net:throughfall,carry:opening,
            forcing:match forcing {Forcing::MeltRates(r)=>Weather::Melt(*r),Forcing::Rain(s,r)=>Weather::Rain(s,r.to_vec())},
            hours:Vec::new(),inboxes:vec![inbox.borrow().clone()]
        });
        let mut accepted_m3 = opening.volume();""",
    )
    code = sub(
        code,
        "                    work.room.fill(post(h,soil[h]+bypass).await);",
        """                    let supply=soil[h]+bypass;
                    let reply=post(h,supply).await;
                    if let Some(t)=tape.as_mut(){
                        t.hours.push(Exchange{entry:supply,reply,closing:surface.clone(),
                           remaining:work.room.clone(),steps:history.water_steps,sent,accepted_m3});
                        t.inboxes.push(inbox.borrow().clone());
                    }
                    work.room.fill(reply);""",
    )
    code = code[:i] + sub(
        code[i:],
        "        let mut transit = Arrival::default();",
        """        if let Some(t)=tape {
            use std::io::Write;
            let file=std::fs::File::create(format!("{}-{:03}-{:03}.bin",id.0,id.1,id.2)).unwrap();
            let mut out=std::io::BufWriter::new(file);
            bincode::serde::encode_into_std_write(t,&mut out,bincode::config::standard()).unwrap();
            out.flush().unwrap();
        }
        let mut transit = Arrival::default();""",
    )
    p.write_text(code + "\n" + (HERE / "tape.rs").read_text())
    compile_model(w / "model")


def run(w):
    def job(pair):
        b, h = pair
        tag = "localplane" if h == 1 else "local"
        if launch(w, tag, b, h, "D", deck(b, h, "D")):
            raise RuntimeError(pair)
        p = path(w, tag, b, h, "D")
        ref = path(GROUP, tag, b, h, "D") if h == 1 else path(ARCH, "flux", b, h, "D")
        assert checksame(p, ref) == 11
        print(b, h, len(list(p.glob("*.bin"))), "tapes, all files match", flush=True)

    with ThreadPoolExecutor(7) as pool:
        list(pool.map(job, PROFILES))


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    verify(w)
    record(w)
    run(w)
