"""Change only the surface target in a private copy of the drainage executable."""

import subprocess
import sys
from pathlib import Path
from shutil import copytree

source, work = (Path(p).resolve() for p in sys.argv[1:])
model = work / "model"
copytree(source / "model", model)
wave = model / "src/continuous/wave.rs"
text = wave.read_text()
key = "const DISTRIBUTED_SPACING_M: f64 = 2.0;"
assert text.count(key) == 1
wave.write_text(text.replace(key, key.replace("2.0", "1.0")))
subprocess.run(
    ["cargo", "build", "--locked", "--release", "-j", "24"], cwd=model, check=True
)
