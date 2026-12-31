// Distributed sediment uses the clock and direct water at the toe. Keep
// dt explicitly. Subtracting rounded absolute endpoints can change it.
#[derive(Clone, Copy)]
pub(super) struct Face {
    pub start: f64,
    pub end: f64,
    pub dt: f64,
    pub depth: f64,
}

impl Steps {
    pub fn replay(&self) -> impl Iterator<Item = (Face, Option<Step<'_>>)> {
        let outlet = self.faces.iter().map(|&f| (f, None));
        let full = self.strip_records().map(|s| {
            let face = Face {
                start: s.start,
                end: s.end,
                dt: s.dt,
                depth: s.outlet_depth(),
            };
            (face, Some(s))
        });
        outlet.chain(full)
    }
}
