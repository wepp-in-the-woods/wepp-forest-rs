// Appended to surface.rs only in a scratch archive.
#[test]
fn withheld_straw() {
    let mut out =
        std::io::BufWriter::new(File::create(std::env::var_os("FIELD_CSV").unwrap()).unwrap());
    writeln!(out,"opening_mineral_per_initial_n,spring_input_per_initial_n,activity,day,observed_c,observed_n,loose_c,live_inclusive_c,all_c,loose_n,live_inclusive_n,c_pass,n_pass").unwrap();
    for (donor, spring) in [(0., 0.), (10., 0.), (0., 1.)] {
        for activity in [0.1, 0.25, 1.] {
            // Scale to one unit of initial straw N. Only initial C:N matters.
            let composition = Composition {
                carbon_fraction: 0.44,
                nitrogen_fraction: 0.44 / 110.6,
                fast_c_fraction: 0.39,
                fast_n_fraction: 0.71,
                turnover_rate: Some(0.022),
            };
            let mut l = Litter::new(composition, Default::default(), 110.6 / 0.44);
            let mut n = Species {
                id: 1,
                soil: vec![Pool::default()],
                plant: 0.,
                snow: [0.; 2],
                surface: l.n(),
                stress: 1.,
                flux: Flux::default(),
                opening: 0.,
            };
            n.soil[0].mobile = donor;
            let mut prev = 1_f32;
            for (day, end, c, n_obs) in [(145, 0.8739, 85., 91.), (290, 0.7625, 77., 171.)] {
                let start = prev;
                let added = if day == 290 { spring } else { 0. };
                n.soil[0].mobile += added;
                for i in 1..=145 {
                    let next = start + (end - start) * (i as f32 / 145.);
                    l.events(
                        &[Residue::Decay(prev, next)],
                        activity,
                        &mut n,
                        &[],
                        &mut [],
                        &mut [],
                    );
                    l.finish("field", None).unwrap();
                    let total = l.n() + n.soil[0].active + n.soil[0].mobile + n.soil[0].ammonium;
                    assert!((total - 1. - donor - added).abs() < 1e-10);
                    prev = next;
                }
                let loose = l.fast + l.slow;
                let c_loose = 100. * loose.c / 110.6;
                let c_live = 100. * (loose.c + l.live_n * l.params.microbial_cn) / 110.6;
                let c_all = 100. * l.stock().c / 110.6;
                let n_loose = 100. * loose.n;
                let n_live = 100. * l.n();
                let cp = (c_live / c - 1.).abs() <= 0.5;
                let np = (n_live / n_obs - 1.).abs() <= 0.5;
                writeln!(out,"{donor},{spring},{activity},{day},{c},{n_obs},{c_loose:.4},{c_live:.4},{c_all:.4},{n_loose:.4},{n_live:.4},{cp},{np}").unwrap();
            }
        }
    }
    out.flush().unwrap();
}
