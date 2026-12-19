"""Build disposable phase probes. Source archives only, no shipped switches."""

import shutil
import subprocess
import sys
from pathlib import Path

COUNTERS = [
    "job",
    "acquire",
    "write",
    "spill",
    "append",
    "encode",
    "pass_io",
    "close",
    "bind",
    "publish",
]


def instrument(tree, plain):
    src = tree / "src/continuous"
    batch = src / "parquet/batch.rs"
    code = batch.read_text()
    counters = """
use std::sync::atomic::AtomicU64;
pub(crate) struct Probe(pub usize, pub std::time::Instant);
static NS: [AtomicU64; 10] = [const { AtomicU64::new(0) }; 10];
impl Drop for Probe {
    fn drop(&mut self) {
        NS[self.0].fetch_add(self.1.elapsed().as_nanos() as u64, Ordering::Relaxed);
    }
}
"""

    def timer(label):
        return f"let _{label} = crate::continuous::parquet::batch::Probe({COUNTERS.index(label)}, std::time::Instant::now());\n"

    def after(s, point, label):
        assert s.count(point) == 1, point
        return s.replace(point, point + "\n" + timer(label))

    code = after(code, "let monitor = writer.monitor;", "job")
    code = after(code, 'let previous = stage.replace("consolidate");', "write")
    code = after(code, "(usize, Tables)>> {", "acquire")
    code = after(code, 'self.stage.set("pass");', "pass_io")
    if "struct Pending" in code:
        code = code.replace("let spill = match", timer("spill") + "let spill = match")
    code = code.replace(
        "tables.finish(|table| {", timer("close") + "tables.finish(|table| {"
    )
    code = code.replace("let inline = jobs[0]", "drop(_close); let inline = jobs[0]")
    code = code.replace(
        "reporting::bind(&dataset", timer("bind") + "reporting::bind(&dataset"
    )
    code = code.replace(
        "files.push(reporting::RECEIPT", "drop(_bind); files.push(reporting::RECEIPT"
    )
    code = code.replace(
        "paths::fresh(dataset", timer("publish") + "paths::fresh(dataset"
    )
    code = code.replace(
        "dataset.publish_with(|path| {",
        "let published_result = dataset.publish_with(|path| {",
    )
    code = code.replace(
        "        })\n    })();",
        """        });
        drop(_publish);
        eprintln!("ns {:?} row_bytes {}", NS, std::mem::size_of::<Observation>());
        published_result
    })();""",
        1,
    )
    assert "drop(_publish)" in code
    batch.write_text(code + counters)
    module = src / "parquet.rs"
    module.write_text(module.read_text().replace("mod batch;", "pub(crate) mod batch;"))
    hbp = src / "hbp.rs"
    code = hbp.read_text()
    for function, label in [("append", "append"), ("finish", "encode")]:
        start = code.index("{", code.index("pub fn " + function + "(")) + 1
        code = code[:start] + timer(label) + code[start:]
    hbp.write_text(code)
    if plain:
        path = src / "parquet/batch/spill.rs"
        code = path.read_text().replace("FrameEncoder<NamedTempFile>", "NamedTempFile")
        code = code.replace(
            "FrameEncoder::new(dataset.spill_file()?)", "dataset.spill_file()?"
        )
        code = code.replace("self.file.get_mut().get_mut()", "self.file.get_mut()")
        code = code.replace("FrameDecoder::new(BufReader::new(file))", "file")
        path.write_text(code)


def build(rev, name):
    dest = Path("target") / ("scratch-" + name)
    dest.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            rev,
            "src",
            "third_party",
            "Cargo.toml",
            "Cargo.lock",
            "examples",
            "tests",
            "docs/run-files",
        ],
        stdout=subprocess.PIPE,
    ) as p:
        subprocess.run(["tar", "-xC", dest], stdin=p.stdout, check=True)
        assert p.wait() == 0
    instrument(dest, name == "plain")
    target = Path("target/probe-build").resolve()
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", target],
        cwd=dest,
        check=True,
    )
    shutil.copy(target / "release/wepp-forest-rs", Path("target") / ("probe-" + name))


if __name__ == "__main__":
    print(COUNTERS, flush=True)
    build(sys.argv[1], "old")
    build(sys.argv[2], "new")
    build(sys.argv[2], "plain")
