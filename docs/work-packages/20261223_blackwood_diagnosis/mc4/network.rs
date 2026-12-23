// Append to the existing S8 snapshot reader instead of the endpoint replay.
include!("volume.rs");
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let (folder, event, dir) = (&args[1], &args[2], &args[3]);
    let rough = args.get(4).map_or(0., |s| s.parse().unwrap());
    let mut network: Vec<_> = (0..315)
        .map(|id| {
            let mut ch = Channel::load(folder, event, id, rough);
            // Only the opening reach total is physical in an endpoint snapshot.
            // Spread that total by length on the first volume grid.
            let r = VolumeReach {
                reference: std::mem::take(&mut ch.r.reference),
                qref: ch.r.prev_ref,
                cells: vec![ch.r.storage],
            };
            (ch, r)
        })
        .collect();
    let mut days = BufWriter::new(File::create(format!("{dir}/days.csv")).unwrap());
    let mut flow = BufWriter::new(File::create(format!("{dir}/flow.csv")).unwrap());
    writeln!(days,"year,day,step,opening_m3,closing_m3,external_m3,requested_exchange_m3,limited_m3,volume_m3,residual_m3").unwrap();
    writeln!(
        flow,
        "year,day,end_s,external_m3_s,exchange_m3_s,outlet_m3_s"
    )
    .unwrap();
    let mut streams = vec![vec![0.; N]; network.len()];
    let dt = DT as f64;
    let mut side = vec![0.; N];
    let mut external = vec![0.; N];
    let mut requested = vec![0.; N];
    while network[0].0.bytes.pos < network[0].0.bytes.data.len() {
        let mut date = None;
        let mut limited = 0.;
        let mut start = 0.;
        let mut end = 0.;
        external.fill(0.);
        requested.fill(0.);
        for (id, (ch, r)) in network.iter_mut().enumerate() {
            let b = &mut ch.bytes;
            let key = (b.u(), b.u());
            assert_eq!(key, *date.get_or_insert(key));
            let (prior, current) = streams.split_at_mut(id);
            let head = &mut current[0];
            for rates in [&mut *head, &mut side] {
                for block in rates.chunks_exact_mut(SCALE) {
                    block.fill(f64::from(b.f()) * dt);
                }
                for (sum, v) in external.iter_mut().zip(rates.iter()) {
                    *sum += v;
                }
            }
            for &p in &ch.parents {
                for (v, u) in head.iter_mut().zip(&prior[p]) {
                    *v += u;
                }
            }
            for block in 0..144 {
                let ex = b.d() / SCALE as f64;
                for t in block * SCALE..(block + 1) * SCALE {
                    requested[t] += ex;
                    if ex >= 0. {
                        side[t] += ex;
                    } else {
                        let gross = head[t] + side[t];
                        if gross <= -ex {
                            limited += -ex - gross;
                            head[t] = 0.;
                            side[t] = 0.;
                        } else {
                            let keep = (gross + ex) / gross;
                            head[t] *= keep;
                            side[t] *= keep;
                        }
                    }
                }
            }
            // Skip the archived control amounts, endpoints and closing storage.
            b.pos += 144 * 8 + 145 * 4 + 8;
            start += r.cells.iter().sum::<f64>();
            r.route(&ch.g, head, &side);
            end += r.cells.iter().sum::<f64>();
            assert!(
                r.cells
                    .iter()
                    .chain(head.iter())
                    .all(|v| v.is_finite() && *v >= 0.)
            );
        }
        let (year, day) = date.unwrap();
        let hills = external.iter().sum::<f64>();
        let exchange = requested.iter().sum::<f64>();
        let q = streams.last().unwrap();
        let volume = q.iter().sum::<f64>();
        let residual = start + hills + exchange + limited - volume - end;
        writeln!(
            days,
            "{year},{day},{SECONDS},{start},{end},{hills},{exchange},{limited},{volume},{residual}"
        )
        .unwrap();
        for t in 0..N {
            writeln!(
                flow,
                "{year},{day},{},{},{},{}",
                (t + 1) * SECONDS,
                external[t] / dt,
                requested[t] / dt,
                q[t] / dt
            )
            .unwrap();
        }
    }
    assert!(
        network
            .iter()
            .all(|(ch, _)| ch.bytes.pos == ch.bytes.data.len())
    );
}
