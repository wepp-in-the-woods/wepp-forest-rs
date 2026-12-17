// Appended only in a disposable checkout to erosion/timed/tests.rs.
#[test]
fn kimberly_transport() {
    use crate::continuous::furrow::{Event, Recession};
    use std::io::Write;
    let rows = std::fs::read_to_string(std::env::var("FIELD_ROWS").unwrap()).unwrap();
    let mut file = std::fs::File::create(std::env::var("FIELD_OUT").unwrap()).unwrap();
    writeln!(file, "index,portneuf,baseline").unwrap();
    for (index, line) in rows.lines().skip(1).enumerate() {
        let f: Vec<_> = line.split(',').collect();
        assert_eq!(f.len(), 17);
        let x = |i: usize| f[i].parse::<f64>().unwrap();
        if f[7] != "CornSilage" || x(10) > 24. {
            continue;
        }
        let arrival = (60. * x(11)) as f32;
        let cutoff = (3600. * x(10)) as f32;
        let event = Event {
            applied: (x(12) / 1000.) as f32,
            runoff: (x(13) / 1000.) as f32,
            supply_seconds: cutoff,
            arrival,
            duration: cutoff - arrival,
            outline: Some(std::array::from_fn(|j| {
                let r = j as f32 / 30.;
                (r, arrival * r, cutoff)
            })),
            ..Default::default()
        };
        let steps = Recession::default().advance(1, 0., event).unwrap();
        write!(file, "{index}").unwrap();
        for (kr, critical) in [(0.0003, 1.2), (0.02, 3.5)] {
            let mut p = receiver();
            p.kr = kr;
            p.critical = critical;
            p.sand = 0.15;
            p.particles = erosion_particle_composition(&ErosionTextureInputs {
                sand: p.sand,
                clay: 0.20,
                silt: 0.65,
                orgmat: 0.017,
            })
            .unwrap();
            p.slopes.fill(x(9) / 100.);
            p.spacing = 1.5;
            p.width = p.spacing;
            p.area = p.width * x(8);
            let mut state = State::default();
            let mut exchange = Exchange::default();
            let mut width = 0.;
            let mut hour = 0.;
            let mut gross = GROSS_ARRAY;
            for s in &steps {
                state
                    .furrow(&p, s, (1, 1), width, &mut exchange, &mut gross)
                    .unwrap();
                hour += s.outlet;
                if s.end % HOUR == 0. {
                    if hour > 0. {
                        let slope = p.slopes[0];
                        width = erosion_rill_hydraulics(
                            hour * p.area / HOUR,
                            &ErosionShearSlopes {
                                cnslp: slope,
                                slpend: slope,
                            },
                            &p.cover,
                            width,
                            p.spacing,
                            p.temporary,
                        )
                        .unwrap()
                        .width_m as f32 as f64;
                    }
                    hour = 0.;
                }
            }
            assert!(!state.unfinished());
            write!(file, ",{}", total(exchange.exported.classes()) / p.width).unwrap();
        }
        writeln!(file).unwrap();
    }
}
