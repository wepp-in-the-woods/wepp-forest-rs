include!("patches.rs");
use std::io::{BufWriter, Write};
include!("alternate.rs");
fn output(name: &str, header: &str) -> BufWriter<std::fs::File> {
    let mut f = BufWriter::new(std::fs::File::create(name).unwrap());
    writeln!(f, "{header}").unwrap();
    f
}
struct Site {
    id: usize,
    length: f64,
    alpha: f64,
    width: f64,
    points: Vec<(f64, f64)>,
    p: Physics,
}
impl Site {
    fn read(row: &str) -> Self {
        let fields: Vec<_> = row.split(',').collect();
        let x = |i: usize| fields[i].parse::<f64>().unwrap();
        let list = |i: usize| {
            fields[i]
                .split_whitespace()
                .map(|s| s.parse::<f64>().unwrap())
                .collect::<Vec<_>>()
        };
        let points = list(24).chunks_exact(2).map(|v| (v[0], v[1])).collect();
        let data = list(25);
        let particles = std::array::from_fn(|i| {
            let a = &data[8 * i..];
            ErosionParticleClass {
                dia_m: a[0],
                spg: a[1],
                frac: a[2],
                fall_m_s: a[3],
                frcly: a[4],
                frslt: a[5],
                frsnd: a[6],
                frorg: a[7],
            }
        });
        let p = Physics {
            particles,
            cover: ErosionRillCoverInputs {
                rilcov: x(12),
                canhgt_m: x(13),
                hmax_m: x(14),
                flivmx: x(15),
            },
            delivery: InterrillDelivery {
                ratio: 0.,
                fractions: [0.; 5],
            },
            slopes: Vec::new(),
            sand: x(23),
            spacing: x(9),
            width: x(5),
            area: x(4),
            critical: x(7),
            kr: x(8),
            ki: 0.,
            temporary: false,
        };
        Self {
            id: x(0) as usize,
            length: x(3),
            alpha: x(6),
            width: x(10),
            points,
            p,
        }
    }
    fn slope(&self, x: f64) -> f64 {
        if self.id == 1641 {
            return if x < 0.05 { 0.28 } else { 0.5 };
        }
        let k = self
            .points
            .partition_point(|&(a, _)| a < x)
            .clamp(1, self.points.len() - 1);
        let (a, b) = self.points[k - 1];
        let (d, e) = self.points[k];
        b + (e - b) * (x - a) / (d - a)
    }
    fn stress(&self, q: f64, slope: f64) -> f64 {
        erosion_rill_hydraulics(
            q / self.p.width * self.p.spacing,
            &ErosionShearSlopes {
                cnslp: slope,
                slpend: slope,
            },
            &self.p.cover,
            self.width,
            self.p.spacing,
            false,
        )
        .unwrap()
        .shrsol_pa
    }
}

#[derive(Default, Clone, Copy)]
struct Section {
    exposure: f64,
    potential: f64,
    peak: f64,
    first: f64,
    wet: f64,
    early_potential: f64,
    peak_end: f64,
    first_start: f64,
    gross: [f64; 4],
    l1: f64,
    early: f64,
    qmax: f64,
    rise: f64,
    fall: f64,
    pre: f64,
    post: f64,
}
fn experiment<const REPORT: bool>(
    site: &mut Site,
    kind: &str,
    n: usize,
    c: f64,
    aligned: bool,
    mode: &str,
    records: &mut impl Write,
    errors: &mut impl Write,
    fluxes: &mut impl Write,
    transport: &mut impl Write,
) {
    let id = site.id;
    let short = 29.30675417834724 / 8.;
    let rate = match id {
        1641 => 0.03596318587850541 / short,
        925 => 0.03005799226877129,
        1143 => 13.387247454155581 / 60.,
        _ => unreachable!(),
    };
    let width = site.p.area / site.length;
    let v = (site.alpha.powi(2) * rate / width).cbrt();
    let h0 = rate / width / v;
    let travel = site.length / v;
    let rectangle = kind == "pulse";
    let fan = kind == "fan";
    let stop = if !rectangle {
        2. * travel
    } else if id == 1641 {
        600.
    } else {
        4. * travel + 60.
    };
    let t = if fan {
        0.
    } else if !rectangle {
        stop
    } else if id == 925 {
        travel
    } else if id == 1143 {
        60.
    } else {
        short
    };
    let dx = site.length / n as f64;
    let area = site.p.area / n as f64;
    let nominal = c * dx / (1.5 * v);
    let origin = if aligned { t } else { 0. };
    let mut tick = 1 - (origin / nominal).ceil() as i32;
    let label = format!("{id},{kind},{n},{c},{aligned},{mode}");
    let faces: Vec<_> = (1..=n)
        .map(|j| {
            let x = j as f64 * dx;
            if fan {
                Face {
                    front: 0.,
                    b: 2. * x / (3. * v),
                }
            } else {
                Face::new(x, v, t)
            }
        })
        .collect();
    site.p.slopes = (0..n)
        .map(|i| site.slope((i as f64 + 0.5) / n as f64))
        .collect();
    let threshold: Vec<_> = if !REPORT {
        vec![]
    } else {
        site.p
            .slopes
            .iter()
            .map(|&s| {
                let (mut a, mut b) = (0_f64, rate * 2.);
                if site.stress(b, s) <= site.p.critical {
                    return b;
                }
                while a.next_up() < b {
                    let m = (a + b) / 2.;
                    if site.stress(m, s) > site.p.critical {
                        b = m
                    } else {
                        a = m
                    }
                }
                a
            })
            .collect()
    };
    let opening = if fan { h0 } else { 0. };
    let plane = Plane {
        length: site.length as f32,
        alpha: site.alpha as f32,
        ks: 0.,
        percolation: 0.,
        depression: 0.,
        suction: 0.,
    };
    let mut wave = Wave::uniform(n, opening);
    let mut workspace = Workspace::new(vec![0.; n]);
    let mut trial = Trial::new(n, opening);
    let mut strips = vec![Strip::default(); n];
    let mut zones = [Section::default(); 20];
    let (mut now, mut sent, mut exported, mut worst, mut steps) = (0., 0., 0., 0_f64, 0);
    // Secondary transport runs reuse the accepted ledger for clear and
    // loaded inputs. Stop these at N=160 to keep them diagnostic.
    let mut chemistry = rectangle && n <= 160 && !aligned && c == 0.375;
    let mut states = [State::new(n), State::new(n)];
    let mut ledgers = [Exchange::default(), Exchange::default()];
    let mut gross = [vec![[0.; 2]; n], vec![[0.; 2]; n]];
    let mut det = [[0.; 5]; 2];
    while now < stop {
        let edge = origin + tick as f64 * nominal;
        let mut end = edge.min(stop);
        if now < t {
            end = end.min(t);
        }
        if end == edge {
            tick += 1;
        }
        let dt = end - now;
        assert!(dt > 0.);
        let amount = rate * t.min(end) - sent;
        sent += amount;
        let inlet = amount / area;
        let stock = if mode == "upwind" {
            let f =
                wave.advance_observed(plane, dt, 0., true, &mut workspace, |_, _, s, w, _, _| {
                    assert_eq!(dt, s);
                    strips.copy_from_slice(w);
                });
            assert_eq!(f.entry + f.excess + f.capture + f.reinfiltration, 0.);
            wave.accept(amount, site.p.area);
            wave.mean().mobile_m * site.p.area
        } else {
            if mode == "exact" {
                let mut left = inlet;
                for i in 0..n {
                    let m = trial.h[i];
                    let out = rate * faces[i].seconds(now, end, t) / area;
                    assert!(out <= m && out >= 0., "{label} {i} {now} {out} {m}");
                    strips[i] = Strip {
                        out,
                        mobile: m,
                        spill: 0.,
                    };
                    trial.h[i] = (m - out) + left;
                    left = out;
                }
            } else if let Err((i, m, f)) =
                trial.advance(mode, site.alpha * dt / dx, inlet, &mut strips)
            {
                writeln!(errors, "{label},{now},{i},{m},{f}").unwrap();
                return;
            }
            trial.h.iter().sum::<f64>() * area
        };
        steps += 1;
        exported += strips[n - 1].out * area;
        let supplied = sent + opening * site.p.area;
        worst = worst.max((supplied - exported - stock).abs() / supplied.max(exported + stock));
        if REPORT {
            for i in 0..n {
                let section = i / (n / 20);
                let z = &mut zones[section];
                let w = strips[i];
                assert!(w.out >= 0. && w.mobile >= w.out);
                let q = w.out * area / dt;
                if q > threshold[i] {
                    let tau = site.stress(q, site.p.slopes[i]);
                    let a = area * (site.width / site.p.spacing) * dt;
                    z.exposure += a;
                    let increment = site.p.kr * (tau - site.p.critical) * a;
                    z.potential += increment;
                    if end <= 3. * t {
                        z.early_potential += increment;
                    }

                    z.peak = z.peak.max(tau);
                }
                if (i + 1) % (n / 20) != 0 {
                    continue;
                }
                if q > 0. {
                    if z.first == 0. {
                        z.first = end;
                        z.first_start = now;
                    }
                    z.wet += dt;
                }
                let face = &faces[i];
                let exact = rate * face.seconds(now, end, t);
                let error = (w.out * area - exact).abs();
                z.l1 += error;
                if end <= 3. * t {
                    z.pre += error;
                } else {
                    z.post += error;
                }
                let arrival = if !fan && face.b <= 2. * t && !aligned {
                    (1.5 * (i + 1) as f64 / c) * nominal
                } else {
                    face.front
                };
                if end <= arrival {
                    z.early += w.out * area;
                }
                if q > z.qmax {
                    z.peak_end = end;
                    z.qmax = q;
                }
                if q >= 0.5 * rate {
                    if z.rise == 0. {
                        z.rise = end;
                    }
                    z.fall = end;
                }
            }
        }
        if chemistry {
            for l in 0..2 {
                let step = Step {
                    start: now,
                    end,
                    dt,
                    rain_rate: 0.,
                    strips: &strips,
                    mixing: None,
                };
                let result = states[l].advance(
                    &site.p,
                    &step,
                    (2, 1),
                    (site.width, site.width),
                    &[],
                    &mut ledgers[l],
                    &mut gross[l],
                );
                let (b, _) = match result {
                    Ok(result) => result,
                    Err(e) => {
                        let i: usize = e
                            .split("at strip ")
                            .nth(1)
                            .unwrap()
                            .split(',')
                            .next()
                            .unwrap()
                            .parse()
                            .unwrap();
                        let q = strips[i - 1].out * area / dt / site.p.width * site.p.spacing;
                        writeln!(
                            transport,
                            "{label},{l},{i},{end},{q:e},{}",
                            e.split(" at strip ").next().unwrap()
                        )
                        .unwrap();
                        chemistry = false;
                        break;
                    }
                };
                add(&mut det[l], b.rill);
                if l == 1 && amount > 0. {
                    let mut load = Load::default();
                    load.insert(
                        (1, 1),
                        site.p
                            .particles
                            .map(|p| p.frac * amount * (0.6589020236634798 / 0.03596318587850541)),
                    );
                    states[l].mobile[0].mix(&load);
                    ledgers[l].accepted.mix(&load);
                }
            }
        }
        now = end;
    }
    assert!(worst <= 1e-7);
    if chemistry {
        for l in 0..2 {
            let incoming = ledgers[l].accepted.classes();
            let outlet = ledgers[l].exported.classes();
            let bed = states[l].deposits();
            let mobile = states[l].inventory().classes();
            for key in [(1, 1), (2, 1)] {
                let masses = |load: &Load| {
                    load.0
                        .iter()
                        .find(|(k, _)| *k == key)
                        .map_or([0.; 5], |(_, m)| *m)
                };
                let src = if key.0 == 1 { incoming } else { det[l] };
                let dep = masses(&ledgers[l].deposited);
                let export = masses(&ledgers[l].exported);
                let carried = masses(&states[l].inventory());
                for k in 0..5 {
                    let spent = dep[k] + export[k] + carried[k];
                    assert!((src[k] - spent).abs() <= 1e-7 * src[k].max(spent));
                }
            }
            if REPORT {
                for (i, z) in zones.iter_mut().enumerate() {
                    for cell in &gross[l][i * (n / 20)..(i + 1) * (n / 20)] {
                        z.gross[2 * l] += cell[0] * site.p.width;
                        z.gross[2 * l + 1] += cell[1] * site.p.width;
                    }
                }
            }
            for i in 0..=5 {
                let pick = |a: Classes| if i == 5 { total(a) } else { a[i] };
                let (a, b, d, e, m) = (
                    pick(incoming),
                    pick(det[l]),
                    pick(bed),
                    pick(outlet),
                    pick(mobile),
                );
                let err = a + b - d - e - m;
                assert!(err.abs() <= 1e-7 * (a + b).max(d + e).max(m));
                writeln!(fluxes, "{label},{l},{},{a},{b},{d},{e},{m},{err}", i + 1).unwrap();
            }
        }
    }
    if !REPORT {
        return;
    }
    for (i, z) in zones.iter().enumerate() {
        let scale = sent + opening * site.p.area;
        write!(
            records,
            "{label},{},{steps},{t},{stop},{nominal},{worst}",
            i + 1
        )
        .unwrap();
        for x in [
            z.exposure,
            z.potential,
            z.peak,
            z.l1 / scale,
            z.pre / scale,
            z.post / scale,
            z.early,
            z.qmax,
            z.rise,
            z.fall,
            z.first,
            z.wet,
            z.early_potential,
            z.first_start,
            z.peak_end,
            faces[(i + 1) * n / 20 - 1].front,
        ] {
            write!(records, ",{x}").unwrap();
        }
        if chemistry {
            for v in z.gross {
                write!(records, ",{v}").unwrap();
            }
        } else {
            write!(records, ",,,,").unwrap();
        }
        writeln!(records).unwrap();
    }
}

fn timed() {
    let mut file = output("component.csv", "id,n,rep,mode,elapsed_s");
    let mut classes = std::fs::read_to_string("../rescue/classes.csv").unwrap();
    classes.push('\n');
    for row in std::fs::read_to_string("inputs.csv")
        .unwrap()
        .lines()
        .skip(1)
    {
        let mut site = Site::read(row);
        for n in [20, 40, 80, 160] {
            for rep in 0..4 {
                let mut order = ["upwind", "muscl"];
                if rep % 2 == 0 {
                    order.reverse();
                }
                for mode in order {
                    let mut fluxes = Vec::new();
                    let mut errors = Vec::new();
                    let mut stopped = Vec::new();
                    let start = std::time::Instant::now();
                    experiment::<false>(
                        &mut site,
                        "pulse",
                        n,
                        0.375,
                        false,
                        mode,
                        &mut std::io::sink(),
                        &mut errors,
                        &mut fluxes,
                        &mut stopped,
                    );
                    let dt = start.elapsed().as_secs_f64();
                    assert!(errors.is_empty() && stopped.is_empty() && !fluxes.is_empty());
                    assert!(classes.contains(std::str::from_utf8(&fluxes).unwrap()));
                    writeln!(file, "{},{n},{rep},{mode},{dt}", site.id).unwrap();
                    file.flush().unwrap();
                }
            }
        }
    }
}

pub fn lab() {
    if std::env::args().nth(1).as_deref() == Some("timed") {
        timed();
        return;
    }

    if std::env::args().nth(1).as_deref() == Some("matrix") {
        matrix();
        return;
    }
    let mut records = output(
        "sections.csv",
        "id,forcing,n,c,aligned,mode,section,steps,T_s,end_s,dt_s,water_error,exposure_m2s,potential_kg,active_peak_Pa,L1,pre_meeting,post_meeting,early_m3,peak_m3_s,half_rise_end_s,half_fall_end_s,first_positive_end_s,wet_s,pre_potential_kg,first_start_s,peak_end_s,front_s,clear_det_kg,clear_dep_kg,loaded_det_kg,loaded_dep_kg",
    );
    let mut errors = output(
        "failures.csv",
        "id,forcing,n,c,aligned,mode,step_start_s,face,available_m,requested_m",
    );
    let mut fluxes = output(
        "classes.csv",
        "id,forcing,n,c,aligned,mode,loaded,class_or_6_total,in_kg,detached_kg,deposited_kg,out_kg,mobile_kg,residual_kg",
    );
    let mut transport = output(
        "transport_failures.csv",
        "id,forcing,n,c,aligned,mode,loaded,strip,end_s,rill_m3_s,reason",
    );
    let mut jobs = vec![];
    for row in std::fs::read_to_string("inputs.csv")
        .unwrap()
        .lines()
        .skip(1)
    {
        for kind in ["shock", "fan", "pulse"] {
            if Site::read(row).id != 1641 && kind != "pulse" {
                continue;
            }
            for n in [20, 40, 80, 160, 320, 640] {
                for c in [0.75, 0.375, 0.1875] {
                    let mut site = Site::read(row);
                    jobs.push(std::thread::spawn(move || {
                        let mut a = vec![];
                        let mut b = vec![];
                        let mut d = vec![];
                        let mut e = vec![];
                        for aligned in [false, true] {
                            if aligned && (kind != "pulse" || site.id != 1641) {
                                continue;
                            }
                            for mode in ["exact", "upwind", "muscl", "tvd"] {
                                experiment::<true>(
                                    &mut site, kind, n, c, aligned, mode, &mut a, &mut b, &mut d,
                                    &mut e,
                                );
                            }
                        }
                        [a, b, d, e]
                    }));
                }
            }
        }
    }
    for job in jobs {
        for (stream, bytes) in [&mut records, &mut errors, &mut fluxes, &mut transport]
            .into_iter()
            .zip(job.join().unwrap())
        {
            stream.write_all(&bytes).unwrap();
        }
    }
}
