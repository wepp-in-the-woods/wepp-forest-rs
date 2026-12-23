// Included inside continuous::erosion::timed in an archived tree only.
#[derive(Clone, Default, Debug, PartialEq)]
struct Link {
    direct: f64,
    returned: f64,
    kg: Classes,
    boundary: Option<Box<Boundary>>,
}

impl Link {
    // An end-of-hour direct packet and a clean toe return enter
    // at the start of the next receiving hour. Earlier packets
    // can also be followed by new arrivals within that hour.
    fn append(&mut self, direct: f64, returned: f64, kg: Classes, b: Option<&Boundary>) {
        self.direct += direct;
        self.returned += returned;
        add(&mut self.kg, kg);
        if direct > 0. {
            self.boundary = b.cloned().map(Box::new);
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn shadow(
    source: Source,
    h: usize,
    transmitted: &[bool],
    plane: &SlopeOfe,
    soil: &SoilOfe,
    ini: &InitialCroplandData,
    day: &Daily,
    flow: &Flow,
    width: f32,
    mut top: f64,
    mut link: Link,
    due: &[Crossing],
    packets: &[Crossing],
    returned: f64,
    out: &mut [Link; 25],
    reference: &Budget,
    opening: Classes,
    closing: Classes,
) -> Result<(), String> {
    let at = (h + 1) as f64 * HOUR;
    let accepted: f64 = due.iter().map(|a| a.volume).sum();
    let inlet = link.direct + link.returned;
    assert!((accepted - inlet).abs() <= (due.len() + 3) as f64 * f64::EPSILON * accepted);
    let face: f64 = packets.iter().map(|a| a.volume).sum();
    let endpoint: f64 = packets
        .iter()
        .filter(|a| a.at_s == at)
        .map(|a| a.volume)
        .sum();
    let early: f64 = packets
        .iter()
        .filter(|a| a.at_s < at)
        .map(|a| a.volume)
        .sum();
    assert!(packets.iter().all(|a| a.at_s > at - HOUR && a.at_s <= at));
    let load = total(link.kg);
    let mut exported = [0.; 5];
    let (mut det, mut dep, mut splash) = (0., 0., 0.);
    let mut b = link.boundary.take().map(|x| *x);
    let direct = flow.direct[h];
    if direct > 0. || accepted > 0. {
        assert!(day.contour.is_none());
        let runoff = direct as f32;
        let peak = runoff / HOUR as f32;
        assert_eq!(
            face > 0.,
            peak > 0.,
            "unrepresentable direct depth {direct}"
        );
        let mut rows = [crate::event::Row::default(); 2];
        rows[0].rainfall_rate = if day.melt {
            0.
        } else {
            (flow.rain[h] / HOUR) as f32
        };
        rows[1].time = HOUR as f32;
        rows[1].excess = flow.excess[h] as f32;
        if load > 0. {
            b.as_mut().unwrap().fractions = link.kg.map(|m| m / load);
        }
        let qin = accepted / plane.fwidth / HOUR;
        let (_,per_width)=solve(
            plane,soil,ini,day,qin,load/plane.fwidth,&mut top,&mut b,
            Quantum { runoff,peak,duration:HOUR as f32,rows:&rows,width,length:plane.slplen as f32 }
        ).map_err(|e| {
            format!("S1 {source:?} hour {} {e} qin={qin} depth={direct} load={load} width={width} rain={} excess={}", h+1,flow.rain[h],flow.excess[h])
        })?;
        if face == 0. {
            let stop = transmitted.iter().position(|&wet| !wet).unwrap();
            eprintln!(
                "END {} {} {} {accepted} {load} {stop} {} {}",
                source.1,
                source.0,
                h + 1,
                transmitted.len(),
                per_width * plane.fwidth
            );
        }
        let boundary = b.as_mut().unwrap();
        det = boundary.det;
        dep = boundary.dep;
        splash = boundary.interrill_kg_m2 * plane.slplen * plane.fwidth;
        assert!(
            [det, dep, splash, per_width]
                .iter()
                .all(|x| x.is_finite() && *x >= 0.)
        );
        if per_width > 0. {
            assert!(face > 0.);
            let sum = total(boundary.fractions);
            assert!(sum > 0.);
            exported = boundary
                .fractions
                .map(|x| per_width * plane.fwidth * (x / sum));
            assert!(exported.iter().all(|&x| x.is_finite() && x >= 0.));
        }
        boundary.loads.clear();
    }
    // Hourly Wave-1 has a single class concentration per direct
    // discharge hour. Split by actual water volume at the shared face.
    let part = |v: f64| {
        if v > 0. {
            exported.map(|x| x * (v / face))
        } else {
            [0.; 5]
        }
    };
    let late = part(endpoint);
    out[h].append(early, 0., part(early), b.as_ref());
    out[h + 1].append(endpoint, returned, late, b.as_ref());
    if accepted > 0.
        || face > 0.
        || returned > 0.
        || total(opening) > 0.
        || total(closing) > 0.
        || total(reference.interrill) > 0.
        || total(reference.rill) > 0.
        || flow.excess[h] > 0.
    {
        eprintln!(
            "S1 {} {} {} {accepted} {face} {endpoint} {returned} {direct} {} {} {det} {dep} {splash} {:?} {:?} {:?} {:?} {:?} {} {} {} {} {}",
            source.1,
            source.0,
            h + 1,
            flow.rain[h],
            flow.excess[h],
            link.kg,
            exported,
            late,
            reference.exported,
            reference.accepted,
            total(reference.interrill),
            total(reference.rill),
            total(reference.deposited),
            total(opening),
            total(closing)
        );
    }
    Ok(())
}
