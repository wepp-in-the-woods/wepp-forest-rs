"""Instrument a scratch checkout only. Move guaranteed spill into the next hour."""

import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
assert not (root / ".git").exists() and root != Path.cwd()


def edit(name, edits):
    path = root / "src" / (name + ".rs")
    text = path.read_text()
    for old, new in edits:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path.write_text(text)


edit(
    "groundwater",
    [
        (
            "pub struct ReachDay {",
            """pub struct ReachDay {
    pub early: [f64;24],
    pub issued: f64,""",
        ),
        (
            "Ok(ReachDay {",
            """Ok(ReachDay {
            early:[0.;24], issued:0.,""",
        ),
        (
            "    pub fn local_m3(&self)",
            """    pub fn advance_spill(&mut self, hours: &[u8]) {
        let max_room = self.reach.capacity - (self.opening - self.withdrawn);
        let mut sum = 0.;
        for (h,b) in hours.chunks_exact(8).take(23).enumerate() {
            sum += f64::from_le_bytes(b.try_into().unwrap());
            let additional = (sum - max_room - self.issued).max(0.);
            self.early[h+1] = additional;
            self.issued += additional;
        }
    }
    pub fn local_m3(&self)""",
        ),
        ("        self.inflow\n", "        self.inflow + self.issued\n"),
        (
            "    pub channel_recharge: f64,",
            "    pub issued:f64,\n    pub channel_recharge: f64,",
        ),
        (
            "        let closing = if hill >= room",
            "        let mut closing = if hill >= room",
        ),
        (
            "        Ok(Balance {",
            """        assert!(self.issued <= closing.pending + 1e-8);
        closing.pending = (closing.pending - self.issued).max(0.);
        Ok(Balance {
            issued:self.issued,""",
        ),
    ],
)
edit(
    "connected",
    [
        (
            "pub(super) struct System {",
            "pub(super) struct System {\n    clock:Vec<u8>,day:usize,",
        ),
        (
            "            laws,\n            stocks,",
            """            clock:fs::read("hourly.bin")?,day:0,
            laws,
            stocks,""",
        ),
        (
            "for ((ch, law), &stock) in channels.iter_mut().zip(&self.laws).zip(&self.stocks) {",
            "for (i,((ch, law), &stock)) in channels.iter_mut().zip(&self.laws).zip(&self.stocks).enumerate() {",
        ),
        (
            "            ch.water.receiver = Some(law.open(stock)?);",
            """            let mut bed=law.open(stock)?;
            let offset=(i*4749+self.day)*24*8;
            bed.advance_spill(&self.clock[offset..offset+24*8]);
            ch.water.receiver = Some(bed);""",
        ),
        (
            "        let date = NaiveDate",
            "        self.day+=1;\n        let date = NaiveDate",
        ),
        (
            "                - next.pending();\n            self.ledger",
            "                - next.pending() - b.issued;\n            self.ledger",
        ),
        (
            "                    s.pending(),\n                    b.seepage,",
            "                    s.pending()+b.issued,\n                    b.seepage,",
        ),
    ],
)
edit(
    "channel",
    [
        (
            "for (i, share) in wepp_forest_rs::groundwater::intervals(v).enumerate() {",
            """for (i, share) in wepp_forest_rs::groundwater::intervals((v-bed.issued).max(0.)).enumerate() {
                let share = share + bed.early[i/6] / 6.;""",
        )
    ],
)
