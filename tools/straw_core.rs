// Included only in the disposable copy of continuous/wq/reaction.rs by replay_straw.py.
// Match Forest's straw-core.f90 vessel, opening pools and day-13 sampling.
pub(super) struct Assay {
    pub(super) water: [f32; 13],
    pub(super) fixed: bool,
    pub(super) oxidize_first: bool,
    pub(super) immobilize_n: bool,
}

fn constituent(id: usize, pool: Pool) -> Species {
    Species {
        id,
        soil: vec![pool],
        plant: 0.,
        surface: 0.,
        snow: [0.; 2],
        stress: 1.,
        flux: Flux::default(),
        opening: 0.,
    }
}

#[test]
fn straw_core() {
    use std::f64::consts::PI;

    let mut out = BufWriter::new(File::create(env::var_os("STRAW_OUT").unwrap()).unwrap());
    writeln!(out, "setup,rate,immobilize_n,opening_mg_kg,sampled,treatment,day,nitrate,fresh,active,stable,ammonium,denit,volatile,removed,immobilized,mineralized,residual").unwrap();
    // Conversion from mg N per 1 kg core to kg N/ha over a 14 cm diameter.
    let scale = 0.01 / (PI * 0.07_f64.powi(2));
    let mut layer = super::test_layers().remove(0);
    layer.dry_density = 1250.;
    layer.density = 1250.;
    layer.dz = (scale / 12.5) as f32;
    layer.organic = 0.018 * 1.73;
    layer.por = 0.283 * 1.25 / 0.67;
    layer.theta_fc = layer.por;
    layer.wp = 0.;
    layer.fc = layer.dz * layer.theta_fc;
    layer.ul = layer.fc;
    layer.st = 0.67 * layer.fc;
    layer.ice = 0.;
    assert!((soil_mass(&layer) * 1e-6 - scale).abs() < 1e-6);
    let site = Site {
        soil: toml::from_str("schema_version=1\n[parameters]\nrtn=0.02\nrtof=0.5").unwrap(),
        fractions: vec![1.],
        events: Default::default(),
    };
    let treatments = [("nitrate", 0.), ("low", 1.), ("medium", 2.5), ("high", 5.)];
    for (rate, k) in [
        ("stock", 0.8),
        ("slow", 0.08),
        ("power4", 0.08 * 0.67_f64.powi(4)),
    ] {
        let config = Config {
            reaction: input::Reaction {
                coupled: None,
                model: "stock".into(),
                stock_rate: Some(k),
                soiln_rate: None,
            },
            sites: vec![],
            crops: Default::default(),
            pesticides: Default::default(),
            air: vec![],
        };
        for setup in ["crop", "crop_p25", "fixed"] {
            for immobilize_n in [false, true] {
                for opening in [80, 92, 105] {
                    for sampled in [false, true] {
                        for (arm, straw) in treatments {
                            let case = Core {
                                setup,
                                rate,
                                immobilize_n,
                                opening,
                                sampled,
                                arm,
                                straw,
                            };
                            case.run(&mut out, &site, &config, &layer, scale);
                        }
                    }
                }
            }
        }
    }
    out.flush().unwrap();

    // Reuse identical humus, sampling, vessel and crop decay. Include
    // oxidation in the full arm and isolate its effect in the fixed arm.
    let Some(path) = env::var_os("COUPLED_OUT") else {
        return;
    };
    let mut extra = BufWriter::new(File::create(path).unwrap());
    let config = Config {
        reaction: input::Reaction {
            coupled: None,
            model: "coupled".into(),
            stock_rate: None,
            soiln_rate: None,
        },
        sites: vec![],
        crops: Default::default(),
        pesticides: Default::default(),
        air: vec![],
    };
    for setup in ["fixed", "crop", "oxidize_first"] {
        for opening in [80, 92, 105] {
            for sampled in [false, true] {
                for (arm, straw) in treatments {
                    Core {
                        setup,
                        rate: "coupled",
                        immobilize_n: true,
                        opening,
                        sampled,
                        arm,
                        straw,
                    }
                    .run(&mut extra, &site, &config, &layer, scale);
                }
            }
        }
    }
    extra.flush().unwrap();

    // Isolate the unchanged oxidation/volatilization step under the
    // archived wet-plateau conditions, with a unit mg/kg conversion.
    let input = std::fs::read_to_string(env::var_os("AMMONIUM_INPUT").unwrap()).unwrap();
    let mut out = BufWriter::new(File::create(env::var_os("AMMONIUM_OUT").unwrap()).unwrap());
    for line in input.lines() {
        let v: Vec<f64> = line
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        let mut pool = Pool {
            ammonium: v[2],
            mobile: v[3],
            ..Default::default()
        };
        let mut flux = Flux::default();
        for day in 0..=22 {
            if day > 0 {
                oxidize(&mut pool, &mut flux, v[0], 1., v[1] / 2.);
            }
            assert!((pool.total() + flux.volatile - v[2] - v[3]).abs() < 1e-10);
            writeln!(out, "{},{},{}", pool.ammonium, pool.mobile, flux.volatile).unwrap();
        }
    }
    out.flush().unwrap();
}

struct Core {
    setup: &'static str,
    rate: &'static str,
    immobilize_n: bool,
    opening: u32,
    sampled: bool,
    arm: &'static str,
    straw: f64,
}

impl Core {
    fn run(self, out: &mut impl Write, site: &Site, config: &Config, layer: &Layer, scale: f64) {
        let Self {
            setup,
            rate,
            immobilize_n,
            opening,
            sampled,
            arm,
            straw,
        } = self;
        let day = Assay {
            water: [0.; 13],
            fixed: setup == "fixed",
            oxidize_first: setup == "oxidize_first",
            immobilize_n,
        };
        let residue = straw * 1000. * scale;
        let organic = (1000. - 43.7 - 0.5) * scale;
        let n = Pool {
            mobile: opening as f64 * scale,
            fresh: residue * 0.0078,
            active: organic * 0.02,
            stable: organic * 0.98,
            ammonium: 0.5 * scale,
            ..Default::default()
        };
        let p = Pool {
            mobile: if setup == "crop_p25" { 25. * scale } else { 0. },
            ..Default::default()
        };
        let mut state = State {
            species: vec![constituent(1, n), constituent(2, p)],
            residue: vec![residue],
            carbon: Vec::new(),
            temp: vec![20.],
            area: 1.,
            albedo: 0.,
            last_biomass: 0.,
            last_roots: 0.,
            last_depth: 0.,
        };
        let mut sinks = 0.;
        for d in 1..=30 {
            for s in &mut state.species {
                s.flux = Flux::default();
            }
            state.react(
                std::slice::from_ref(layer),
                site,
                config,
                0.05,
                [0.; 4],
                &day,
            );
            assert!((state.species[1].total() - p.total()).abs() < 1e-10);
            let nitrogen = &mut state.species[0];
            let f = &nitrogen.flux;
            let a = &mut nitrogen.soil[0];
            let sample = if sampled && d == 13 {
                a.mobile * 15. / 283.
            } else {
                0.
            };
            a.mobile -= sample;
            sinks += f.denit + f.volatile + sample;
            let residual = n.total() - a.total() - sinks;
            assert!(residual.abs() < 1e-10);
            assert!(a.values().iter().all(|v| v.is_finite() && *v >= 0.));
            write!(out, "{setup},{rate},{immobilize_n},{opening},{sampled},{arm},{d},{},{},{},{},{},{},{},{},{},{},{residual}",
                                    a.mobile,a.fresh,a.active,a.stable,a.ammonium,f.denit,f.volatile,sample,f.immobilized,f.mineral).unwrap();
            if rate == "coupled" {
                write!(out, ",{}", a.microbial).unwrap();
            }
            writeln!(out).unwrap();
        }
    }
}
