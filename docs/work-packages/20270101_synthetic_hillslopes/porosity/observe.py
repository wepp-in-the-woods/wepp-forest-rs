"""Add the hourly sediment and particle transfers to the I0 water observer."""

from pathlib import Path

p = Path("src/continuous/erosion/timed/distributed.rs")
s = p.read_text()
marker = "            let supply = load + det;"
assert s.count(marker) == 1
p.write_text(
    s.replace(
        marker,
        """            if source.1 <= 14 {
                eprintln!("E,{},{},{h},{idx},{dt},{load},{det},{dep},{},{},{},{},{},{},{},{},{},{},{}",
                    source.1,source.0,total(exported),link.kg[0],link.kg[1],link.kg[2],link.kg[3],link.kg[4],
                    exported[0],exported[1],exported[2],exported[3],exported[4]);
            }
"""
        + marker,
    )
)
