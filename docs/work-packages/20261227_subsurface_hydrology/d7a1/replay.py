"""Build a scratch channel replay of the D7a gauge observer with replacement baseflow."""

import csv
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# The route uses Day.loss.base for both the hillslope ledger and channel input.
# Replace only that field after the normal pass validation and decode.
INSERT = """
        let mut replay = File::open("release.f64")?;
        replay.seek(SeekFrom::Start((day * self.hills.len() * 8) as u64))?;
        let mut values = vec![0u8; year.days * self.hills.len() * 8];
        replay.read_exact(&mut values)?;
        for (t, row) in values.chunks_exact(self.hills.len() * 8).enumerate() {
            for (hill, b) in self.hills.iter_mut().zip(row.chunks_exact(8)) {
                let volume = f64::from_le_bytes(b.try_into().unwrap());
                assert!(volume.is_finite() && volume >= 0.);
                hill.days[t].loss.base = volume;
            }
        }
"""


def build(work):
    root = work / "diagnostic"
    root.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            "ae3db413",
            "Cargo.lock",
            "Cargo.toml",
            "src",
            "examples",
            "docs/run-files",
            "tests/fixtures",
            "third_party",
        ],
        stdout=subprocess.PIPE,
    ) as ar:
        subprocess.run(["tar", "-xf", "-"], cwd=root, stdin=ar.stdout, check=True)
        assert ar.wait() == 0
    f = root / "src/pass_store.rs"
    s = f.read_text()
    token = "        self.dates = day..day + year.days;"
    assert s.count(token) == 1
    f.write_text(s.replace(token, INSERT + token))
    f = root / "src/channel.rs"
    s = f.read_text()
    with (Path(__file__).resolve().parent.parent / "d7a/blocks.csv").open() as blocks:
        dates = {
            datetime.fromisoformat(r["start"]).date() for r in csv.DictReader(blocks)
        }
    assert len(dates) == 10
    keys = " | ".join(d.strftime("(%Y, %-j)") for d in sorted(dates))
    token = "            let report = if let Some(tables) = &mut tables {"
    assert s.count(token) == 1
    obs = f"""            if channel_id == channels.len() && matches!((year,j), {keys}) {{
                println!("OUT {{year}} {{j}} {{:?}}", out);
            }}
"""
    f.write_text(s.replace(token, obs + token))
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "-j", "4"], cwd=root, check=True
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
