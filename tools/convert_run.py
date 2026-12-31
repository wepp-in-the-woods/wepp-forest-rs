"""Translate a continuous Forest control to TOML v1 offline. Originals stay intact."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re


def quote(value):
    return json.dumps(str(value), ensure_ascii=False)


def number(token):
    value = float(token.replace("D", "e").replace("d", "e"))
    if not math.isfinite(value):
        raise ValueError(f"nonfinite value {token!r}")
    return value


def exchange(path):
    values = {}
    for line in path.read_text().splitlines():
        line = line.partition("#")[0].strip()
        if not line:
            continue
        key, value = map(str.strip, line.split("=", 1))
        if key in values or key not in ("settling_factor", "remobilization_share"):
            raise ValueError(f"{path}: duplicate or unknown key {key}")
        values[key] = number(value)
    if (len(values) != 2 or values["settling_factor"] < 0
            or not 0 <= values["remobilization_share"] <= 1):
        raise ValueError(f"{path}: expected both bounded exchange coefficients")
    return values


def render(path, hill_id=None, *, reports=False, text_output=False, write_pass=None):
    """Keep relative input references valid beside the original control."""
    path = Path(path)
    root = path.absolute().parent

    lines = [s.strip() for s in path.read_text().splitlines() if s.strip()]
    if (len(lines) < 12 or lines[0].lower() != "m"
            or lines[2:4] not in (["1", "1"], ["1", "2"])):
        raise ValueError(f"{path}: expected a metric continuous Forest control")
    hill = lines[3] == "1"
    role = "hillslope" if hill else "watershed"
    result = [f'schema = "wepp-forest-{role}-runfile-v1"', f"run_name = {quote(path.stem)}",
              'unit_system = "metric"']
    inputs = {}
    irrigation = {}
    passes = []
    outputs = []
    if hill:
        match = re.fullmatch(r"p(\d+)", path.stem, re.I)
        ident = hill_id if hill_id is not None else int(match[1]) if match else 0
        if ident < 1 or ident > 2**31-1:
            raise ValueError(f"{path}: supply --hill-id for a nonstandard hillslope name")
        if reports or lines[-1] != "0":
            raise ValueError(f"{path}: expected a single hillslope block without channel reports")
        years = int(lines[-2])
        result += [f"hillslope_id = {ident}", 'water_balance = "hourly"' if
                   (root/"wepp_ui.txt").exists() else 'water_balance = "daily"']
        # Positional Forest decks predate distributed routing and hourly snow.
        result.append("distributed_hydrology = false")
        if write_pass is None:
            write_pass = lines[4].lower() in ("y", "yes")
        if write_pass:
            outputs.append(f'pass = "H{ident}.hbp"')
        for kind, fields in enumerate([(), ("fixed",), ("depletion",), ("depletion", "fixed"),
                                       ("fixed",), ("depletion",), ("depletion", "fixed")]):
            pos = len(lines) - 3 - len(fields)
            if lines[pos] == str(kind):
                if kind:
                    irrigation["system"] = quote("furrow" if kind > 3 else "sprinkler")
                    irrigation.update(zip(fields, map(quote, lines[pos+1:-2]), strict=True))
                break
        else:
            raise ValueError(f"{path}: expected irrigation option 0 through 6")
        management, slope, climate, soil = lines[pos-4:pos]
    else:
        if hill_id is not None:
            raise ValueError("--hill-id applies only to hillslopes")
        years = int(lines[-1])
        # Older WEPPcloud runs named a master PASS before the pass count.
        offset = 4 if lines[4].isdigit() else 5
        count = int(lines[offset])
        first = offset + 1
        if count < 1 or first + 3*count > len(lines)-9 or lines[-2] != "0":
            raise ValueError(f"{path}: incomplete pass list or watershed irrigation")
        structure, channel, _, management, slope, climate, soil = lines[-9:-2]
        inputs.update(structure=structure, channel=channel, chaninp="chan.inp")
        for idx in range(count):
            unit, reuse, name = lines[first+3*idx:first+3*idx+3]
            if unit.lower() != "m" or reuse.lower() not in ("yes", "y"):
                raise ValueError(f"{path}: expected existing metric pass for hill {idx+1}")
            passes.append(re.sub(r"\.pass\.dat$", ".hbp", name, flags=re.I))
        if (root/"tc.txt").exists():
            outputs.append("outlet_timing = true")
    if not 1 <= years <= 2**31-1:
        raise ValueError(f"{path}: invalid years")
    result += [f"years = {years}", "", "[inputs]"]
    inputs.update(management=management, slope=slope, climate=climate, soil=soil)
    for key in ("pmetpara", "gwcoeff", "frost"):
        if (root/f"{key}.txt").exists():
            inputs[key] = f"{key}.txt"
    result += [f"{key} = {quote(value)}" for key, value in inputs.items()]
    result += ["", "[inputs.snow]", 'precipitation_phase = "legacy_rst"']
    if (root/"snow.txt").exists():
        rows = [row.partition("#")[0].split() for row in (root/"snow.txt").read_text().splitlines()]
        snow = [number(row[0]) for row in rows if row]
        result += [f"{k} = {v}" for k, v in zip(("rst", "newsnw", "ssd"), snow, strict=True)]
    if irrigation:
        result += ["", "[inputs.irrigation]"] + [f"{k} = {v}" for k, v in irrigation.items()]
    if hill and (root/"cancov.txt").exists():
        result += ["", "[inputs.rap]", f'cover = {quote(Path(soil).with_suffix(".cov").name)}']
        if (root/"firedate.txt").exists():
            result.append(f'firedate = {quote("firedate.txt")}')
        if (root/"simfire.txt").exists():
            result.append("simulated_fire = true")
    if not hill and (root/"channel_sediment.txt").exists():
        result += ["", "[inputs.channel_sediment]"]
        result += [f"{k} = {v}" for k, v in exchange(root/"channel_sediment.txt").items()]
    for ident, name in enumerate(passes, 1):
        result += ["", "[[inputs.hillslopes_block]]", f"hillslope_id = {ident}",
                   f"pass_file = {quote(name)}"]
    fmt = "text" if text_output and not hill else "parquet"
    result += ["", "[outputs]", f'format = "{fmt}"', *outputs]
    if reports:
        result += ["", "[outputs.channel_sediment]", 'budget = "sediment_budget.csv"',
                   'storage = "bed_storage.csv"', 'steps = "sediment_steps.csv"']
    return "\n".join(result) + "\n"


def stage_control(path, *, csv_view=None, water_quality=None, text_output=True,
                  write_pass=None, traces=()):
    """Freeze the current scratch inputs for replay tools that also run Fortran."""
    path = Path(path).absolute()
    text = render(path, text_output=text_output, write_pass=write_pass)
    # This helper stages historical Fortran comparisons. Ordinary run
    # file conversion (render) keeps the current production default.
    text = text.replace("[inputs]\n", '[inputs]\nhourly_temperature = "legacy_hrtmp"\n', 1)
    if csv_view is not None:
        text += f"csv_view = {quote(csv_view)}\n"
    if traces:
        text += "\n[outputs.trace]\n" + "".join(f"{key} = true\n" for key in traces)
    if water_quality is not None:
        text += "\n[water_quality]\n"
        for key, value in water_quality.items():
            text += f"{key} = {quote(value)}\n"
    digest = hashlib.sha256(text.encode()).hexdigest()[:16]
    dest = path.with_name(f"{path.name}.{digest}.toml")
    try:
        with dest.open("x", encoding="utf-8") as stream:
            stream.write(text)
    except FileExistsError:
        if dest.read_text(encoding="utf-8") != text:
            raise
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controls", type=Path, nargs="+")
    parser.add_argument("--hill-id", type=int)
    parser.add_argument("--reports", action="store_true", help="include all three interval sediment CSVs")
    args = parser.parse_args()
    if args.hill_id is not None and len(args.controls) != 1:
        parser.error("--hill-id requires one control")
    for path in args.controls:
        try:
            text = render(path, args.hill_id, reports=args.reports)
            out = path.with_name(path.name + ".toml")
            with out.open("x", encoding="utf-8") as stream:
                stream.write(text)
            print(out)
        except (ValueError, OSError) as error:
            parser.error(str(error))


if __name__ == "__main__":
    main()
