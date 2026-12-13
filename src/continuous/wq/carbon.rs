//! Diagnostic balance of incorporated residue C only, kg C per local ha.
//! Fresh and live stocks come from chemistry. The unresolved destination
//! of dead microbial C is carried explicitly, without assuming stabilization.
use super::{Result, coupled};
use std::io::Write;

pub(super) const HEADER: &str = "year,month,day,julian_day,ofe,layer,area_ha,opening_c,buried_c,root_c,processed_c,growth_c,turnover_c,respired_c,residue_c,live_c,unresolved_c,closing_c,residual_c";

#[derive(Default)]
pub(super) struct Layer {
    cn: f64,
    opening: f64,
    pub buried: f64,
    pub roots: f64,
    processed: f64,
    growth: f64,
    turnover: f64,
    respired: f64,
    unresolved: f64,
}

impl Layer {
    pub fn new(dry: f64, cn: f64) -> Self {
        Self {
            cn,
            opening: coupled::RESIDUE_C * dry,
            ..Self::default()
        }
    }

    pub fn reaction(&mut self, t: &coupled::Transfers) {
        self.processed = t.processed_c;
        self.growth = self.cn * (t.from_nh4 + t.from_no3);
        self.respired = t.respired_c;
        self.turnover = self.cn * t.turnover;
    }

    pub fn finish(&mut self, out: &mut impl Write, key: &str, dry: f64, live_n: f64) -> Result<()> {
        let residue = coupled::RESIDUE_C * dry;
        let live = self.cn * live_n;
        let unresolved = self.unresolved + self.turnover;
        let closing = residue + live + unresolved;
        let residual = self.opening + self.buried + self.roots - self.respired - closing;
        let fields = [
            self.opening,
            self.buried,
            self.roots,
            self.processed,
            self.growth,
            self.turnover,
            self.respired,
            residue,
            live,
            unresolved,
            closing,
        ];
        let tol = 1e-12 * self.opening.max(closing).max(1.);
        if fields.iter().any(|x| !x.is_finite() || *x < 0.)
            || residual.abs() > tol
            || (self.processed - self.growth - self.respired).abs() > tol
        {
            return Err(format!("invalid residue C balance at {key}, residual {residual}").into());
        }
        write!(out, "{key}")?;
        for x in fields.into_iter().chain([residual]) {
            write!(out, ",{x:.16e}")?;
        }
        writeln!(out)?;
        *self = Self {
            cn: self.cn,
            opening: closing,
            unresolved,
            ..Self::default()
        };
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn turnover_carries_across_inactive_days_and_rejects_unfunded_mass() {
        let mut layer = Layer::new(100., 8.);
        let mut out = Vec::new();
        layer.buried = 44.;
        layer.roots = 22.;
        layer.reaction(&coupled::Transfers {
            processed_c: 22.,
            respired_c: 14.,
            from_nh4: 1.,
            ..Default::default()
        });
        layer.finish(&mut out, "1", 200., 1.).unwrap();
        layer.reaction(&coupled::Transfers {
            turnover: 0.25,
            ..Default::default()
        });
        layer.finish(&mut out, "2", 200., 0.75).unwrap();
        layer.finish(&mut out, "3", 200., 0.75).unwrap();
        assert_eq!(layer.unresolved, 2.);
        assert_eq!(layer.opening, 96.);
        assert!(layer.finish(&mut out, "4", 201., 0.75).is_err());
    }
}
