// Water side of Chain::route. Rill growth and the upper cap are monotone
// in q for fixed cover and spacing. Only the largest accepted rate matters
// for terminal top width. Preserve direct and return rates separately.
pub(crate) fn water(
    plane: &SlopeOfe,
    ini: &InitialCroplandData,
    day: &Daily,
    flow: &Flow,
    history: &History,
    top: &mut f64,
    accepted: f64,
    outlet: bool,
    report: bool,
) -> Result<
    (
        f32,
        Option<Boundary>,
        (f64, f64),
        Option<Box<crate::pass_day::Arrivals>>,
    ),
    String,
> {
    assert!(history.furrow.is_empty());
    let s = &day.surface;
    let spacing = f64::from(day.contour.map_or(s.rill_spacing_m, |c| c.spacing));
    let temporary = ini.rtyp == 1;
    if accepted > 0. {
        if temporary {
            *top = top.max(1.13 * (accepted / plane.fwidth * spacing).powf(0.303));
        }
        *top = top.min(spacing);
    }
    let cover = ErosionRillCoverInputs {
        rilcov: s.rill_cover.into(),
        canhgt_m: day.post_growth_canopy_height_m.into(),
        hmax_m: s.max_height_m.into(),
        flivmx: s.max_live_friction.into(),
    };
    let grade = f64::from(s.slope);
    let slopes = ErosionShearSlopes {
        cnslp: grade,
        slpend: if day.contour.is_some() {
            grade
        } else {
            plane.points.last().unwrap().slpinp
        },
    };
    let length = day.contour.map_or(plane.slplen, |c| f64::from(c.length));
    let mut width = s.rill_width_m;
    let mut peak_shear = 0f64;
    let mut intensity = 0.;
    let mut wet = 0;
    let mut rates = (0f64, 0f64);
    let mut bins = outlet.then(|| Box::new([[0.; 6]; crate::pass_day::INTERVALS]));
    let mut direct = history.direct.iter().peekable();
    for h in 0..24 {
        let end = (h + 1) as f64 * HOUR;
        while let Some(&(a, b, dt, v)) = direct.next_if(|v| v.1 <= end) {
            if let Some(rows) = bins.as_deref_mut() {
                record_departure(rows, a, b, dt, v, [0.; 5]);
            }
            let r = if b == 86400. {
                &mut rates.1
            } else {
                &mut rates.0
            };
            *r = r.max(v / dt);
        }
        let q = flow.water[h] * length / HOUR;
        if q > 0. {
            let r = erosion_rill_hydraulics(
                q * spacing,
                &slopes,
                &cover,
                width.into(),
                spacing,
                temporary,
            )
            .map_err(|e| e.to_string())?;
            width = r.width_m as f32;
            peak_shear = peak_shear.max(r.shrsol_pa);
        }
        let v = history.returns_m3[h];
        if v > 0. {
            let r = if h == 23 { &mut rates.1 } else { &mut rates.0 };
            *r = r.max(v / HOUR);
            if let Some(rows) = bins.as_deref_mut() {
                rows[(h + 1) * 6 - 1][0] += v;
            }
        }
        if flow.excess[h] > 0. {
            wet += 1;
            intensity += flow.rain[h] / HOUR;
        }
    }
    let b = (peak_shear != 0. || report).then(|| {
        let friction = f64::from(crate::event::rill_friction(s));
        Boundary {
            slopes,
            friction,
            radius: peak_shear * friction / (1.11 * 9810. * grade),
            intensity_m_s: intensity / f64::from(wet.max(1)),
            fractions: [0.; 5],
            det: 0.,
            dep: 0.,
            gross: vec![],
            enrichment: 0.,
            interrill_kg_m2: 0.,
            loads: vec![],
            load_scale_kg_m: 0.,
            shear: (0., 0., 0.),
            transport: (0., 0., 0.),
        }
    });
    Ok((width, b, rates, bins))
}
