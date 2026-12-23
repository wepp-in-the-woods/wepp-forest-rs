// Included inside the archived W06 laboratory module. Each local reaction
// uses the opening volume. The parent face withdraws stock only once.
const DONOR: Source = (1, 1);
const LOCAL: Source = (2, 1);
struct Curve<'a> {
    face: &'a Face,
    start: f64,
    end: f64,
    pulse: f64,
    mean: f64,
    slope: f64,
    exact: bool,
}
impl Curve<'_> {
    fn start_wet(&self) -> f64 {
        if self.exact {
            self.start.max(self.face.front)
        } else {
            self.start
        }
    }
    fn q(&self, t: f64) -> f64 {
        if self.exact {
            let ratio = self.face.b / (t - self.pulse).max(self.face.b);
            let weight = self.face.seconds(self.start, self.end, self.pulse);
            self.mean * ((self.end - self.start) / weight) * ratio.powi(3)
        } else {
            self.mean + self.slope * (t - (self.start + self.end) / 2.)
        }
    }
    fn interval(&self, a: f64, b: f64) -> f64 {
        if a == self.start && b == self.end {
            return self.mean;
        }
        if self.exact {
            let weight = self.face.seconds(self.start, self.end, self.pulse);
            let fraction = self.face.seconds(a, b, self.pulse) / weight;
            self.mean * (fraction * ((self.end - self.start) / (b - a)))
        } else {
            self.q((a + b) / 2.)
        }
    }
}
#[derive(Default, Clone, Copy)]
struct Zone {
    potential: f64,
    exposure: f64,
    det: f64,
    bed: f64,
    front_bed: f64,
    front_det: f64,
    open: f64,
    overload: f64,
    entered: f64,
    exported: f64,
    mobile: f64,
    cuts: usize,
    critical: usize,
    wet: usize,
    residual: f64,
}
fn crossing(mut a: f64, mut b: f64, predicate: impl Fn(f64) -> bool) -> Option<f64> {
    let sign = predicate(a);
    if sign == predicate(b) {
        return None;
    }
    while a.next_up() < b {
        let m = a + (b - a) / 2.;
        if predicate(m) == sign {
            a = m;
        } else {
            b = m;
        }
    }
    Some(b)
}
struct Reaction<'a> {
    site: &'a Site,
    grade: f64,
    area: f64,
    water: Strip,
    zone: &'a mut Zone,
    stock: &'a mut Load,
    exchange: &'a mut Exchange,
    added: &'a mut Classes,
    settled: &'a mut Classes,
    front: bool,
    age: &'a mut [f64; 2],
}
impl Reaction<'_> {
    fn limit(&self, q: f64) -> f64 {
        if q <= 0. {
            return 0.;
        }
        let p = &self.site.p;
        let (tc, _) =
            erosion_yalin_with_class_shares(self.site.stress(q, self.grade), &p.particles, p.sand)
                .unwrap();
        tc * p.width * (self.site.width / p.spacing) / q * (self.area * self.water.mobile)
    }
    fn apply(&mut self, q: f64, dt: f64) {
        let mut budget = Budget::default();
        let mut gross = [0.; 2];
        let p = &self.site.p;
        let volume = self.area * self.water.mobile;
        let before = total(self.stock.classes());
        let result = p
            .cell(
                Contact {
                    area: self.area,
                    slope: self.grade,
                    q,
                    dt,
                    rain_rate: 0.,
                    water: Strip {
                        out: 0.,
                        ..self.water
                    },
                    volume,
                },
                self.site.width,
                self.stock,
                LOCAL,
                &mut budget,
                self.exchange,
                &mut gross,
            )
            .unwrap();
        assert!(result.0.is_empty());
        let z = &mut self.zone;
        let det = total(budget.rill);
        let bed = total(budget.deposited);
        self.age[0] += det;
        self.age[1] += bed;
        if self.front {
            z.front_bed += bed;
            z.front_det += det;
        }
        if budget.shear > p.critical {
            let exposure = self.area * (self.site.width / p.spacing) * dt;
            z.exposure += exposure;
            z.potential += p.kr * (budget.shear - p.critical) * exposure;
        }
        if q > 0. {
            z.open += dt;
            if before > budget.capacity / q * volume {
                z.overload += dt;
            }
        }
        z.det += det;
        z.bed += bed;
        add(self.added, budget.rill);
        add(self.settled, budget.deposited);
    }
    fn integrate(&mut self, f: &Curve, method: &str, panels: usize, threshold: f64) {
        if f.mean == 0. || method == "parent" {
            self.apply(f.mean, f.end - f.start);
            return;
        }
        let wet = f.start_wet();
        assert!(wet < f.end);
        if wet > f.start {
            self.zone.wet += 1;
        }
        if method == "wet" {
            self.apply(f.mean * ((f.end - f.start) / (f.end - wet)), f.end - wet);
            return;
        }
        if (!f.exact && f.slope == 0.) || (f.exact && f.end <= f.face.b + f.pulse) {
            self.apply(f.interval(wet, f.end), f.end - wet);
            return;
        }
        let mut cuts = [wet, f.end, f.end, f.end];
        if f.exact {
            cuts[1] = (f.pulse + f.face.b).clamp(wet, f.end);
        }
        if let Some(t) = crossing(wet, f.end, |t| f.q(t) > threshold) {
            cuts[2] = t;
            self.zone.critical += 1;
        }
        cuts.sort_by(f64::total_cmp);
        let mut flux = 0.;
        for pair in cuts.windows(2) {
            let (a, b) = (pair[0], pair[1]);
            if a >= b {
                continue;
            }
            let mut left = a;
            for sub in 1..=panels {
                let right = if sub == panels {
                    b
                } else {
                    a + (b - a) * (sub as f64 / panels as f64)
                };
                if right <= left {
                    continue;
                }
                let mass = total(self.stock.classes());
                if method == "capacity"
                    && mass > 0.
                    && let Some(t) = crossing(left, right, |t| self.limit(f.q(t)) < mass)
                    && t < right
                {
                    self.zone.cuts += 1;
                    let q = f.interval(left, t);
                    flux += q * (t - left);
                    self.apply(q, t - left);
                    left = t;
                }
                let q = f.interval(left, right);
                flux += q * (right - left);
                self.apply(q, right - left);
                left = right;
            }
        }
        let parent = f.mean * (f.end - f.start);
        // Reintegrate normalized reaction rates independently. The
        // accepted carrier always uses the original parent amount.
        self.zone.residual += (parent - flux).abs();
    }
}

struct Clock {
    area: f64,
    dx: f64,
    rate: f64,
    duration: f64,
    nominal: f64,
    stop: f64,
    fronts: Vec<Face>,
}
impl Clock {
    fn new(s: &Site, n: usize, c: f64) -> Self {
        let short = 29.30675417834724 / 8.;
        let rate = match s.id {
            1641 => 0.03596318587850541 / short,
            925 => 0.03005799226877129,
            _ => unreachable!(),
        };
        let speed = (s.alpha.powi(2) * rate / (s.p.area / s.length)).cbrt();
        let duration = if s.id == 1641 {
            short
        } else {
            s.length / speed
        };
        let stop = if s.id == 1641 {
            600.
        } else {
            4. * duration + 60.
        };
        let dx = s.length / n as f64;
        Self {
            area: s.p.area / n as f64,
            dx,
            rate,
            duration,
            nominal: c * dx / (1.5 * speed),
            stop,
            fronts: (1..=n)
                .map(|j| Face::new(j as f64 * dx, speed, duration))
                .collect(),
        }
    }
}
struct Frame {
    start: f64,
    end: f64,
    amount: f64,
    strips: Vec<Strip>,
}
impl Frame {
    fn q(&self, i: usize, area: f64) -> f64 {
        self.strips[i].out * area / (self.end - self.start)
    }
}
fn run(
    row: &str,
    n: usize,
    c: f64,
    route: &str,
    method: &str,
    panels: usize,
    phase: &str,
) -> [Vec<u8>; 4] {
    let site = Site::read(row);
    let mut clock = Clock::new(&site, n, c);
    let mut observations = vec![];
    let shift = phase.parse::<f64>().unwrap_or(0.);
    if phase != "raw" {
        for (i, face) in clock.fronts.iter_mut().enumerate() {
            if face.b <= 2. * clock.duration {
                let t = (1.5 * (i + 1) as f64 / c) * clock.nominal;
                face.front = match phase {
                    "earlier" => t.next_down(),
                    "later" => t.next_up(),
                    _ => t,
                };
            }
        }
    }
    let area = clock.area;
    let mut trial = Trial::new(n, 0.);
    let (mut now, mut sent, mut tick, mut out, mut water_error) = (0., 0., 1, 0., 0_f64);
    if shift > 0. {
        tick = 0;
    }
    let exact = route == "exact";
    let mut read = || -> Option<Frame> {
        if now >= clock.stop {
            return None;
        }
        let edge = (tick as f64 + shift) * clock.nominal;
        let mut end = edge.min(clock.stop);
        if now < clock.duration {
            end = end.min(clock.duration);
        }
        if edge == end {
            tick += 1;
        }
        let amount = clock.rate * clock.duration.min(end) - sent;
        sent += amount;
        let mut strips = vec![Strip::default(); n];
        if exact {
            let mut left = amount / area;
            for (i, s) in strips.iter_mut().enumerate() {
                s.mobile = trial.h[i];
                s.out = clock.rate * clock.fronts[i].seconds(now, end, clock.duration) / area;
                assert!(s.out >= 0. && s.mobile >= s.out);
                trial.h[i] = (s.mobile - s.out) + left;
                left = s.out;
            }
        } else {
            trial
                .advance(
                    "muscl",
                    site.alpha * (end - now) / clock.dx,
                    amount / area,
                    &mut strips,
                )
                .unwrap();
        }
        out += strips[n - 1].out * area;
        let stock = trial.h.iter().sum::<f64>() * area;
        water_error = water_error.max((sent - out - stock).abs() / sent);
        let start = now;
        now = end;
        Some(Frame {
            start,
            end,
            amount,
            strips,
        })
    };
    let grades: Vec<_> = (0..n)
        .map(|i| site.slope((i as f64 + 0.5) / n as f64))
        .collect();
    let roots: Vec<_> = grades
        .iter()
        .map(|&s| {
            crossing(0., 2. * clock.rate, |q| site.stress(q, s) > site.p.critical)
                .unwrap_or(f64::INFINITY)
        })
        .collect();
    let mut cells = [vec![Load::default(); n], vec![Load::default(); n]];
    let mut exchange = [Exchange::default(), Exchange::default()];
    let mut settled = [[0.; 5]; 2];
    let mut ages = [[[0.; 2]; 4]; 2];
    let mut generated = [[0.; 5]; 2];
    let mut zones = [[Zone::default(); 20]; 2];
    let mut prior: Option<Frame> = None;
    let mut current = read();
    let mut wet = vec![false; n];
    while let Some(f) = current {
        let next = read();
        let dt = f.end - f.start;
        let mut additions = [[0.; 5]; 2];
        let mut bed = [[0.; 5]; 2];
        let mut moves = [Load::default(), Load::default()];
        for i in 0..n {
            let water = f.strips[i];
            let first = water.out > 0. && !wet[i];
            wet[i] |= first;
            let mean = f.q(i, area);
            let mut slope = 0.;
            if !exact
                && mean > 0.
                && let (Some(a), Some(b)) = (&prior, &next)
            {
                let l = (mean - a.q(i, area)) / (0.5 * (f.end - a.start));
                let r = (b.q(i, area) - mean) / (0.5 * (b.end - f.start));
                if l * r > 0. {
                    slope = l.signum() * l.abs().min(r.abs()).min(2. * mean / dt);
                }
            }
            let curve = Curve {
                face: &clock.fronts[i],
                start: f.start,
                end: f.end,
                pulse: clock.duration,
                mean,
                slope,
                exact,
            };
            // Tag only, never use analytical timing to drive the routed case.
            let arrival = if curve.face.b <= 2. * clock.duration {
                (1.5 * (i + 1) as f64 / c) * clock.nominal
            } else {
                curve.face.front
            };
            let age = if f.end <= arrival {
                0
            } else if f.start < arrival {
                1
            } else if f.end <= clock.duration + curve.face.b {
                2
            } else {
                3
            };
            for load in 0..2 {
                let zone = &mut zones[load][i / (n / 20)];
                let stock = &mut cells[load][i];
                if i % (n / 20) == 0 {
                    zone.entered += total(moves[load].classes());
                }
                if water.out != 0. || !stock.0.is_empty() {
                    let mut reaction = Reaction {
                        site: &site,
                        grade: grades[i],
                        area,
                        water,
                        zone,
                        stock,
                        exchange: &mut exchange[load],
                        added: &mut additions[load],
                        settled: &mut bed[load],
                        front: first,
                        age: &mut ages[load][age],
                    };
                    if first
                        && load == 1
                        && route == "exact"
                        && matches!(method, "parent" | "wet")
                        && c == 0.375
                        && n <= 160
                    {
                        let fraction = (curve.end - curve.start_wet()) / dt;
                        let qwet = mean / fraction;
                        let mass = total(reaction.stock.classes());
                        let cap = reaction.limit(mean);
                        let wetcap = reaction.limit(qwet);
                        let before = reaction.zone.bed;
                        reaction.integrate(&curve, method, panels, roots[i]);
                        writeln!(observations,"{phase},{n},{method},{},{},{},{},{fraction},{mean},{qwet},{mass},{cap},{wetcap},{}",i+1,curve.face.front,f.start,f.end,reaction.zone.bed-before).unwrap();
                    } else {
                        reaction.integrate(&curve, method, panels, roots[i]);
                    }
                }
                let leaving = if water.out > 0. {
                    stock.withdraw([water.out / water.mobile; 5])
                } else {
                    Load::default()
                };
                stock.mix(&moves[load]);
                moves[load] = leaving;
                if (i + 1) % (n / 20) == 0 {
                    zone.exported += total(moves[load].classes());
                }
            }
        }
        for l in 0..2 {
            add(&mut generated[l], additions[l]);
            add(&mut settled[l], bed[l]);
            exchange[l].exported.mix(&moves[l]);
        }
        if f.amount > 0. {
            let mut inlet = Load::default();
            inlet.insert(
                DONOR,
                site.p
                    .particles
                    .map(|p| p.frac * f.amount * (0.6589020236634798 / 0.03596318587850541)),
            );
            cells[1][0].mix(&inlet);
            exchange[1].accepted.mix(&inlet);
            zones[1][0].entered += total(inlet.classes());
        }
        prior = Some(f);
        current = next;
    }
    assert!(water_error <= 1e-7);
    let mut totals = vec![];
    let mut profiles = vec![];
    let mut minerals = vec![];
    for l in 0..2 {
        let label = format!("{},{n},{c},{route},{method},{panels},{l}", site.id);
        let mut mobile = Load::default();
        for (i, stock) in cells[l].iter().enumerate() {
            mobile.mix(stock);
            zones[l][i / (n / 20)].mobile += total(stock.classes());
        }
        let ledger = &exchange[l];
        let mut worst = 0_f64;
        for key in [DONOR, LOCAL, (0, 0)] {
            let by = |load: &Load| {
                if key.0 == 0 {
                    load.classes()
                } else {
                    load.0
                        .iter()
                        .find(|(k, _)| *k == key)
                        .map_or([0.; 5], |(_, v)| *v)
                }
            };
            let input = by(&ledger.accepted);
            let det = if key == DONOR { [0.; 5] } else { generated[l] };
            let dep = if key.0 == 0 {
                settled[l]
            } else {
                by(&ledger.deposited)
            };
            let export = by(&ledger.exported);
            let remaining = by(&mobile);
            for k in 0..6 {
                let pick = |x: Classes| if k == 5 { total(x) } else { x[k] };
                let (a, b, d, e, m) = (
                    pick(input),
                    pick(det),
                    pick(dep),
                    pick(export),
                    pick(remaining),
                );
                assert!([a, b, d, e, m].iter().all(|x| x.is_finite() && *x >= 0.));
                let residual = a + b - d - e - m;
                assert!(residual.abs() <= 1e-7 * (a + b).max(d + e + m));
                if a + b > 0. {
                    worst = worst.max(residual.abs() / (a + b));
                }
                writeln!(
                    minerals,
                    "{label},{},{},{a},{b},{d},{e},{m},{residual}",
                    key.0,
                    k + 1
                )
                .unwrap();
            }
        }
        for (j, z) in zones[l].iter().enumerate() {
            let err = z.entered + z.det - z.bed - z.exported - z.mobile;
            assert!(
                err.abs() <= 1e-7 * (z.entered + z.det).max(z.bed + z.exported + z.mobile),
                "{label} {j} {err}"
            );
            writeln!(
                profiles,
                "{label},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                j + 1,
                z.entered,
                z.det,
                z.bed,
                z.exported,
                z.mobile,
                z.exposure,
                z.potential,
                z.front_det,
                z.front_bed,
                z.open,
                z.overload,
                z.wet,
                z.critical,
                z.cuts,
                z.residual,
                err
            )
            .unwrap();
        }
        let sum = |g: fn(&Zone) -> f64| zones[l].iter().map(g).sum::<f64>();
        let shape_error = sum(|z| z.residual) / (sent * n as f64);
        assert!(shape_error <= 1e-7);
        writeln!(
            totals,
            "{label},{},{},{},{},{},{},{},{},{},{},{},{},{water_error},{shape_error},{worst}",
            total(ledger.accepted.classes()),
            total(generated[l]),
            total(settled[l]),
            total(ledger.exported.classes()),
            total(mobile.classes()),
            sum(|z| z.exposure),
            sum(|z| z.potential),
            sum(|z| z.front_det),
            sum(|z| z.front_bed),
            sum(|z| z.wet as f64),
            sum(|z| z.critical as f64),
            sum(|z| z.cuts as f64)
        )
        .unwrap();
    }
    if method == "capacity" {
        for (l, bins) in ages.iter().enumerate() {
            for (i, [det, bed]) in bins.iter().enumerate() {
                writeln!(observations, "{},{n},{route},{l},{i},{det},{bed}", site.id).unwrap();
            }
        }
    }
    [totals, profiles, minerals, observations]
}

pub fn contacts() {
    let args: Vec<_> = std::env::args().collect();
    let idx = &args[1];
    let route = &args[2];
    let inputs = std::fs::read_to_string("inputs.csv").unwrap();
    let row = inputs
        .lines()
        .find(|r| r.split(',').next() == Some(idx))
        .unwrap()
        .to_string();
    if route == "age" {
        let mut f = output("age.csv", "id,n,route,loaded,age,det_kg,dep_kg");
        let mut jobs = vec![];
        for n in [40, 80, 160, 320, 640] {
            for route in ["exact", "muscl"] {
                let row = row.clone();
                jobs.push(std::thread::spawn(move || {
                    run(&row, n, 0.375, route, "capacity", 1, "raw")
                }));
            }
        }
        for j in jobs {
            let [_, _, _, ages] = j.join().unwrap();
            f.write_all(&ages).unwrap();
            f.flush().unwrap();
        }
        return;
    }
    let keys = "id,n,c,route,method,panels,loaded";
    let mut a = output(
        "events.csv",
        &format!(
            "{keys},input_kg,det_kg,dep_kg,export_kg,mobile_kg,exposure_m2s,potential_kg,first_det_kg,first_dep_kg,wet_cuts,shear_cuts,capacity_cuts,water_error,integral_error,max_source_error"
        ),
    );
    let mut b = output(
        "sections.csv",
        &format!(
            "{keys},section,input_kg,det_kg,dep_kg,export_kg,mobile_kg,exposure_m2s,potential_kg,first_det_kg,first_dep_kg,wet_strip_s,overloaded_strip_s,wet_cuts,shear_cuts,capacity_cuts,integral_diff_m3,residual_kg"
        ),
    );
    let mut d = output(
        "minerals.csv",
        &format!("{keys},origin,class,input_kg,det_kg,dep_kg,export_kg,mobile_kg,residual_kg"),
    );
    if route == "phase" {
        let mut values = output(
            "phase.csv",
            &format!(
                "phase,{keys},input_kg,det_kg,dep_kg,export_kg,mobile_kg,exposure_m2s,potential_kg,first_det_kg,first_dep_kg,wet_cuts,shear_cuts,capacity_cuts,water_error,integral_error,max_source_error"
            ),
        );
        let mut onset = output(
            "onset.csv",
            "phase,n,method,strip,front_s,start_s,end_s,wet_fraction,q_mean,q_wet,stock_kg,capacity_mean_kg,capacity_wet_kg,deposited_kg",
        );
        let mut trials = vec![];
        for n in [40, 80, 160] {
            for phase in [
                "raw", "earlier", "0", "later", "0.125", "0.25", "0.375", "0.5", "0.625", "0.75",
                "0.875",
            ] {
                for method in ["parent", "wet"] {
                    let row = row.clone();
                    trials.push(std::thread::spawn(move || {
                        (phase, run(&row, n, 0.375, "exact", method, 1, phase))
                    }));
                }
            }
        }
        for job in trials {
            let (phase, [v, _, _, trace]) = job.join().unwrap();
            for line in std::str::from_utf8(&v).unwrap().lines() {
                writeln!(values, "{phase},{line}").unwrap();
            }
            onset.write_all(&trace).unwrap();
        }
        return;
    }
    let mut jobs = vec![];
    for n in [20, 40, 80, 160, 320, 640] {
        for c in [0.375, 0.75, 0.1875] {
            if c != 0.375 && ![40, 80, 160].contains(&n) {
                continue;
            }
            for (method, panels) in [
                ("parent", 1),
                ("wet", 1),
                ("shear", 1),
                ("capacity", 1),
                ("capacity", 2),
                ("capacity", 4),
                ("capacity", 8),
            ] {
                if route == "muscl" && method == "wet" {
                    continue;
                }
                if panels > 1 && (n > 160 || c != 0.375) {
                    continue;
                }
                if n == 640 && method != "parent" && method != "capacity" {
                    continue;
                }
                let (row, route) = (row.clone(), route.clone());
                jobs.push(std::thread::spawn(move || {
                    run(&row, n, c, &route, method, panels, "raw")
                }));
            }
        }
    }
    for job in jobs {
        for (file, v) in [&mut a, &mut b, &mut d]
            .into_iter()
            .zip(job.join().unwrap())
        {
            file.write_all(&v).unwrap();
            file.flush().unwrap();
        }
    }
}
