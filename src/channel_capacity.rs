//! Class transport capacity from openWEPP ce22bcd, kernel/routing/00_ws15_ws18_scaffold_and_hydraulics.rs.
const WS10_ZERO_THRESHOLD: f64 = 1.0e-12;
const WS18_AGRAV: f64 = 32.2;
pub(super) const WS18_MSDH2O: f64 = 1.94;
const WS18_KNVIS: f64 = 1.05e-05;
const WS18_YALCON: f64 = 0.635;
const WS18_SHIELD_REYNOLDS: [f64; 8] = [1.0, 2.0, 4.0, 8.0, 12.0, 100.0, 400.0, 1000.0];
const WS18_SHIELD_VALUES: [f64; 8] = [0.0772, 0.0579, 0.04, 0.035, 0.034, 0.045, 0.055, 0.057];
// Hydraulic coefficients depend on applied shear and the particle properties.
// Both R3 substeps use these same coefficients with different sediment loads.
#[derive(Clone, Copy)]
pub(super) struct TransportCapacity<const N: usize> {
    coef: [f64; N],
    p: [f64; N],
    dltrat: [f64; N],
    ws: [f64; N],
}

struct Ws18TrncapState<const N: usize> {
    coef: [f64; N],
    p: [f64; N],
    dltrat: [f64; N],
    ws: [f64; N],
    qs_local: [f64; N],
}
fn ws18_shield_parameter(reyn: f64) -> f64 {
    if reyn <= WS10_ZERO_THRESHOLD {
        return WS18_SHIELD_VALUES[0];
    }

    let reynolds = reyn.ln();
    if reyn < WS18_SHIELD_REYNOLDS[0] {
        let i = 1;
        let slope = (WS18_SHIELD_VALUES[i].ln() - WS18_SHIELD_VALUES[i - 1].ln())
            / (WS18_SHIELD_REYNOLDS[i].ln() - WS18_SHIELD_REYNOLDS[i - 1].ln());
        let ycr = WS18_SHIELD_VALUES[0].ln() - (slope * (WS18_SHIELD_REYNOLDS[0].ln() - reynolds));
        return ycr.exp();
    }

    if reyn > WS18_SHIELD_REYNOLDS[WS18_SHIELD_REYNOLDS.len() - 1] {
        let i = WS18_SHIELD_REYNOLDS.len() - 1;
        let slope = (WS18_SHIELD_VALUES[i].ln() - WS18_SHIELD_VALUES[i - 1].ln())
            / (WS18_SHIELD_REYNOLDS[i].ln() - WS18_SHIELD_REYNOLDS[i - 1].ln());
        let ycr = WS18_SHIELD_VALUES[i] + (slope * (reynolds - WS18_SHIELD_REYNOLDS[i].ln()));
        return ycr.exp();
    }

    for i in 1..WS18_SHIELD_REYNOLDS.len() {
        if reyn >= WS18_SHIELD_REYNOLDS[i - 1] && reyn <= WS18_SHIELD_REYNOLDS[i] {
            let slope = (WS18_SHIELD_VALUES[i].ln() - WS18_SHIELD_VALUES[i - 1].ln())
                / (WS18_SHIELD_REYNOLDS[i].ln() - WS18_SHIELD_REYNOLDS[i - 1].ln());
            let ycr = WS18_SHIELD_VALUES[i - 1].ln()
                + (slope * (reynolds - WS18_SHIELD_REYNOLDS[i - 1].ln()));
            return ycr.exp();
        }
    }

    WS18_SHIELD_VALUES[WS18_SHIELD_VALUES.len() - 1]
}

pub(super) fn ws18_trncap<const N: usize>(
    effsh: f64,
    qs: &[f64; N],
    crdia_ft: &[f64; N],
    crspg: &[f64; N],
) -> [f64; N] {
    TransportCapacity::new(effsh, crdia_ft, crspg).for_load(qs)
}

impl<const N: usize> TransportCapacity<N> {
    pub(super) fn for_load(&self, qs: &[f64; N]) -> [f64; N] {
        let mut state = Ws18TrncapState {
            coef: self.coef,
            p: self.p,
            dltrat: self.dltrat,
            ws: self.ws,
            qs_local: qs.map(|q| q.max(1.0e-31)),
        };
        let mut mycount = 0_u32;
        loop {
            if let Some(result) = ws18_trncap_terminal_result(&state, &mut mycount) {
                return result;
            }
            ws18_trncap_redistribute(&mut state);
        }
    }

    pub(super) fn new(effsh: f64, crdia_ft: &[f64; N], crspg: &[f64; N]) -> Self {
        if effsh <= 0.0 {
            return Self {
                coef: [0.; N],
                p: [0.; N],
                dltrat: [0.; N],
                ws: [0.; N],
            };
        }
        let class_count = N;
        let vstar = (effsh / WS18_MSDH2O).sqrt();
        let coef_base = vstar * WS18_AGRAV * WS18_MSDH2O;

        let mut coef = [0.0_f64; N];
        let mut delta = [0.0_f64; N];
        let mut p = [0.0_f64; N];
        let mut dltrat = [0.0_f64; N];
        let mut ws = [0.0_f64; N];

        for k in 0..class_count {
            coef[k] = coef_base * crdia_ft[k] * crspg[k];
        }

        let mut t = 0.0_f64;
        for k in 0..class_count {
            let reyn = vstar * crdia_ft[k] / WS18_KNVIS;
            let ycrit = ws18_shield_parameter(reyn.max(1.0e-12));
            let mut delta_k =
                (vstar * vstar / ((crspg[k] - 1.0) * WS18_AGRAV * crdia_ft[k] * ycrit)) - 1.0;
            if delta_k <= 0.0 || !delta_k.is_finite() {
                delta_k = 0.0;
                p[k] = 0.0;
            } else {
                let sigma = delta_k * 2.45 * crspg[k].powf(-0.4) * ycrit.sqrt();
                p[k] = WS18_YALCON * delta_k * wepp_forest_rs::yalin_factor(sigma);
            }
            delta[k] = delta_k;
            t += delta_k;
        }

        if t == 0.0 {
            t = 1000.0;
        }

        for k in 0..class_count {
            dltrat[k] = delta[k] / t;
            ws[k] = p[k] * dltrat[k] * coef[k];
        }

        Self {
            coef,
            p,
            dltrat,
            ws,
        }
    }
}

#[allow(clippy::needless_range_loop)]
fn ws18_trncap_terminal_result<const N: usize>(
    state: &Ws18TrncapState<N>,
    mycount: &mut u32,
) -> Option<[f64; N]> {
    let class_count = state.qs_local.len();
    let mut flagd1 = 0_usize;
    let mut flagd2 = 0_usize;
    let mut flagd3 = 0_usize;
    let mut wsqrat = [0.0_f64; N];

    for k in 0..class_count {
        if state.qs_local[k] > 0.0 {
            wsqrat[k] = state.ws[k] / state.qs_local[k];
            if wsqrat[k] > 1.0 {
                flagd3 += 1;
            }
            if wsqrat[k] >= 1.0 {
                flagd1 += 1;
            }
            if wsqrat[k] <= 1.0 {
                flagd2 += 1;
            }
        }
    }

    if flagd2 == class_count || flagd3 == class_count {
        return Some(state.ws);
    }

    if flagd3 != class_count {
        *mycount += 1;
        if *mycount > 20 || flagd1 == class_count {
            let mut smdrat = 0.0_f64;
            for k in 0..class_count {
                let denominator = state.coef[k] * state.p[k];
                if denominator > WS10_ZERO_THRESHOLD {
                    smdrat += state.qs_local[k] / denominator;
                }
            }
            let a = if smdrat > WS10_ZERO_THRESHOLD {
                let mut scale = 1.0 / smdrat;
                if scale > 0.999_99 && scale < 1.000_009_9 {
                    scale = 1.0;
                }
                scale
            } else {
                1.0
            };

            return Some(state.qs_local.map(|value| a * value));
        }
    }

    None
}

#[allow(clippy::similar_names)]
fn ws18_trncap_redistribute<const N: usize>(state: &mut Ws18TrncapState<N>) {
    let class_count = state.qs_local.len();
    let mut smdrqt = 0.0_f64;
    let mut smdrat = 0.0_f64;

    for k in 0..class_count {
        let ratio = if state.qs_local[k] > 0.0 {
            state.ws[k] / state.qs_local[k]
        } else {
            0.0
        };
        if ratio >= 1.0 {
            let denominator = state.coef[k] * state.p[k];
            if denominator > WS10_ZERO_THRESHOLD {
                smdrqt += state.qs_local[k] / denominator;
            }
            state.ws[k] = state.qs_local[k];
        } else {
            smdrat += state.dltrat[k];
        }
    }

    let excap = 1.0 - smdrqt;
    let smdrat_guard = if smdrat.abs() <= WS10_ZERO_THRESHOLD {
        1_000_000.0
    } else {
        smdrat
    };
    for k in 0..class_count {
        let ratio = if state.qs_local[k] > 0.0 {
            state.ws[k] / state.qs_local[k]
        } else {
            0.0
        };
        if ratio < 1.0 {
            state.ws[k] = state.dltrat[k] / smdrat_guard * excap * state.p[k] * state.coef[k];
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ten_identical_classes_share_the_one_class_capacity() {
        // Same supply and properties. With all classes below capacity,
        // their shares must sum to the single-class result.
        let diameter = 0.0006562;
        let one = ws18_trncap(0.2, &[0.], &[diameter], &[2.65])[0];
        let ten = ws18_trncap(0.2, &[0.; 10], &[diameter; 10], &[2.65; 10]);
        assert!(one > 0.);
        for tc in ten {
            assert!((10. * tc - one).abs() <= 16. * f64::EPSILON * one);
        }
    }

    #[test]
    fn permuting_properties_and_load_together_preserves_capacity() {
        let d = [0.000006562, 0.0006562, 0.0009843];
        let g = [2.6, 2.65, 1.6];
        let q = [0.001, 1., 0.003];
        let tc = ws18_trncap(0.2, &q, &d, &g);
        let swap = |a: [f64; 3]| [a[2], a[1], a[0]];
        let permuted = swap(ws18_trncap(0.2, &swap(q), &swap(d), &swap(g)));
        for (x, y) in tc.into_iter().zip(permuted) {
            assert!(x.is_finite() && x >= 0.);
            assert!((x - y).abs() <= 64. * f64::EPSILON * x);
        }
    }
}
