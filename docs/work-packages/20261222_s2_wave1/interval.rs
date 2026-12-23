// Included in the archived timed chain beside the S1 control.
const INTERVALS: [usize; 5] = [30, 15, 10, 5, 1];
// (interval minutes, start minute of receiving bin) -> accepted packet mix
type Ledger = std::collections::BTreeMap<(usize, usize), Link>;

#[allow(clippy::too_many_arguments)]
fn sweep(
    source: Source,
    h: usize,
    plane: &SlopeOfe,
    soil: &SoilOfe,
    ini: &InitialCroplandData,
    day: &Daily,
    flow: &Flow,
    width: f32,
    top: f64,
    minute: &[[f64; 3]],
    incoming: &mut Ledger,
    due: &[Crossing],
    packets: &[Crossing],
    returned: f64,
    out: &mut Ledger,
) -> Result<(), String> {
    let expected = [flow.direct[h], flow.rain[h], flow.excess[h]];
    for (j, expected) in expected.into_iter().enumerate() {
        let got = minute.iter().map(|a| a[j]).sum::<f64>();
        // Two orders of summation of the accepted advances plus minute bins.
        assert!(
            (got - expected).abs()
                <= (due.len() + 2 * minute.len() + 2) as f64 * f64::EPSILON * expected,
            "{source:?} hour {h} field {j}: {got} vs {expected}"
        );
    }
    if packets.is_empty() && due.is_empty() && returned == 0. {
        return Ok(());
    }
    for dt in INTERVALS {
        let seconds = (dt * 60) as f64;
        let (mut left, mut right) = (due, packets);
        let (mut active, mut absorbed) = (0, 0);
        let mut max_residual = 0f64;
        for (idx, chunk) in minute.chunks_exact(dt).enumerate() {
            let start = h * 60 + idx * dt;
            let end = (start + dt) as f64 * 60.;
            let (inlet, tail) = left.split_at(left.partition_point(|a| a.at_s < end));
            left = tail;
            let (departure, tail) = right.split_at(right.partition_point(|a| a.at_s <= end));
            right = tail;
            let mut link = incoming.remove(&(dt, start)).unwrap_or_default();
            let accepted = inlet.iter().map(|a| a.volume).sum::<f64>();
            assert!(
                (link.direct + link.returned - accepted).abs()
                    <= (inlet.len() + 3) as f64 * f64::EPSILON * accepted
            );
            let ret = if (idx + 1) * dt == 60 { returned } else { 0. };
            let direct = chunk.iter().map(|a| a[0]).sum::<f64>();
            assert_eq!(direct > 0., !departure.is_empty());
            if departure.is_empty() && inlet.is_empty() && ret == 0. {
                continue;
            }
            let face = departure.iter().map(|a| a.volume).sum::<f64>();
            let early = departure
                .iter()
                .filter(|a| a.at_s < end)
                .map(|a| a.volume)
                .sum::<f64>();
            let last = departure
                .iter()
                .filter(|a| a.at_s == end)
                .map(|a| a.volume)
                .sum::<f64>();
            let load = total(link.kg);
            let mut b = link.boundary.take().map(|x| *x);
            let mut exported = [0.; 5];
            let (mut det, mut dep, mut splash) = (0., 0., 0.);
            if direct > 0. || accepted > 0. {
                active += 1;
                if direct == 0. {
                    absorbed += 1;
                }
                let rain = chunk.iter().map(|a| a[1]).sum::<f64>();
                let excess = chunk.iter().map(|a| a[2]).sum::<f64>();
                let runoff = direct as f32;
                let peak = runoff / seconds as f32;
                let tail = (direct > 0. && !peak.is_normal()).then_some(direct);
                if tail.is_some() {
                    eprintln!(
                        "TAIL {} {} {dt} {start} {direct:e} {peak:e} {face:e} {accepted:e} {load:e}",
                        source.1, source.0
                    );
                    assert!(direct / seconds > 0.);
                }
                let mut rows = [crate::event::Row::default(); 2];
                rows[0].rainfall_rate = if day.melt {
                    0.
                } else {
                    (rain / seconds) as f32
                };
                rows[1].time = seconds as f32;
                rows[1].excess = excess as f32;
                if load > 0. {
                    b.as_mut().unwrap().fractions = link.kg.map(|m| m / load);
                }
                let qin = accepted / plane.fwidth / seconds;
                let mut top = top;
                let (_,mass)=solve(plane,soil,ini,day,qin,load/plane.fwidth,&mut top,&mut b,
                    Quantum{tail,runoff,peak,duration:seconds as f32,rows:&rows,width,length:plane.slplen as f32})
                .map_err(|e|format!("S2 {source:?} dt={dt} start={start} qin={qin} depth={direct} rain={rain} excess={excess} load={load} {e}"))?;
                let boundary = b.as_mut().unwrap();
                if boundary.loads.len() != 101 {
                    eprintln!(
                        "ACCEPT {} {} {dt} {start} {}",
                        source.1,
                        source.0,
                        boundary.loads.len() - 1
                    );
                }
                det = boundary.det;
                dep = boundary.dep;
                splash = boundary.interrill_kg_m2 * plane.slplen * plane.fwidth;
                assert!(
                    [mass, det, dep, splash]
                        .iter()
                        .all(|&v| v.is_finite() && v >= 0.)
                );
                if mass > 0. {
                    assert!(face > 0.);
                    let sum = total(boundary.fractions);
                    exported = boundary.fractions.map(|x| mass * plane.fwidth * (x / sum));
                    assert!(exported.iter().all(|&v| v.is_finite() && v >= 0.));
                }
                boundary.loads.clear();
            }
            let part = |v: f64| {
                if v > 0. {
                    exported.map(|m| m * (v / face))
                } else {
                    [0.; 5]
                }
            };
            let late = part(last);
            if early > 0. {
                out.entry((dt, start))
                    .or_default()
                    .append(early, 0., part(early), b.as_ref());
            }
            if last + ret > 0. {
                out.entry((dt, start + dt))
                    .or_default()
                    .append(last, ret, late, b.as_ref());
            }
            let supply = load + det;
            let spent = total(exported) + dep;
            let error = (supply - spent).abs();
            // S1 station and class accounting bound for one solve.
            let nu = (100. * 4. + 5. * 8.) * f64::EPSILON / 2.;
            assert!(
                error <= nu / (1. - nu) * (supply + spent),
                "{source:?} dt={dt} start={start} supply={supply} spent={spent} load={load} qin_m3={accepted} face={face}"
            );
            max_residual = max_residual.max(error);
            if supply + spent + splash > 0. {
                eprintln!(
                    "MASS {} {} {dt} {start} {det} {dep} {splash} {:?} {:?} {:?}",
                    source.1, source.0, link.kg, exported, late
                );
            }
        }
        assert!(left.is_empty() && right.is_empty());
        eprintln!(
            "BINS {} {} {dt} {h} {active} {absorbed} {max_residual}",
            source.1, source.0
        );
    }
    Ok(())
}
