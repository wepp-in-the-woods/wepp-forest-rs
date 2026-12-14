#!/usr/bin/env bash
# Run from wepp-forest-rs. Keep both the source exports and outputs in scratch.
set -euo pipefail
work=$(realpath -m "${1:?new output directory}")
forest=$(realpath "${2:?Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive 77f6f327fbb3081ab3685af17b7a20b7802a8287 src | tar -xC "$work"
python3 - >"$work/input" <<'PY'
from datetime import date
from pathlib import Path

cli = Path("diagnostics/hillslopes/cloud/si/single-input-acceptance-20260925/wepp/runs/p1.cli")
for line in cli.read_text().splitlines()[15:]:
    fields = line.split()
    day, month, year = map(int, fields[:3])
    if year > 2021:
        break
    print(date(year, month, day).timetuple().tm_yday, fields[9], fields[7], fields[8])
PY
cat >"$work/src/check.for" <<'F'
      program check
      include 'pmxhil.inc'
      include 'pmxpln.inc'
      include 'pmxelm.inc'
      include 'pmxtls.inc'
      include 'pmxtil.inc'
      include 'cupdate.inc'
      include 'cstruc.inc'
      include 'cangie.inc'
      include 'cclim.inc'
      real halfdy,estrad,decl,ratio
      integer hour
      iplane=1
      call aspect(44.17,180.,0.1)
   10 read(*,*,end=20) sdate,radly,tmax,tmin
      call sunmap(estrad,halfdy,decl)
      do hour=1,24
        call radcur(sdate,hour,radlat,decl,ratio)
        call hrtmp(hour,halfdy)
        write(*,*) sdate,hour,radlat,eqlat,delong,halfdy,decl,
     1   estrad,rpoth,radpot,cloudC,ratio,hrtemp
      enddo
      goto 10
   20 end
F
(
    cd "$work/src"
    make -f makefile -f - solar_check <<'MAKE'
solar_check: check_hill.o aspect_hill.o sunmap_hill.o psolr_hill.o radcur_hill.o hrtmp_hill.o deterministic_trig_hill.o $(MATH_OBJS)
	$(FC) $^ $(MATH_LDFLAGS) $(LDFLAGS) -o $@
MAKE
    ./solar_check <../input >../forest
) >"$work/build.log" 2>&1
cat >"$work/check.rs" <<'RS'
mod portable;
mod solar;
fn main() {
    let geo = solar::geometry(std::hint::black_box(44.17), 0.1, 180.);
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let mut values = row.split_whitespace();
        let day: i32 = values.next().unwrap().parse().unwrap();
        let mut next = || values.next().unwrap().parse::<f32>().unwrap();
        let (rad, hi, lo) = (next(), next(), next());
        let sky = solar::sunmap(rad, day, geo);
        for hour in 1..=24 {
            let ratio = solar::radcur(day as f32, hour as f32, geo.radlat, sky.dsunmp);
            let temp = solar::hrtmp(hour, sky.halfdy, hi, lo);
            println!("{day} {hour} {} {} {} {} {} {} {} {} {} {ratio} {temp}",
                geo.radlat, geo.eqlat, geo.delong, sky.halfdy, sky.dsunmp,
                sky.estrad_mj_m2, sky.rpoth_mj_m2, sky.radpot_ly, sky.cloud_fraction);
        }
    }
}
RS
for lane in parent fixed; do
    rev=38724452f3b090b74dae1203c3900603567a1376
    if [[ $lane == fixed ]]; then rev=39ecbfa3042958be4de261cc217b38340b35d21a; fi
    for name in solar portable; do
        git show "$rev:src/continuous/$name.rs" >"$work/$name.rs"
    done
    rustc --edition 2021 -A dead_code -O "$work/check.rs" -o "$work/check"
    "$work/check" <"$work/input" >"$work/$lane"
done
python3 - "$work" <<'PY'
from pathlib import Path
from struct import pack
import sys

def read(name):
    with (Path(sys.argv[1]) / name).open() as stream:
        return [pack("ii11f", int(d), int(h), *map(float, values))
                for d, h, *values in map(str.split, stream)]

native, parent, fixed = map(read, ("forest", "parent", "fixed"))
assert len(native) == len(parent) == len(fixed) == 731 * 24
assert parent != native
assert native == fixed
print(len(fixed), "hourly solar and air temperature records match Forest in single precision")
PY
