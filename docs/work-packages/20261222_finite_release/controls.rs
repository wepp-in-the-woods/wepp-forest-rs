// Manufactured parcels. Unit concentration 1 kg/m³, potential supply
// 1 kg/s, and a fixed 1 kg tagged bed. Binary fractions give exact
// opening loads, including an exactly full carrier.
const BED: Classes = [0.5, 0.25, 0.125, 0.0625, 0.0625];
const MIX: Classes = [0.0625, 0.0625, 0.125, 0.25, 0.5];

fn seeded(scale: f64) -> Load {
    let mut bed = Load::default();
    bed.insert((1, 1), BED.map(|x| x * scale));
    bed
}
fn parcel(
    f: &mut Report,
    name: &str,
    rule: Rule,
    bed: &mut Load,
    volume: f64,
    dt: f64,
    feed: f64,
    parts: usize,
    parent_on: bool,
) {
    let opening = bed.classes();
    let mut water = Load::default();
    water.insert((2, 1), MIX.map(|x| x * feed * volume));
    let mut debits = Load::default();
    let mut gross = 0.;
    let mut detached = 0.;
    let rate = 1.; // kg/s
    let cap = volume; // kg
    for _ in 0..parts {
        let p = rate * dt / parts as f64;
        let parent = if parent_on && cap > mass(&water) {
            (cap - mass(&water)) * -(-p / cap).exp_m1()
        } else {
            0.
        };
        let fresh = ReleaseContact {
            kr: 0.,
            rule,
            stock: bed,
            recovered: &mut debits,
            released: &mut gross,
        }
        .exchange(&mut water, cap, MIX, p, parent, BED);
        water.insert((3, 1), BED.map(|x| x * fresh));
        detached += fresh;
    }
    assert_eq!(part(&water, 0), debits.classes());
    for k in 0..5 {
        assert!(relative(opening[k], debits.classes()[k] + bed.classes()[k]) <= 64. * f64::EPSILON);
    }
    assert!(
        relative(
            total(opening) + feed * volume + detached,
            mass(&water) + mass(bed)
        ) <= 64. * f64::EPSILON
    );
    writeln!(
        f,
        "{name},{rule:?},{parts},{volume},{dt},{feed},{},{gross},{detached},{},{}",
        total(opening),
        mass(bed),
        mass(&water)
    )
    .unwrap();
}

fn controls() {
    let mut f = output(
        "controls.csv",
        "test,rule,parts,volume_m3,wet_s,feed_kg_m3,opening_kg,release_kg,fresh_kg,closing_kg,out_kg",
    );
    for rule in [
        Rule::Retain,
        Rule::Instant,
        Rule::Finite,
        Rule::Clipped,
        Rule::Class,
    ] {
        for (name, v, t, feed, stock) in [
            ("zero_time", 1., 0., 0., 1.),
            ("zero_capacity", 0., 1., 0., 1.),
            ("no_donor", 1., 1., 0., 0.),
            ("exhaust", 1., 1., 0., 1. / 32.),
            ("overload", 1., 1., 2., 1.),
            ("half_load", 1., 1., 0.5, 1.),
            ("fast", 1., 0.5, 0., 1.),
            ("slow", 1., 2., 0., 1.),
            ("small_q", 0.5, 1., 0., 1.),
            ("large_q", 2., 1., 0., 1.),
            ("trace", 1e-17, 1., 0., 1.),
            ("brief", 1., 1e-12, 0., 1.),
        ] {
            parcel(&mut f, name, rule, &mut seeded(stock), v, t, feed, 1, false);
        }
        for parts in [1, 2, 4, 8, 16, 32, 64] {
            parcel(
                &mut f,
                "split",
                rule,
                &mut seeded(1.),
                1.,
                1.,
                0.,
                parts,
                false,
            );
            parcel(
                &mut f,
                "compete",
                rule,
                &mut seeded(1.),
                1.,
                1.,
                0.,
                parts,
                true,
            );
        }
        for sequence in ["continuous", "restart"] {
            let mut stock = seeded(1.);
            for (i, feed) in [1., 0., 1., 0.].into_iter().enumerate() {
                if sequence == "restart" && i == 1 {
                    parcel(&mut f, "dry", rule, &mut stock, 0., 0., 0., 1, false);
                }
                let before = stock.clone();
                // A discarded trial owns its inventories until acceptance.
                let mut trial = stock.clone();
                parcel(
                    &mut f,
                    &format!("{sequence}{}", i + 1),
                    rule,
                    &mut trial,
                    1.,
                    1.,
                    feed,
                    1,
                    false,
                );
                assert_eq!(stock, before);
                stock = trial;
            }
        }
    }
}
