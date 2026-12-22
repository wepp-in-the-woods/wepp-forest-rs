// The hydraulic and erosion operands are those of the 1641 plateau.
// All rates in SI. The carrier is prescribed steady uniform flow.
struct Plateau {
    q: f64,
    travel: f64,
    shear: f64,
    concentration: f64,
    rate: f64,
    parent: Classes,
    shares: Classes,
    site: Site,
}
impl Plateau {
    fn new() -> Self {
        let input = std::fs::read_to_string("inputs.csv").unwrap();
        let row = input.lines().find(|r| r.starts_with("1641,")).unwrap();
        let site = Site::read(row);
        let p = &site.p;
        let slope = row.split(',').nth(20).unwrap().parse().unwrap();
        let q = 0.03596318587850541 / (29.30675417834724 / 8.);
        let breadth = p.area / site.length;
        let travel = site.length / (site.alpha.powi(2) * q / breadth).cbrt();
        let h = erosion_rill_hydraulics(
            q / p.width * p.spacing,
            &ErosionShearSlopes {
                cnslp: slope,
                slpend: slope,
            },
            &p.cover,
            site.width,
            p.spacing,
            false,
        )
        .unwrap();
        let shear = h.shrsol_pa;
        let (tc, shares) = erosion_yalin_with_class_shares(shear, &p.particles, p.sand).unwrap();
        let f = h.width_m / p.spacing;
        let concentration = tc * p.width * f / q;
        let rate = p.kr * (shear - p.critical).max(0.) * p.area * f;
        let parent = p.particles.map(|p| p.frac);
        Self {
            q,
            travel,
            shear,
            concentration,
            rate,
            parent,
            shares,
            site,
        }
    }
}

const FEED: f64 = 0.6589020236634798 / 0.03596318587850541; // kg/m³, previous boundary
const BINS: usize = 16; // reporting intervals per transit, never controls the solver
impl Plateau {
    // At fixed shear W06's unnormalised class weights are linear in
    // class abundance. The total carrier capacity stays at the parent value.
    fn weights(&self, stock: Classes) -> Classes {
        let w = std::array::from_fn(|k| self.shares[k] * (stock[k] / self.parent[k]));
        let sum = total(w);
        if sum == 0. {
            return [0.; 5];
        }
        w.map(|x| x / sum)
    }
    fn blend(&self, name: &str) -> Classes {
        let mut mix = self.parent;
        let aggregates = mix[2] + mix[3];
        if name != "parent" {
            let small = match name {
                "fine" => 0.75,
                "coarse" => 0.25,
                "absent" => 0.,
                _ => unreachable!(),
            };
            mix[2] = aggregates * small;
            mix[3] = aggregates * (1. - small);
        }
        mix
    }
    fn verify(&self, grade: f64) {
        let mut report = output(
            "plateau.csv",
            "q_m3_s,travel_s,shear_pa,capacity_kg_m3,potential_kg_s,feed_kg_m3,deposit_kg",
        );
        writeln!(
            report,
            "{},{},{},{},{},{FEED},{}",
            self.q,
            self.travel,
            self.shear,
            self.concentration,
            self.rate,
            2. * self.q * self.travel * FEED
        )
        .unwrap();
        let mut weights = output(
            "weights.csv",
            "blend,class,abundance,parent_share,deposit_share",
        );
        for name in ["fine", "coarse", "parent", "absent"] {
            let mix = self.blend(name);
            let mut particles = self.site.p.particles;
            for (k, p) in particles.iter_mut().enumerate() {
                p.frac = mix[k];
            }
            let (_, direct) =
                erosion_yalin_with_class_shares(self.shear, &particles, self.site.p.sand).unwrap();
            for k in 0..5 {
                assert!(relative(direct[k], self.weights(mix)[k]) <= 16. * f64::EPSILON);
                writeln!(
                    weights,
                    "{name},{},{},{},{}",
                    k + 1,
                    mix[k],
                    self.shares[k],
                    direct[k]
                )
                .unwrap();
            }
        }
        // A clear parcel over the whole area for one transit. Compare
        // the fixed carrier to the original W06 cell with an erodible base.
        let p = &self.site.p;
        let v = self.q * self.travel;
        let mut budget = Budget::default();
        let mut water = Load::default();
        p.cell(
            None,
            Contact {
                area: p.area,
                slope: grade,
                q: self.q,
                dt: self.travel,
                rain_rate: 0.,
                water: Strip {
                    spill: 0.,
                    mobile: v / p.area,
                    out: 0.,
                },
                volume: v,
            },
            self.site.width,
            &mut water,
            (3, 1),
            &mut budget,
            &mut Exchange::default(),
            &mut [0.; 2],
        )
        .unwrap();
        let c = self.concentration * v;
        assert!(relative(budget.capacity / self.q, self.concentration) < 16. * f64::EPSILON);
        assert!(
            relative(mass(&water), c * -(-self.rate * self.travel / c).exp_m1())
                < 32. * f64::EPSILON
        );
    }
}

fn loaded(sequence: &str, tick: usize, steps: usize) -> bool {
    let start = match sequence {
        "early" => 0,
        "late" => steps,
        "middle" => steps / 2,
        _ => unreachable!(),
    };
    (start..start + steps).contains(&tick)
}
fn release_trial(
    p: &Plateau,
    args: &[&str],
    summary: &mut Report,
    ledger: &mut Report,
    history: &mut Report,
    fine: &mut Report,
) {
    let [blend, sequence, law, rate, access, n, steps]: [&str; 7] = args.try_into().unwrap();
    let key = args.join(",");
    let rate: f64 = rate.parse().unwrap();
    let access: f64 = access.parse().unwrap();
    let n: usize = n.parse().unwrap();
    let steps: usize = steps.parse().unwrap();
    assert!(n % 4 == 0 && steps >= n && steps % (2 * BINS) == 0);
    let mix = p.blend(blend);
    let initial = p.weights(mix);
    let dt = p.travel / steps as f64;
    let f = n as f64 / steps as f64;
    let volume = p.q * p.travel / n as f64;
    let cap = p.concentration * volume;
    let potential = p.rate * rate * dt / n as f64;
    let seed = mix.map(|x| x * 2. * p.q * p.travel * FEED);
    let feed = p.parent.map(|x| x * p.q * dt * FEED);
    let mut beds = vec![Load::default(); n / 4];
    let cells = beds.len() as f64;
    for bed in &mut beds {
        bed.insert((1, 1), seed.map(|x| x * access / cells));
    }
    let mut moving = vec![Load::default(); n];
    let mut recovered = Load::default();
    let mut exported = Load::default();
    let mut receipts = Load::default();
    let mut gross = 0.;
    let mut trace = Vec::new();
    let mut window = Load::default();
    let mut peak = 0_f64;
    let mut active_peak = 0_f64;
    let mut stop = -1.;
    let mut residues = [0.; 5];
    for tick in 0..4 * steps {
        let mut incoming = Load::default();
        if loaded(sequence, tick, steps) {
            incoming.insert((2, 1), feed);
            receipts.mix(&incoming);
        }
        for (j, water) in moving.iter_mut().enumerate() {
            if j < beds.len() && !beds[j].0.is_empty() {
                let bed = &mut beds[j];
                let shares = match law {
                    "initial" => initial,
                    "update" => p.weights(bed.classes()),
                    "parent" | "bulk" => p.shares,
                    _ => unreachable!(),
                };
                let fresh = ReleaseContact {
                    rule: if law == "bulk" {
                        Rule::Finite
                    } else {
                        Rule::Class
                    },
                    kr: 0.,
                    stock: bed,
                    recovered: &mut recovered,
                    released: &mut gross,
                }
                .exchange(water, cap, shares, potential, 0., p.parent);
                assert_eq!(fresh, 0.);
            }
            // Subcapacity everywhere implies zero W06 settling. A convex
            // mixture of outgoing and residual volumes stays subcapacity.
            if j < beds.len() {
                active_peak = active_peak.max(mass(water) / volume);
            }
            let out = moved(water, f);
            water.mix(&incoming);
            incoming = out;
        }
        let t = dt * (tick + 1) as f64;
        let tag = total(part(&incoming, 0));
        let load = total(part(&incoming, 1));
        if tag > 0. {
            stop = t;
        }
        trace.push((t, [tag, load, part(&incoming, 0)[2], 0., 0., 0.]));
        peak = peak.max((tag + load) / (p.q * dt));
        exported.mix(&incoming);
        window.mix(&incoming);
        if (tick + 1) % (steps / BINS) == 0 {
            let bin = (tick + 1) / (steps / BINS);
            residues = [0.; 5];
            for bed in &beds {
                add(&mut residues, bed.classes());
            }
            let water_m3 = p.q * p.travel / BINS as f64;
            let classes = part(&window, 0);
            let output = window.classes();
            let donor = total(classes);
            let supply = total(part(&window, 1));
            write!(
                history,
                "{key},{bin},{t},{water_m3},{donor},{supply},{},{}",
                mass(&recovered),
                total(residues)
            )
            .unwrap();
            for x in classes.into_iter().chain(output).chain(residues) {
                write!(history, ",{x}").unwrap();
            }
            writeln!(history).unwrap();
            window = Load::default();
        }
    }
    assert!(peak < p.concentration && active_peak < p.concentration && FEED < p.concentration);
    let mut held = Load::default();
    for parcel in &moving {
        held.mix(parcel);
    }
    let mut error = 0_f64;
    for source in 0..2 {
        for k in 0..5 {
            let (start, locked, left, released) = if source == 0 {
                (
                    seed[k],
                    seed[k] * (1. - access),
                    residues[k],
                    recovered.classes()[k],
                )
            } else {
                (part(&receipts, source)[k], 0., 0., 0.)
            };
            let out = part(&exported, source)[k];
            let mobile = part(&held, source)[k];
            error = error.max(relative(start, locked + left + out + mobile));
            if source == 0 {
                error = error.max(relative(released, out + mobile));
                error = error.max(relative(start * access, left + released));
            }
            assert!(
                [start, locked, left, released, out, mobile]
                    .iter()
                    .all(|x| x.is_finite() && *x >= 0.)
            );
            writeln!(
                ledger,
                "{key},{},{},{start},{locked},{left},{released},{out},{mobile}",
                source + 1,
                k + 1
            )
            .unwrap();
        }
    }
    assert!(error <= 1e-7, "{key} {error}");
    let [first, p01, p50, p99, _] = pulse_times(&trace, 0);
    let [front, f01, f50, _, _] = pulse_times(&trace, 1);
    // Allocate the crossing parcel in its actual composition. This is
    // based on the observed export window, including censored histories.
    write!(fine, "{key}").unwrap();
    for group in trace.chunks_exact(steps / (2 * BINS)) {
        let mass: f64 = group.iter().map(|(_, row)| row[0]).sum();
        let small: f64 = group.iter().map(|(_, row)| row[2]).sum();
        write!(fine, ",{mass},{small}").unwrap();
    }
    writeln!(fine).unwrap();
    let target = 0.25 * total(part(&exported, 0));
    let mut remaining = target;
    let mut small = 0.;
    let mut quarter_end = -1.;
    for (t, row) in &trace {
        if remaining == 0. {
            break;
        }
        if row[0] > 0. {
            let used = remaining.min(row[0]);
            small += row[2] * (used / row[0]);
            remaining -= used;
            quarter_end = *t;
        }
    }
    assert_eq!(remaining, 0.);
    let early_share = if target > 0. { small / target } else { -1. };
    if steps == n {
        let start = match sequence {
            "early" => 0,
            "late" => steps,
            _ => steps / 2,
        };
        for (j, (_, row)) in trace.iter().enumerate() {
            assert_eq!(
                row[1],
                if (start + steps..start + 2 * steps).contains(&j) {
                    total(feed)
                } else {
                    0.
                }
            );
        }
    }
    writeln!(summary,"{key},{},{},{},{},{},{},{},{},{first},{p01},{p50},{p99},{stop},{front},{f01},{f50},{peak},{active_peak},{error},{early_share},{quarter_end}",total(seed),mass(&receipts),mass(&recovered),total(part(&exported,0)),total(part(&exported,1)),total(part(&held,0)),total(part(&held,1)),total(residues)).unwrap();
}
pub fn selective_lab() {
    let p = Plateau::new();
    let row = std::fs::read_to_string("inputs.csv").unwrap();
    p.verify(
        row.lines()
            .find(|r| r.starts_with("1641,"))
            .unwrap()
            .split(',')
            .nth(20)
            .unwrap()
            .parse()
            .unwrap(),
    );
    let key = "blend,sequence,law,rate,access,n,steps";
    let mut summary = output(
        "runs.csv",
        &format!(
            "{key},seed_kg,input_kg,released_kg,tag_kg,feed_kg,tag_mobile_kg,feed_mobile_kg,left_kg,first_s,p01_s,p50_s,p99_s,last_s,feed_first_s,feed_p01_s,feed_p50_s,peak_g_l,bed_peak_g_l,error,early_share,quarter_end_s"
        ),
    );
    let mut ledger = output(
        "balance.csv",
        &format!("{key},source,class,start_kg,locked_kg,left_kg,released_kg,out_kg,mobile_kg"),
    );
    let mut history = output(
        "history.csv",
        &format!(
            "{key},bin,end_s,water_m3,tag_kg,feed_kg,released_kg,left_kg,tag1,tag2,tag3,tag4,tag5,out1,out2,out3,out4,out5,left1,left2,left3,left4,left5"
        ),
    );
    let mut fine = output(
        "fine.csv",
        "case followed by tagged and small aggregate masses at 32 bins per transit",
    );
    for line in std::fs::read_to_string("cases").unwrap().lines() {
        release_trial(
            &p,
            &line.split(',').collect::<Vec<_>>(),
            &mut summary,
            &mut ledger,
            &mut history,
            &mut fine,
        );
    }
}
