"""Record daily sums of hourly withdrawals, only in an archived scratch tree."""

from pathlib import Path

p = Path("src/continuous/soil.rs")
s = p.read_text()


def sub(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


sub(
    "pub struct Column {",
    """pub struct Column {
    pub(super) watch: Option<[f64; 6]>,""",
)
sub("            flows: None,", "            flows: None, watch: None,")
sub(
    "        let mut left = lateral;",
    """        if let Some(row) = &mut self.watch {
            row[0] += 1.;
            if lateral > 0. {
                row[1] += 1.;
                if lateral == drainable {row[2] += 1.;}
                // No upper layer conducts or adds wet depth in these hours.
                let bottom = self.layers.last().unwrap().dz as Depth;
                if conducting_depth == bottom && wet_depth == bottom
                    && self.layers.last().unwrap().st >= self.layers.last().unwrap().threshold as Depth {
                    row[3] += f64::from(lateral);
                }
            }
        }
        let last = self.layers.len()-1;
        let mut left = lateral;""",
)
sub(
    "            l.st -= draw;\n            left -= draw;",
    """            if let Some(row) = &mut self.watch {
                row[if i==last {4} else {5}] += f64::from(draw);
            }
            l.st -= draw;
            left -= draw;""",
)
p.write_text(s)
p = Path("src/continuous/driver.rs")
s = p.read_text()
sub(
    "            let lateral_in = transfer.hourly_volume",
    """            if d.year>=1982 && julian > (if d.year%4==0 {305} else {304}) {
                column.watch=Some([0.;6]);
            }
            let lateral_in = transfer.hourly_volume""",
)
sub(
    "            let Drainage {\n                tile,",
    """            if let Some([calls,active,cap,sole,base,upper])=column.watch.take() {
                let l=column.layers.last().unwrap();
                eprintln!("LAT,{},{},{},{area},{gradient},{length},{},{},{},{},{},{},{calls},{active},{cap},{sole},{base},{upper}",
                    d.year,julian,index+1,l.dz,l.lateral_k,l.ks,l.threshold,l.ul,l.st);
            }
            let Drainage {
                tile,""",
)
p.write_text(s)
