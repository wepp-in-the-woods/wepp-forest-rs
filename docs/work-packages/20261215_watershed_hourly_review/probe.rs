#[test]
fn wscompare() {
    for (length, refine) in [(12., false), (12., true), (894., true)] {
        println!("length={length} refined={refine}");
        for (branch, dt) in [
            (4, 600),
            (3, 600),
            (4, 60),
            (4, 300),
            (4, 150),
            (3, 3600),
            (3, 300),
            (3, 150),
            (3, 60),
        ] {
            for slot in [0, 1] {
                let mut frame = test_network_frame();
                frame.routing_globals.ipeak = branch;
                frame.routing_globals.dtchr_seconds = dt as f64;
                frame.routing_globals.ntchr = 86400. / dt as f64;
                frame.routing_globals.cbase = 0.;
                frame.routing_globals.nchnum = 0.;
                let mut control = test_channel_control();
                control.node_id = 7;
                control.segment_points[1].x_m = length;
                if refine {
                    // Interpolate the original two cross sections to eleven.
                    let a = control.segment_points[0].clone();
                    let b = control.segment_points[1].clone();
                    control.segment_points = (0..=10)
                        .map(|i| {
                            let mut p = a.clone();
                            let t = i as f64 / 10.;
                            p.x_m = a.x_m + (b.x_m - a.x_m) * t;
                            p.slope = a.slope + (b.slope - a.slope) * t;
                            p.width_a_ft = a.width_a_ft + (b.width_a_ft - a.width_a_ft) * t;
                            p.width_b_ft = a.width_b_ft + (b.width_b_ft - a.width_b_ft) * t;
                            p.depth_a_ft = a.depth_a_ft + (b.depth_a_ft - a.depth_a_ft) * t;
                            p.depth_b_ft = a.depth_b_ft + (b.depth_b_ft - a.depth_b_ft) * t;
                            p
                        })
                        .collect();
                }
                let mut h = test_hillslope_contribution();
                h.hourly_runoff_volume_m3 = vec![
                    127.04483154570534,
                    18.464676830983763,
                    3.7523782199905966,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                ];
                h.hourly_sediment_mass_kg = vec![
                    796.6551132808228,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                ];
                h.hourly_sediment_mass_kg.swap(0, slot);
                h.peak_runoff_m3_s = h.hourly_runoff_volume_m3[0] / 3600.;
                h.duration_seconds =
                    h.hourly_runoff_volume_m3.iter().sum::<f64>() / h.peak_runoff_m3_s;
                h.total_detachment_kg = h.hourly_sediment_mass_kg.iter().sum();
                h.total_deposition_kg = 0.;
                h.particle_diameter_m = vec![
                    1.9999999949504854e-06,
                    9.999999747378752e-06,
                    2.9999999242136255e-05,
                    0.0003000000142492354,
                    0.00019999999494757503,
                ];
                h.particle_flow_fraction = vec![
                    0.019760001301765442,
                    0.08719999790191649,
                    0.1368000090122223,
                    0.2847658518386747,
                    0.471474139945421,
                ];
                h.sediment_concentration_kg_m3 = vec![
                    0.10546500807686648,
                    0.4654123419620779,
                    0.7301423636090758,
                    1.5198801055493014,
                    2.516397808786326,
                ];
                control.crfrac = h.particle_flow_fraction.clone();
                frame.channel_controls.insert(7, control);
                frame.add_hillslope_contribution(h);
                let step = DispatchStep {
                    sequence_index: 0,
                    node: TopologyNodeKey::new(TopologyNodeKind::Channel, 7),
                    dependency_nodes: vec![],
                    contributor_hillslopes: vec![3],
                    status: Ws10ChannelImpoundmentKernel::direct_ok_status(
                        TopologyNodeKind::Channel,
                    ),
                };
                let out = Ws10ChannelImpoundmentKernel::run_direct_channel_node(
                    &DirectWatershedKernelInput {
                        step: &step,
                        frame: &frame,
                    },
                );
                if let Err(e) = &out {
                    println!("probe {branch} {dt} {slot} {e:?}");
                }
                if let Ok(DirectWatershedKernelOutput::Channel(r)) = out {
                    let z = r.interval_sediment_state.unwrap();
                    let n = 3600 / dt;
                    let mut by_hour = vec![];
                    for chunk in z.intervals.chunks(n) {
                        by_hour.push(chunk.iter().flat_map(|e| &e.egress_kg).sum::<f64>());
                    }
                    println!("hours {branch} {dt} {slot} {:?} ", &by_hour[..3]);
                    println!(
                        "probe {branch} {dt} {slot} water={} peak={} in={} det={} dep={} out={} ",
                        r.channel_outflow_m3,
                        r.peak_discharge_m3_s,
                        z.daily_lateral_kg.iter().sum::<f64>(),
                        z.daily_detached_kg.iter().sum::<f64>(),
                        z.daily_deposited_kg.iter().sum::<f64>(),
                        z.daily_egress_kg.iter().sum::<f64>()
                    );
                }
            }
        }
    }
}
