"""Stage archive copies for a router-only check ahead of the fresh hill audit."""

from shutil import copyfile

from histories import ref, sha, x

for i in range(1, 602):
    d = x / "archive" / str(i)
    d.mkdir(parents=True)
    for file in (x / "A" / str(i)).iterdir():
        if file.suffix in (".txt", ".sol", ".man", ".slp", ".cli", ".toml"):
            (d / file.name).symlink_to(file)
    copyfile(ref / f"output/H{i}.hbp", d / "pass.hbp")
    (d / "ok").write_text(sha(d / "pass.hbp") + "\n")
