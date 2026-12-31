// Isolated first-hour D5 sweep from exported Batch openings. No coupled feedback.
include!("../d4/loss.rs");
include!("../d5/link.rs");
include!("../d5_integrated/integral.rs");
include!("face.rs");

#[derive(Clone, Default)]
struct Column {
    n: usize,
    a: f64,
    dz: Bin,
    w: Bin,
    law: [[f64; 6]; 10],
    exact: [bool; 10],
}
impl Column {
    fn point(&self, i: usize) -> Point {
        let [guard, _, _, k, _, cap] = self.law[i];
        Point {
            w: self.w[i] - guard,
            area: self.a,
            k,
            cap,
        }
    }
    fn stock(&self) -> f64 {
        self.a * self.w.iter().sum::<f64>()
    }
}

fn run(
    name: &str,
    init: &[Column],
    steps: usize,
    method: Scheme,
    reference: Option<&[Column]>,
) -> Vec<Column> {
    let dt = 1. / steps as f64;
    let area = init.iter().map(|c| c.a).sum::<f64>();
    let stock = |a: &[Column]| a.iter().map(Column::stock).sum::<f64>();
    let mut line = init.to_vec();
    let mut carry = vec![[0.; 10]; line.len()];
    let maps: Vec<_> = init.windows(2).map(|p| overlap(p[0].dz, p[1].dz)).collect();
    let (
        mut edge,
        mut contact,
        mut zero,
        mut fast,
        mut excluded,
        mut ready,
        mut active,
        mut live_fast,
    ) = (0, 0, 0, 0, 0, 0, 0, 0);
    let mut deep = 0.;
    let mut outlet = 0.;
    let mut moved = 0.;
    let mut changed = 0.;
    for t in 0..steps {
        let mut face = [0.; 10];
        let mut left = &init[0];
        let snapshot = line.clone();
        for (x, c) in line.iter_mut().enumerate() {
            let right = &snapshot[(x + 1).min(init.len() - 1)];
            let opening = &snapshot[x];
            let mut input = [0.; 10];
            if x > 0 {
                let add = credit(face, &maps[x - 1], c.a);
                let debit = face.iter().sum::<f64>();
                assert!(
                    (debit - add.iter().sum::<f64>() * c.a).abs() <= 64. * f64::EPSILON * debit
                );
                for i in 0..c.n {
                    input[i] = add[i] / dt;
                }
            }
            let mut allowed = f64::INFINITY;
            let mut caps = [0.; 10];
            for i in (0..c.n).rev() {
                let [guard, limit, kv, kh, v, h] = c.law[i];
                let w = (c.w[i] - guard).max(0.);
                caps[i] = v.min(allowed);
                allowed = ((limit - c.w[i]) / dt + (kv * w).min(caps[i]) + (kh * w).min(h)
                    - input[i])
                    .max(0.);
            }
            face = [0.; 10];
            let mut down = 0.;
            for i in 0..c.n {
                let [_, limit, kv, kh, _, h] = c.law[i];
                let law = BinLaw {
                    dt,
                    kv,
                    kh,
                    vertical: caps[i],
                    horizontal: h,
                };
                let p = c.point(i);
                let supply = input[i] + down / dt;
                let original = law.solve(p.w, supply, kh);
                let mut result = original;
                let first = (t == 0) as usize;
                if x == 0 || x + 1 == init.len() {
                    edge += first;
                } else if left.dz != c.dz || right.dz != c.dz {
                    contact += first;
                } else if kh == 0. || left.point(i).k == 0. || right.point(i).k == 0. {
                    zero += first;
                } else if kh * dt >= 1. {
                    fast += first;
                } else if method == Scheme::Cascade
                    || (method == Scheme::Exact && (!c.exact[i] || kh * dt > 0.5))
                {
                    excluded += first;
                } else {
                    ready += first;
                    result = law.face(
                        [left.point(i), p, right.point(i)],
                        supply,
                        limit - c.w[i],
                        method,
                    );
                    if original.1 != result.1 {
                        active += 1;
                        live_fast += (kh * dt > 0.5) as usize;
                        changed += c.a * (result.1 - original.1).abs();
                    }
                }
                let (v, r) = result;
                assert!(
                    r >= 0.
                        && v >= 0.
                        && r <= h * dt * (1. + 64. * f64::EPSILON)
                        && v <= caps[i] * dt * (1. + 64. * f64::EPSILON)
                );
                let delta = (input[i] * dt + down - r - v) - carry[x][i];
                let next = c.w[i] + delta;
                carry[x][i] = (next - c.w[i]) - delta;
                c.w[i] = next;
                assert!(next >= 0.);
                down = v;
                face[i] = r * c.a;
                moved += face[i];
            }
            deep += down * c.a;
            left = opening;
        }
        outlet += face.iter().sum::<f64>();
    }
    let balance = stock(init) - stock(&line) - deep - outlet;
    let scale = stock(init) * (steps + init.len()) as f64;
    assert!(balance.abs() <= 64. * f64::EPSILON * scale);
    let error = reference.map_or(0., |other| {
        line.iter()
            .zip(other)
            .map(|(c, d)| c.a * (0..c.n).map(|i| (c.w[i] - d.w[i]).abs()).sum::<f64>())
            .sum()
    });
    let [toe, basal, gross, correction, closure, mae] =
        [outlet, deep, moved, changed, balance, error].map(|v| v * 1000. / area);
    if !refine_mode() {
        println!(
            "{name},{method:?},{steps},{edge},{contact},{zero},{fast},{excluded},{ready},{active},{live_fast},{toe},{basal},{gross},{correction},{closure},{mae}"
        );
    }
    line
}

fn refine_mode() -> bool {
    std::env::args().nth(2).as_deref() == Some("refine")
}
fn split(line: &[Column], factor: usize, grades: &[[f64; 6]]) -> Vec<Column> {
    line.iter()
        .enumerate()
        .flat_map(|(x, c)| {
            (0..factor).map(move |j| {
                let mut col = c.clone();
                col.a /= factor as f64;
                for law in &mut col.law {
                    let slope = if grades.is_empty() || factor == 1 {
                        1.
                    } else {
                        grades[x][factor - 2 + j]
                    };
                    law[3] *= factor as f64 * slope;
                    law[5] *= factor as f64 * slope;
                }
                col
            })
        })
        .collect()
}
fn compare(a: &[Column], b: &[Column]) -> f64 {
    let n = b.len() / a.len();
    let mut sum = 0.;
    let mut area = 0.;
    for (col, other) in a.iter().zip(b.chunks_exact(n)) {
        area += col.a;
        for j in 0..col.n {
            let mean = other.iter().map(|c| c.w[j]).sum::<f64>() / n as f64;
            sum += col.a * (mean - col.w[j]).abs();
        }
    }
    sum * 1000. / area
}
fn refinement(name: &str, line: &[Column], grades: &[[f64; 6]]) {
    let cascade = run(name, &split(line, 4, grades), 64, Scheme::Cascade, None);
    let flux = run(name, &split(line, 4, grades), 64, Scheme::Flux, None);
    for m in [
        Scheme::Cascade,
        Scheme::Exact,
        Scheme::Flux,
        Scheme::Balanced,
    ] {
        for (n, steps) in [(1, 8), (1, 64), (2, 64)] {
            if n > 1 && (m == Scheme::Exact || m == Scheme::Balanced) {
                continue;
            }
            let a = run(name, &split(line, n, grades), steps, m, None);
            println!(
                "{name},{m:?},{n},{steps},{},{},{}",
                compare(&a, &cascade),
                compare(&a, &flux),
                compare(&cascade, &flux)
            );
        }
    }
}
fn main() {
    let s = std::fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap();
    let mut hills = std::collections::BTreeMap::<String, Vec<Column>>::new();
    for row in s.lines().skip(1) {
        let f: Vec<_> = row.split(',').collect();
        let cols = hills.entry(format!("{},{}", f[0], f[1])).or_default();
        let x: usize = f[2].parse().unwrap();
        let i: usize = f[3].parse().unwrap();
        if i == 0 {
            assert_eq!(x, cols.len());
            cols.push(Column::default());
        }
        let c = &mut cols[x];
        assert_eq!(i, c.n);
        c.n += 1;
        let value = |j: usize| f[j].parse::<f64>().unwrap();
        c.a = value(4);
        c.dz[i] = value(5);
        c.w[i] = value(6);
        assert_eq!(value(7), 0.);
        c.law[i] = std::array::from_fn(|j| value(8 + j));
        c.exact[i] = f[14] == "1";
    }
    if refine_mode() {
        println!("basin,hill,method,subcells,steps,vs_cascade_mm,vs_flux_mm,reference_gap_mm");
        let mut terrain = std::collections::BTreeMap::<String, Vec<[f64; 6]>>::new();
        if let Some(path) = std::env::args().nth(3) {
            for row in std::fs::read_to_string(path).unwrap().lines() {
                let f: Vec<_> = row.split(',').collect();
                terrain
                    .entry(format!("{},{}", f[0], f[1]))
                    .or_default()
                    .push(std::array::from_fn(|i| f[i + 2].parse().unwrap()));
            }
            assert_eq!(terrain.len(), hills.len());
        }
        for (name, line) in hills {
            let slopes = if terrain.is_empty() {
                &[][..]
            } else {
                assert_eq!(terrain[&name].len(), line.len());
                &terrain[&name][..]
            };
            refinement(&name, &line, slopes);
        }
        return;
    }
    println!(
        "basin,hill,method,steps,edge,contact,zero,fast,excluded,eligible,changed,changed_fast,toe_mm,deep_mm,gross_mm,correction_mm,balance_mm,l1_vs_64_mm"
    );
    for (name, line) in hills {
        for m in [
            Scheme::Cascade,
            Scheme::Exact,
            Scheme::Flux,
            Scheme::Balanced,
        ] {
            let reference = run(&name, &line, 64, m, None);
            for steps in [8, 16, 32] {
                run(&name, &line, steps, m, Some(&reference));
            }
        }
    }
}
