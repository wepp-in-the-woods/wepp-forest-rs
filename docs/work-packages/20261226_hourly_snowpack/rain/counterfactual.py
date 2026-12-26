"""In isolated scratch only, reinstate the pre-f0452aab interior limit."""

import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True)
with subprocess.Popen(
    [
        "git",
        "archive",
        "69ba651b",
        "Cargo.toml",
        "Cargo.lock",
        "third_party",
        "examples",
        "src",
    ],
    stdout=subprocess.PIPE,
) as pipe:
    subprocess.run(["tar", "-x", "-C", root], stdin=pipe.stdout, check=True)
    assert pipe.wait() == 0
p = root / "src/continuous/soil.rs"
s = p.read_text()
old = subprocess.check_output(
    ["git", "show", "f0452aab^:src/continuous/soil.rs"], text=True
)
line = next(
    row for row in old.splitlines(keepends=True) if "let sep = (86400. * fx * k)" in row
)
a = s.index("            // Between layers, convert conductivity")
b = s.index("            if let Some(log)", a)
assert "(3600. * fx * k).min(vv)" in s[a:b]
p.write_text(s[:a] + line + s[b:])
subprocess.run(["cargo", "build", "--locked", "--release"], cwd=root, check=True)
