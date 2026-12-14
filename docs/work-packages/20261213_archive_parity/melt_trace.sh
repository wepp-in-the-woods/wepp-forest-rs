#!/usr/bin/env bash
# Native observations for P2 and P144. No changes to either checkout.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?provide a fresh output directory}")
forest=$(realpath "${2:?provide a Forest clone}")
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
mkdir "$work"
for rev in 61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e 01b433db0abee2d893e2fb1e51d705950efe52de; do
    dir="$work/$rev"
    mkdir "$dir"
    git -C "$forest" archive "$rev" src fpm-src | tar -xC "$dir"
    (
        cd "$dir/src"
        gfortran -O2 -std=legacy -fcheck=all -finit-local-zero -fno-align-commons \
            -ffpe-trap=invalid,zero,overflow -mcmodel=medium -no-pie -I . \
            "$pkg/p144_empty.for" mltbtm.for locate.for wepp_observe.for -o ../empty
        rc=0
        ../empty >../probe.log || rc=$?
        test "$rc" = 1
        awk 'NF==4 && $1<0 && $2<0 {bad=1;print} END{exit !bad}' ../probe.log
    )
done
(
    cd "$dir/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill "$work/native"
    python3 - <<'PY'
from pathlib import Path

def insert(name, anchor, code):
    p = Path(name + ".for")
    t = p.read_text()
    assert t.count(anchor) == 1
    p.write_text(t.replace(anchor, code + anchor))

insert("frzng", "           watpdg(iplane) = watpdg(iplane)- pfrzw", """
      if(year.eq.2017.and.sdate.eq.15.and.hour.eq.24)
     1 write(6,*) "POND",surtmp(hour),dmfrsn,qdry,qouttp,
     1 pfrzw,fztime,watpdg(iplane),slsic(1,1,iplane)
""")
for stem in ("mlttp", "mltbtm"):
    for anchor, label in [("      if ((mlteng*(3600.-mltime)", "ENTER"),
                          ("      mltime = mltime + flmlt", "EXIT")]:
        insert(stem, anchor, f"""
      if(year.eq.2009.and.sdate.eq.353.and.hour.eq.22)
     1 write(6,*) "{label} {stem}",iplane,wklyn,wkflyn,
     1 slfsd(wkflyn,wklyn,iplane),slsic(wkflyn,wklyn,iplane),
     1 slsw(wkflyn,wklyn,iplane),nwfrzz(wklyn,iplane),
     1 frozen(wklyn,iplane),watpdg(iplane),frdp(iplane),mlteng
""")
PY
    make -j12 wepp_hill
    make prepare_watershed_includes
) >"$work/build.log" 2>&1
for deck in tile/regional-0.001-derived/hourly/p2.run cloud/fr/fractious-injustice/wepp/runs/p144.run; do
    name=$(basename "$deck" .run)
    root=$work/$name
    for lane in clean observed; do
        python3 -B tools/stage_hillslope.py "$deck" "$root/$lane"
        binary=$work/native
        if test "$lane" = observed; then binary=$dir/src/wepp_hill; fi
        (cd "$root/$lane/runs" && "$binary" <"$name.run" >../log)
        grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$root/$lane/log"
    done
    for field in wat element; do
        cmp "$root/clean/output/"*."$field".dat "$root/observed/output/"*."$field".dat
    done
done
awk '$1=="POND" && $7==3600 {ok=1;print} END{exit !ok}' "$work/p2/observed/log"
awk '$2=="mlttp" || $2=="mltbtm" {print}
     $1=="EXIT" && $2=="mltbtm" && $9<0 && $10<0 {bad=1}
     END{exit !bad}' "$work/p144/observed/log"
