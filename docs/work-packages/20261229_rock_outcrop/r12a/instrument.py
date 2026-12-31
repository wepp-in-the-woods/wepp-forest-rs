"""Add passive bed labels only to a scratch copy of the R12 solver."""

import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[4]
dest = Path(sys.argv[1]).resolve()
dest.mkdir()
subprocess.run(
    [
        "git",
        "diff",
        "--exit-code",
        "5c7f9717",
        "--",
        "src",
        "third_party",
        "Cargo.toml",
        "Cargo.lock",
    ],
    cwd=root,
    check=True,
)
for folder in ["src", "third_party", "examples"]:
    shutil.copytree(root / folder, dest / folder)
for file in ["Cargo.toml", "Cargo.lock"]:
    shutil.copy2(root / file, dest / file)
(dest / "docs").symlink_to(root / "docs", target_is_directory=True)


def edit(file, patches):
    path = dest / "src" / file
    text = path.read_text()
    for key, replacement, n in patches:
        assert text.count(key) == n, (file, key, text.count(key))
        text = text.replace(key, replacement)
    path.write_text(text)


# Tags never enter total(), the capacity solve, or the model mass ledger.
edit(
    "channel_storage.rs",
    [
        ("struct Load {", "struct Load {\n    tag: Tag,", 1),
        ("struct Stored {", "struct Stored {\n    tag: Tag,", 1),
        (
            "self.stored_hill += ",
            "self.tag.add(b.tag);\n        self.stored_hill += ",
            2,
        ),
        (
            "self.tag.add(b.tag);\n        self.stored_hill += other",
            "self.tag.add(other.tag);\n        self.stored_hill += other",
            1,
        ),
        (
            "stored_hill: self.stored_hill * fraction,",
            "tag: self.tag.scale(fraction),\n            stored_hill: self.stored_hill * fraction,",
            2,
        ),
        (
            "stored_hill: self.stored_hill - part.stored_hill,",
            "tag: self.tag.minus(part.tag),\n                stored_hill: self.stored_hill - part.stored_hill,",
            2,
        ),
        (
            "stored_hill: self.hill + self.stored_hill,",
            "tag: self.tag,\n            stored_hill: self.hill + self.stored_hill,",
            1,
        ),
    ],
)
edit(
    "channel_r3.rs",
    [
        (
            "mobile.stored_hill += carried.stored_hill;",
            "mobile.tag.add(carried.tag);\n                mobile.stored_hill += carried.stored_hill;",
            1,
        )
    ],
)
with (dest / "src/channel_storage.rs").open("a") as handle:
    handle.write(r"""
// Each pair is hill and channel origin. The four snapshots overlap.
#[derive(Clone, Copy, Default, Debug, PartialEq)]
struct Tag([f64; 8]);
impl Tag {
    fn add(&mut self, b: Self) {
        for (x,y) in self.0.iter_mut().zip(b.0) { *x+=y; }
    }
    fn scale(self,f:f64)->Self { Self(self.0.map(|v| v*f)) }
    fn minus(self,b:Self)->Self { Self(std::array::from_fn(|i| self.0[i]-b.0[i])) }
    fn mark(&mut self, h:f64, c:f64, event:bool, october:bool) {
        if event { self.0[..2].copy_from_slice(&[h,c]); }
        if october {
            self.0.copy_within(2..6,4);
            self.0[2..4].copy_from_slice(&[h,c]);
        }
    }
}
impl Inventory<5> {
    pub(in crate::channel) fn mark(&mut self, event:bool, october:bool) {
        for r in &mut self.loose {r.tag.mark(r.stored_hill,r.stored_channel,event,october);}
        // A new label excludes material already in suspension at the boundary.
        // Earlier labels survive while suspended and during repeated deposition.
        for r in &mut self.suspended {r.tag.mark(0.,0.,event,october);}
    }
    pub(in crate::channel) fn stocks(&self, a:&mut [f64;8]) {
        for i in 0..5 { for k in 0..8 {
            a[k]+=self.loose[i].tag.0[k]+self.suspended[i].tag.0[k];
        }}
    }
}
impl History {
    pub(in crate::channel) fn tags(&self, year:i32, j:u16, open:[f64;8], close:[f64;8]) {
        let mut x=Load::default();
        for r in self.day { x.add(r.outgoing); }
        eprintln!("tracer,{year},{j},{},{},{},{},{:?},{:?},{:?}",
             x.hill,x.channel,x.stored_hill,x.stored_channel,x.tag.0,open,close);
    }
}
""")
edit(
    "channel.rs",
    [
        (
            "        pool.install(|| {\n            route_day(",
            """        let event = {
            static WINDOW: std::sync::OnceLock<std::collections::HashSet<usize>> = std::sync::OnceLock::new();
            WINDOW.get_or_init(|| std::fs::read_to_string("starts.txt").unwrap()
                .lines().map(|s| s.parse().unwrap()).collect()).contains(&day_index)
        };
        let october = (d.mon,d.day)==(10,1);
        let mut tag_open=[0.;8];
        for s in &mut channels {
            let stock=s.loose.as_mut().unwrap();
            if event || october {stock.mark(event,october);}
            stock.stocks(&mut tag_open);
        }
        pool.install(|| {
            route_day(""",
            1,
        ),
        (
            "        // LOSS has one catchment precipitation series.",
            """        let mut tag_close=[0.;8];
        for s in &channels {s.loose.as_ref().unwrap().stocks(&mut tag_close);}
        // LOSS has one catchment precipitation series.""",
            1,
        ),
        (
            "            precipitation_m = flux.precip_mm / 1000.;",
            """            if index+1==channels.len() {
                intervals.as_ref().unwrap().history.as_ref().unwrap().tags(d.year,julian,tag_open,tag_close);
            }
            precipitation_m = flux.precip_mm / 1000.;""",
            1,
        ),
    ],
)
