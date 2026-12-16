"""Add read-only stock probes to a new scratch copy. Run from the Rust root."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

work, replay = (Path(v).resolve() for v in sys.argv[1:])
work.mkdir()
src = work / "src/continuous"
for name in ("Cargo.toml", "Cargo.lock"):
    shutil.copy(name, work)
for name in ("src", "examples", "third_party", "tests/fixtures"):
    shutil.copytree(name, work / name)


def insert(name, anchor, code):
    path = src / name
    text = path.read_text()
    assert text.count(anchor) == 1, anchor
    path.write_text(text.replace(anchor, code + "\n" + anchor))


insert(
    "frost.rs",
    "    pub(super) fn thaw_storage",
    """
    pub(super) fn stocks(&self) -> [f64; 4] {
        [self.fine.iter().map(|c| f64::from(c.slsic_m)).sum(),
         self.fine.iter().map(|c| f64::from(c.slsw_theta) * f64::from(c.fine_layer_thickness_m-c.slfsd_m)).sum(),
         self.exchange.iter().map(|e| f64::from(e.nwfrzz_m)).sum(),
         f64::from(self.thaw_storage())]
    }
""",
)
insert(
    "mod.rs",
    "                let residue_depth = cover_state.thermal_depth(w);",
    """
                let check = year == 1 && (4..=6).contains(&julian);
                if check && let Some(f) = frost.as_ref() {
                    eprintln!("OPEN {julian} {} {:?}", column.total()+f.thaw_storage(), f.stocks());
                }
""",
)
insert(
    "mod.rs",
    "                    },\n                );\n                hourly = release.hourly;",
    """
                        if check && let Some(f) = frost.as_ref() {
                            eprintln!("SOIL {julian} {:?}", f.stocks());
                        }
""",
)
insert(
    "winter.rs",
    "            *release += rain;",
    """
            if (4..=6).contains(&j) { eprintln!("PACK {j} {hour} {water} {} {}", self.swe(), *release+rain); }
""",
)
insert(
    "plant.rs",
    "    pub(super) fn dead_root",
    """
    pub(super) fn root_total(&self) -> f32 {
        self.roots.iter().map(|r| r.shallow + r.deep).sum()
    }
""",
)
insert(
    "mod.rs",
    "            let mut harvest = None;",
    """
            if with_quality && year==1 && (236..=238).contains(&julian) {
                eprintln!("PRE {julian} {shoot} {before_growth} {} {} {} {:?}", root_stocks[0], cover_state.root_total(), cover_state.buried(), nutrient_limit);
                for e in &residue_events {
                    if let wq::Residue::Decay(a,b) = e { eprintln!("DECAY {julian} {a} {b}"); }
                }
            }
""",
)
insert(
    "mod.rs",
    "            let chemistry = column.flows.as_mut()",
    """
            if with_quality && year==1 && (236..=238).contains(&julian) {
                eprintln!("POST {julian} {} {} {} {} {}", plant.mass, cover_state.standing+cover_state.mass(w),annual_state.root_mass,cover_state.root_total(),cover_state.buried());
            }
""",
)
insert(
    "mod.rs",
    "        let mut event = precipitation::EventState::new",
    '        eprintln!("INIT {} {}", index+1, stored_m);',
)
insert(
    "mod.rs",
    "            let storage_change = closing",
    """
            eprintln!("STOCK {year} {julian} {} {} {} {} {} {} {} {} {} {}", index+1,
              column.total(), pack.swe(), annual_state.carry, surface_stock.retained_m, surface_stock.mobile_m,
              frost.as_ref().map_or(0.,frost::Frost::thaw_storage), state.event.transit.volume(), winter_trace, tile);
""",
)
subprocess.run(["cargo", "build", "--release", "--locked", "--target-dir", "target"], cwd=work, check=True)
binary = work / "target/release/wepp-forest-rs"
for label, folder, deck, config in [
    ("dry", "ice", "dry.toml", None),
    ("thaw", "ice", "thaw.toml", None),
    ("harvest", "cases/annual", "harvest.run.toml", "p1.wq"),
    ("later", "cases/annual", "later.run.toml", "later.wq"),
    ("late", "cases/multi", "late.run.toml", "p11.wq"),
]:
    base = replay / folder
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    ledger = work / (label + ".ledger")
    if config:
        env.update(WEPP_WQ_CONFIG=config, WEPP_WQ_BUDGET_FILE=str(ledger))
    with (work / (label + ".log")).open("wb") as log, (work / (label + ".csv")).open("wb") as out:
        subprocess.run([binary, "run", deck], cwd=base / "runs", env=env, stdout=out, stderr=log, check=True)
    if config:
        assert ledger.read_bytes() == (base / label / "daily.csv.ledger").read_bytes()
        assert (work / (label + ".csv")).read_bytes() == (base / label / "daily.csv").read_bytes()
