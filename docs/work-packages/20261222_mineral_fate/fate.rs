// Receipts from one unmodified, single-panel water advance. No shadow
// inventory is visible to the hydraulic solver or its baseline load.
#[derive(Default)]
struct Actions {
    drain: f64,
    infiltrate: f64,
    refill: f64,
    cover: f64,
    export: f64,
    empty: bool,
    contacts: [(f64, f64, f64); 2],
    count: usize,
}
impl Actions {
    fn contact(&mut self, q: f64, dt: f64, m: f64) {
        // A zero-volume call simply deposits remaining suspension.
        if m > 0. && dt > 0. {
            self.contacts[self.count] = (q, dt, m);
            self.count += 1;
        }
    }
}
fn share(d: f64, available: f64) -> f64 {
    if d == 0. {
        0.
    } else {
        assert!(d > 0. && d <= available);
        d / available
    }
}
fn moved(stock: &mut Load, f: f64) -> Load {
    if f == 1. {
        std::mem::take(stock)
    } else if f == 0. {
        Load::default()
    } else {
        stock.withdraw([f; 5])
    }
}
fn mass(l: &Load) -> f64 {
    total(l.classes())
}
fn ratio(l: &Load, b: &Bench, depth: f64) -> f64 {
    if depth == 0. {
        assert!(l.0.is_empty());
        return 0.;
    }
    let v = l
        .classes()
        .into_iter()
        .zip(b.site.p.particles)
        .map(|(m, p)| m / (1000. * p.spg))
        .sum::<f64>();
    let r = v / (depth * b.area);
    assert!(r.is_finite() && r >= 0.);
    r
}
#[derive(Clone, Copy, Debug, PartialEq)]
enum Rule {
    Passive,
    Retain,
    Ponded,
    Rewet,
    Refill,
}
#[derive(Default)]
struct Pools {
    released: f64,
    suspension: Load,
    captured: Load,
    stranded: Load,
}
#[derive(Default)]
struct Channels {
    capture: Load,
    direct: Load,
    drain: Load,
    from_storage: Load,
    from_surface: Load,
}
impl Pools {
    fn advance(
        &mut self,
        b: &Bench,
        w: &StripState,
        dry: bool,
        input: &Load,
        rule: Rule,
        a: &mut Account,
        x: &mut Channels,
    ) -> Load {
        let log = &w.log;
        if rule != Rule::Passive {
            let drained = moved(&mut self.captured, log.drain);
            self.stranded.mix(&drained);
            x.drain.mix(&drained);
            let left = moved(&mut self.suspension, log.infiltrate);
            self.stranded.mix(&left);
            x.direct.mix(&left);
            self.capture(log.refill, x);
        }
        // Reuse the pinned reaction with exactly the depths and contacts
        // observed during the water pass. A dry opening after intake pays
        // its final deposit before receipt of upstream material.
        let mut temp = StripState {
            load: std::mem::take(&mut self.suspension),
            ..Default::default()
        };
        for &(q, dt, m) in &log.contacts[..log.count] {
            temp.mobile = Water([m, 0., 0.]);
            temp.react(b, q, dt, a);
        }
        self.suspension = temp.load;
        let out = moved(&mut self.suspension, log.export);
        if log.empty {
            a.exchange
                .deposited
                .mix(&std::mem::take(&mut self.suspension));
        }
        let wet = w.mobile.sum() > 0.;
        // Set aside only prior stocks. Newly covered ground is charged
        // before the release joins the new suspension at interval close.
        let mut returned = Load::default();
        if wet && (dry || (rule == Rule::Refill && log.empty)) {
            if matches!(rule, Rule::Ponded | Rule::Rewet | Rule::Refill) {
                returned = std::mem::take(&mut self.captured);
                x.from_storage.mix(&returned);
            }
            if matches!(rule, Rule::Rewet | Rule::Refill) {
                let left = std::mem::take(&mut self.stranded);
                x.from_surface.mix(&left);
                returned.mix(&left);
            }
        }
        self.suspension.mix(input);
        if rule != Rule::Passive {
            self.capture(log.cover, x);
        }
        if !wet {
            a.exchange
                .deposited
                .mix(&std::mem::take(&mut self.suspension));
        }
        self.released = mass(&returned);
        self.suspension.mix(&returned);
        assert!(w.held.sum() > 0. || self.captured.0.is_empty());
        out
    }
    fn capture(&mut self, f: f64, x: &mut Channels) {
        if f > 0. {
            let m = moved(&mut self.suspension, f);
            self.captured.mix(&m);
            x.capture.mix(&m);
        }
    }
}

type Report = BufWriter<std::fs::File>;
struct Case {
    rule: Rule,
    strip: usize,
    cells: Vec<Pools>,
    book: Account,
    flux: Channels,
    incoming: Load,
    peak: f64,
    witness: String,
    peak_held: f64,
    worst_kg: f64,
    exit: f64,
    dense: f64,
    dense_water: f64,
    first: f64,
    last: f64,
    times: Vec<(f64, [f64; 6])>,
    water: f64,
}
impl Case {
    fn new(rule: Rule, strip: usize, n: usize) -> Self {
        Self {
            rule,
            strip,
            cells: (0..n).map(|_| Pools::default()).collect(),
            book: Account::default(),
            flux: Channels::default(),
            incoming: Load::default(),
            peak: 0.,
            witness: String::from("0,-1,0,0,0,0,0,0,0"),
            peak_held: 0.,
            worst_kg: 0.,
            exit: 0.,
            dense: 0.,
            dense_water: 0.,
            first: -1.,
            last: -1.,
            times: Vec::new(),
            water: 0.,
        }
    }
    fn visit(
        &mut self,
        i: usize,
        b: &Bench,
        w: &StripState,
        pass: &Parcel,
        dry: bool,
        t: f64,
        phase: &str,
        trace: &mut Report,
    ) {
        let local = self.strip != 0;
        let n = self.cells.len();
        let cell = &mut self.cells[i];
        let a = &mut self.book;
        let input = &self.incoming;
        if i == 0 || local {
            a.exchange.accepted.mix(input);
        }
        let save = local && (!dry || w.mobile.sum() > 0. || !input.0.is_empty());
        let before = save.then(|| {
            [
                mass(&cell.suspension),
                mass(&cell.captured),
                mass(&cell.stranded),
                total(a.det),
                mass(&a.exchange.deposited),
                mass(&self.flux.from_storage) + mass(&self.flux.from_surface),
            ]
        });
        let out = cell.advance(b, w, dry, input, self.rule, a, &mut self.flux);
        if self.rule == Rule::Passive || (b.room == 0. && b.plane.depression == 0.) {
            assert_eq!(out, pass.load);
            assert_eq!(cell.suspension, w.load);
        }
        let sr = ratio(&cell.suspension, b, w.mobile.sum());
        if sr > self.peak {
            self.peak = sr;
            self.witness = format!(
                "{},{t},{},{},{},{},{},{},{sr}",
                i + 1,
                u8::from(dry),
                u8::from(w.log.empty),
                w.mobile.sum() * b.area,
                mass(input),
                cell.released,
                mass(&cell.suspension)
            );
        }
        self.peak_held = self.peak_held.max(ratio(&cell.captured, b, w.held.sum()));
        if sr > 1. {
            self.worst_kg = self.worst_kg.max(mass(&cell.suspension));
        }
        if local || i + 1 == n {
            let depth = pass.water.sum();
            let er = ratio(&out, b, depth);
            self.water += depth * b.area;
            self.exit = self.exit.max(er);
            if er > 1. {
                self.dense += mass(&out);
                self.dense_water += depth * b.area;
            }
            if !out.0.is_empty() {
                if self.first < 0. {
                    self.first = t;
                }
                self.last = t;
                self.times.push((
                    t,
                    [
                        mass(&out),
                        total(part(&out, 0)),
                        total(part(&out, 1)),
                        total(part(&out, 2)),
                        0.,
                        0.,
                    ],
                ));
            }
            a.exchange.exported.mix(&out);
            if let Some([m, h, s, d, p, r]) = before {
                let det = total(a.det) - d;
                let dep = mass(&a.exchange.deposited) - p;
                let rel = mass(&self.flux.from_storage) + mass(&self.flux.from_surface) - r;
                writeln!(trace,"{phase},{},{:?},{t},{m},{h},{s},{},{det},{dep},{rel},{},{},{},{},{sr},{er},{},{}",i+1,self.rule,mass(input),mass(&out),mass(&cell.suspension),mass(&cell.captured),mass(&cell.stranded),w.mobile.sum()*b.area,depth*b.area).unwrap();
            }
        }
        self.incoming = out;
    }
    fn report(&self, base: &str, t: f64, phase: &str, end: bool, files: &mut Records) {
        let mut stock = Pools::default();
        for p in &self.cells {
            stock.suspension.mix(&p.suspension);
            stock.captured.mix(&p.captured);
            stock.stranded.mix(&p.stranded);
        }
        let a = &self.book;
        let e = &a.exchange;
        let x = &self.flux;
        let key = format!("{base},{},{:?},{phase},{t}", self.strip, self.rule);
        writeln!(
            files.history,
            "{key},{},{},{},{},{},{},{},{},{},{}",
            self.water,
            mass(&e.accepted),
            total(a.det),
            mass(&e.deposited),
            mass(&e.exported),
            mass(&stock.suspension),
            mass(&stock.captured),
            mass(&stock.stranded),
            mass(&x.from_storage),
            mass(&x.from_surface)
        )
        .unwrap();
        if !end {
            return;
        }
        writeln!(files.peaks, "{key},{}", self.witness).unwrap();
        let mut error = 0_f64;
        for j in 0..3 {
            let get = |l: &Load| part(l, j);
            let det = if j == 2 { a.det } else { [0.; 5] };
            let loads = [
                get(&e.accepted),
                det,
                get(&e.deposited),
                get(&e.exported),
                get(&stock.suspension),
                get(&stock.captured),
                get(&stock.stranded),
                get(&x.capture),
                get(&x.direct),
                get(&x.drain),
                get(&x.from_storage),
                get(&x.from_surface),
            ];
            for k in 0..5 {
                let row = loads.map(|m| m[k]);
                assert!(row.iter().all(|v| v.is_finite() && *v >= 0.));
                let [input, det, dep, out, m, h, s, cap, direct, drain, rh, rs] = row;
                for (lhs, rhs) in [
                    (input + det, dep + out + m + h + s),
                    (cap, h + drain + rh),
                    (direct + drain, s + rs),
                ] {
                    error = error.max(relative(lhs, rhs));
                }
                writeln!(files.classes,"{key},{},{},{input},{det},{dep},{out},{m},{h},{s},{cap},{direct},{drain},{rh},{rs}",j+1,k+1).unwrap();
            }
        }
        assert!(error <= 1e-7, "{key} {error}");
        let [_, p01, p50, p99, _] = pulse_times(&self.times, 0);
        writeln!(files.events,"{key},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{p01},{p50},{p99},{},{error},{},{}",self.water,mass(&e.accepted),total(a.det),mass(&e.deposited),mass(&e.exported),mass(&stock.suspension),mass(&stock.captured),mass(&stock.stranded),mass(&x.capture),mass(&x.direct),mass(&x.drain),mass(&x.from_storage),mass(&x.from_surface),self.peak,self.exit,self.dense,self.dense_water,self.first,self.last,self.peak_held,self.worst_kg).unwrap();
    }
}
struct Records {
    peaks: Report,
    history: Report,
    classes: Report,
    events: Report,
    trace: Report,
    series: Report,
}
struct FateTrial {
    base: String,
    cases: Vec<Case>,
    files: Records,
}
impl FateTrial {
    fn new(args: &[String], n: usize) -> Self {
        let mut cases = Vec::new();
        let isolated = args[8] == "local";
        for &strip in if isolated { &[201, 256][..] } else { &[0][..] } {
            for rule in [
                Rule::Passive,
                Rule::Retain,
                Rule::Ponded,
                Rule::Rewet,
                Rule::Refill,
            ] {
                cases.push(Case::new(rule, strip, n));
            }
        }
        let base = format!("{},{}", args[1..6].join(","), args[7]);
        let key = "id,loss,sequence,n,c,erosion,strip,rule,phase,end_s";
        let stocks = "input_kg,det_kg,dep_kg,out_kg,mobile_kg,held_kg,stranded_kg";
        let flow = "capture_kg,direct_kg,drain_kg,release_held_kg,release_stranded_kg";
        let files = Records {
            peaks: output(
                "peaks.csv",
                &format!(
                    "{key},peak_strip,peak_s,dry,empty,water_m3,in_kg,release_kg,stock_kg,ratio"
                ),
            ),
            series: output(
                "series.csv",
                "time,paired export and deposition in rule order",
            ),
            history: output(
                "history.csv",
                &format!("{key},water_m3,{stocks},release_held_kg,release_stranded_kg"),
            ),
            classes: output(
                "balance.csv",
                &format!("{key},origin,class,{stocks},{flow}"),
            ),
            events: output(
                "results.csv",
                &format!(
                    "{key},water_m3,{stocks},{flow},peak_ratio,peak_exit,dense_kg,dense_m3,first_s,p01_s,p50_s,p99_s,last_s,error,peak_held,worst_kg"
                ),
            ),
            trace: output(
                "local.csv",
                "phase,strip,rule,end_s,opening_kg,opening_held_kg,opening_stranded_kg,in_kg,det_kg,dep_kg,release_kg,out_kg,mobile_kg,held_kg,stranded_kg,stock_ratio,exit_ratio,mobile_m3,out_m3",
            ),
        };
        Self { base, cases, files }
    }
    fn begin(&mut self, load: &Load) {
        for c in &mut self.cases {
            if c.strip == 0 {
                c.incoming = load.clone();
            }
        }
    }
    fn incoming(&mut self, i: usize, l: &Load) {
        if self.cases[0].strip != 0 {
            for c in &mut self.cases {
                if c.strip == i + 1 {
                    c.incoming = l.clone();
                }
            }
        }
    }
    fn visit(
        &mut self,
        i: usize,
        b: &Bench,
        w: &StripState,
        pass: &Parcel,
        dry: bool,
        t: f64,
        phase: &str,
    ) {
        for c in &mut self.cases {
            if c.strip == 0 || c.strip == i + 1 {
                c.visit(i, b, w, pass, dry, t, phase, &mut self.files.trace);
            }
        }
    }
    fn record(&mut self, t: f64) {
        let f = &mut self.files.series;
        write!(f, "{t}").unwrap();
        for c in &self.cases {
            let a = &c.book.exchange;
            write!(f, ",{},{}", mass(&a.exported), mass(&a.deposited)).unwrap();
        }
        writeln!(f).unwrap();
    }
    fn sample(&mut self, t: f64, phase: &str, end: bool) {
        for c in &self.cases {
            c.report(&self.base, t, phase, end, &mut self.files);
        }
    }
}

// Manufactured material balance. These receipts contain no contact or
// detachment. Binary fractions make the expected class stocks exact.
fn partition_control(b: &Bench) {
    let mut input = Load::default();
    input.insert((1, 1), [1., 2., 4., 8., 16.]);
    input.insert((2, 1), [2., 1., 8., 4., 32.]);
    let scaled = |f: f64| {
        let mut load = input.clone();
        moved(&mut load, f)
    };
    for rule in [Rule::Retain, Rule::Ponded, Rule::Rewet, Rule::Refill] {
        let mut p = Pools {
            suspension: input.clone(),
            ..Default::default()
        };
        let mut a = Account::default();
        let mut x = Channels::default();
        let mut w = StripState::default();
        // Half goes straight to the surface, half of the remainder goes
        // to storage, and half the remaining mobile stock leaves.
        w.log.infiltrate = 0.5;
        w.log.refill = 0.5;
        w.log.export = 0.5;
        w.held.0[0] = 0.25;
        w.mobile.0[0] = 0.125;
        assert_eq!(
            p.advance(b, &w, false, &Load::default(), rule, &mut a, &mut x),
            scaled(0.125)
        );
        assert_eq!(p.suspension, scaled(0.125));
        assert_eq!(p.stranded, scaled(0.5));
        assert_eq!(p.captured, scaled(0.25));
        // Drain half the held water. The rest of the mobile stock strands.
        w.mobile = Water::default();
        w.held.0[0] = 0.125;
        w.log = Actions {
            empty: true,
            drain: 0.5,
            infiltrate: 1.,
            ..Default::default()
        };
        p.advance(b, &w, false, &Load::default(), rule, &mut a, &mut x);
        assert_eq!(p.captured, scaled(0.125));
        assert_eq!(p.stranded, scaled(0.75));
        // A fresh submerged area captures half the NEW inflow. The prior
        // stocks alone are released and cannot leave on this step.
        w.mobile.0[0] = 0.5;
        w.held.0[0] += 0.5;
        w.log = Actions {
            empty: true,
            cover: 0.5,
            ..Default::default()
        };
        assert_eq!(
            p.advance(b, &w, true, &input, rule, &mut a, &mut x),
            Load::default()
        );
        let released = match rule {
            Rule::Retain => 0.,
            Rule::Ponded => 0.125,
            _ => 0.875,
        };
        assert_eq!(p.suspension, scaled(0.5 + released));
        assert_eq!(
            p.captured,
            scaled(if rule == Rule::Retain { 0.625 } else { 0.5 })
        );
        // One complete withdrawal can carry the released material once.
        w.mobile = Water::default();
        w.log = Actions {
            empty: true,
            export: 1.,
            ..Default::default()
        };
        assert_eq!(
            p.advance(b, &w, false, &Load::default(), rule, &mut a, &mut x),
            scaled(0.5 + released)
        );
        assert_eq!(p.suspension, Load::default());
    }
}
