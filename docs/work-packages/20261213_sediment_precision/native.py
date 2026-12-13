"""Re-evaluate the archived DRAIN inputs and FROSTN temperature with current Forest."""
from pathlib import Path
import argparse
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TILE = HERE.parent / "20261212_tile_inlet"


def regenerate(src, output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        binary = work / "native"
        def probe(files, data):
            subprocess.run(["/usr/bin/gfortran", "-O2", "-mcmodel=medium", "-std=legacy",
                            "-ffixed-line-length-none", "-I", src, *files, "-o", binary],
                           cwd=work, check=True)
            return subprocess.run([binary], cwd=work, check=True, text=True,
                                  input=data, capture_output=True).stdout.splitlines()

        def save(name, lines):
            (output / name).write_text("".join(" ".join(line.split()) + "\n" for line in lines))

        save("expected.txt", probe([src / "drain.for", TILE / "reference.for"],
                                   (TILE / "input.txt").read_text()))
        rows = [line.split() for line in (TILE / "b2_steps.txt").read_text().splitlines()]
        inputs = []
        for row in rows[5:]:
            fields = [row[0], "1", ".02", ".1", "10"]
            for i in range(8):
                fields.extend([rows[0][i], rows[1][i], row[3+i], "0", rows[2][i],
                               rows[3][i], rows[4][i]])
            inputs.append(" ".join(fields))
        results = probe([src / "drain.for", TILE / "b2_drain.for"], "\n".join(inputs) + "\n")
        steps = [" ".join(r) for r in rows[:5]]
        for row, result in zip(rows[5:], results, strict=True):
            depth, saturated, *storage = result.split()
            steps.append(" ".join([row[0], depth, saturated, *row[3:11], *storage]))
        save("b2_steps.txt", steps)

        frost = (src / "frostn.for").read_text()
        start = frost.index("      dmping = 2.0")
        expr = frost[start:frost.index("\n", frost.index("tmpdp/dmping)", frost.index("*sin(", start)))]
        driver = work / "temp.for"
        driver.write_text("""      program temperature
      real frdp(1),YavgT,YampT,YpshfT
      integer sdate,iplane
      read(*,*) YavgT,YampT,YpshfT,sdate,frdp(1)
      iplane=1
""" + expr + """
      print *,tmpbl
      end
""")
        save("temperature.txt", probe([driver], "8.608333 10.125 110.66612 19 0.005\n"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    regenerate(args.forest.resolve() / "src", args.output)
