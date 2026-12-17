//! Forest src/drain.for and the water table scan in src/watbal.for.
//! Hydraulic step for an active drainage schedule. Lengths in m, conductivity in m/s.
#[derive(Clone, Copy)]
pub struct Layer {
    pub bottom: f32,
    pub thickness: f32,
    pub storage: f32,
    pub ice: f32,
    pub field_capacity: f32,
    pub coca: f32,
    pub conductivity: f32,
}

impl Layer {
    fn excess(&self) -> f32 {
        self.storage - (self.field_capacity + (1. - self.coca) * self.thickness - self.ice).max(0.)
    }
}

#[derive(Clone, Copy)]
pub struct Pipe {
    pub depth: f32,
    pub spacing: f32,
    pub diameter: f32,
    pub capacity_per_day: f32,
}

pub(super) fn select(
    drains: &[openwepp_input_contract::parsers::management::DrainScenario],
    id: usize,
    profile_depth: f32,
) -> Result<Option<Pipe>, Box<dyn std::error::Error>> {
    // Forest INFILE reads metres and metres/day directly. TILAGE
    // selects a one-based scenario for each OFE and crop phase.
    if id == 0 {
        return Ok(None);
    }
    let d = drains.get(id - 1).ok_or("missing drain scenario")?;
    let pipe = Pipe {
        depth: d.ddrain as f32,
        capacity_per_day: d.drainc as f32,
        diameter: d.drdiam as f32,
        spacing: d.sdrain as f32,
    };
    let equivalent = equivalent_depth(profile_depth, &pipe);
    if ![pipe.depth, pipe.spacing, pipe.diameter, equivalent]
        .iter()
        .all(|x| x.is_finite() && *x > 0.)
        || !pipe.capacity_per_day.is_finite()
        || pipe.capacity_per_day < 0.
        || pipe.depth > profile_depth
        || pipe.spacing <= pipe.diameter
    {
        return Err(format!("invalid drainage geometry or capacity for scenario {}", id).into());
    }
    Ok(Some(pipe))
}

#[derive(Default)]
pub struct Drainage {
    pub depth: f32,
    pub saturated_thickness: f32,
    /// Zero-based layer and water depth in withdrawal order.
    pub donors: Vec<(usize, f32)>,
}

fn saturated(layers: &[Layer]) -> f32 {
    layers
        .iter()
        .rev()
        .take_while(|l| l.excess() >= 0.)
        .map(|l| l.thickness)
        .sum()
}

fn perched(layers: &mut [Layer], pipe: &Pipe, hours: f32, cap: f32, out: &mut Drainage) {
    let mut first = 0;
    for i in 0..layers.len() {
        if layers[i].excess() >= 0. {
            continue;
        }
        let top = layers[first].bottom - layers[first].thickness;
        if first < i && top < pipe.depth && pipe.depth < layers[i - 1].bottom {
            let overlap =
                |l: &Layer| (pipe.depth - (l.bottom - l.thickness)).clamp(0., l.thickness);
            let trans: f32 = layers[first..i]
                .iter()
                .map(|l| l.conductivity * overlap(l))
                .sum();
            let mut left = cap.min(
                4. * trans * (pipe.depth - top) * 3600. * hours / (pipe.spacing * pipe.spacing),
            );
            for j in (first..i).rev() {
                let l = &mut layers[j];
                let take = left.min(l.excess() * overlap(l) / l.thickness);
                if take > 0. {
                    l.storage -= take;
                    out.depth += take;
                    out.donors.push((j, take));
                    left -= take;
                }
            }
            return;
        }
        first = i + 1;
    }
}

fn equivalent_depth(soil_depth: f32, pipe: &Pipe) -> f32 {
    let mut d = (soil_depth - pipe.depth) * 100.;
    if d < 0. {
        d = 1.;
    }
    let spacing = pipe.spacing * 100.;
    let radius = pipe.diameter / 2. * 100.;
    // DRAIN uses LOG on REAL operands through Forest portable_math.c.
    use super::portable::log;
    let ratio = d / spacing;
    if ratio > 0. && ratio <= 0.3 {
        d / (1. + ratio * ((8. / std::f32::consts::PI) * log(d / radius) - 3.4))
    } else {
        spacing * std::f32::consts::PI / (8. * (log(spacing / radius) - 1.15))
    }
}

/// Advance one hour or one day on a validated profile, ordered surface to base.
/// Caller selects the active pipe and supplies positive thicknesses, spacing and diameter.
pub fn drain(layers: &mut [Layer], pipe: &Pipe, hours: f32) -> Drainage {
    let Some(last) = layers.last() else {
        return Drainage::default();
    };
    let mut out = Drainage {
        saturated_thickness: saturated(layers),
        ..Default::default()
    };
    let soil_depth = last.bottom;
    let table = soil_depth - out.saturated_thickness;
    let cap = pipe.capacity_per_day * (hours / 24.);
    if table > pipe.depth {
        perched(layers, pipe, hours, cap, &mut out);
        return out;
    }
    let mut tile = 0;
    let mut depth = 0.;
    let mut wet = 0.;
    let mut trans = 0.;
    for (i, l) in layers.iter().enumerate() {
        depth += l.thickness;
        // At a shared boundary the next layer is entirely below the pipe.
        if depth < pipe.depth {
            tile = (i + 1).min(layers.len() - 1);
        }
        if l.bottom >= table {
            wet += l.thickness;
            trans += l.conductivity * l.thickness;
        }
    }
    let k = if wet > 0. {
        trans / wet * 3600. * 100.
    } else {
        0.
    };
    let equivalent = equivalent_depth(soil_depth, pipe);
    let spacing = pipe.spacing * 100.;
    let head = (pipe.depth - table) * 100.;
    // Preserve the two REAL squares in DRAIN, independent of target powi.
    let rate = (8. * k * equivalent * head + 4. * k * (head * head)) / (spacing * spacing);
    out.depth = (rate / 100. * hours).min(cap);
    let mut left = out.depth;
    for j in (0..=tile).rev() {
        if left <= 0. {
            break;
        }
        let l = &mut layers[j];
        let available = l.excess().max(0.);
        let take = left.min(available);
        l.storage -= take;
        if available >= left {
            l.storage = l.storage.max(1e-10);
        }
        if take > 0. {
            out.donors.push((j, take));
        }
        left -= take;
    }
    if left > 0. {
        out.depth -= left;
    }
    out.saturated_thickness = saturated(layers);
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn b2_hour_4() -> (Pipe, Vec<Layer>) {
        // Pre-DRAIN state from Forest, B2 2016 day 33, OFE 1.
        let data = include_str!("../../docs/work-packages/20261213_hourly_tile/event.in")
            .split_whitespace()
            .map(|v| v.parse::<f32>().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(data.len(), 5 + 8 * 7);
        assert_eq!(data[0], 1.);
        let pipe = Pipe {
            depth: data[1],
            capacity_per_day: data[2],
            diameter: data[3],
            spacing: data[4],
        };
        let layers = data[5..]
            .chunks_exact(7)
            .map(|v| Layer {
                bottom: v[0],
                thickness: v[1],
                storage: v[2],
                ice: v[3],
                field_capacity: v[4],
                coca: v[5],
                conductivity: v[6],
            })
            .collect();
        (pipe, layers)
    }

    #[test]
    fn connected_pipe_at_boundary_stops_at_local_excess() {
        let (pipe, mut layers) = b2_hour_4();
        let before = layers.clone();
        let out = drain(&mut layers, &pipe, 1.);
        assert_eq!(out.donors, [(5, 4.44799662e-6)]);
        assert_eq!(out.depth, out.donors[0].1);
        for (i, l) in layers.iter().enumerate() {
            let loss = before[i].storage - l.storage;
            assert_eq!(loss, if i == 5 { out.depth } else { 0. });
        }
    }

    #[test]
    fn connected_pipe_inside_layer_uses_its_own_air_and_ice() {
        for hours in [1., 24.] {
            for ice in [0., 0.003] {
                for surface in [0.93, 0.96] {
                    let (mut pipe, mut layers) = b2_hour_4();
                    pipe.depth = 0.99;
                    layers[0].coca = surface;
                    let donor = &mut layers[5];
                    donor.ice = ice;
                    let limit = donor.field_capacity + (1. - donor.coca) * donor.thickness - ice;
                    donor.storage = limit + 0.000003;
                    let out = drain(&mut layers, &pipe, hours);
                    assert_eq!(out.donors, [(5, out.depth)]);
                    assert!((out.depth - 0.000003).abs() < 1e-8);
                    assert_eq!(layers[5].storage, limit);
                }
            }
        }
    }

    #[test]
    fn b2_native_connected_steps() {
        // Forest DRAIN on the archived 86924d1f inputs, OFE 1. Daily 2018/162 and 176,
        // hourly 2014/142 hour 17. All eight layers were ice-free.
        let mut rows = include_str!("../../docs/work-packages/20261213_hourly_tile/b2_steps.txt")
            .lines()
            .map(|line| {
                line.split_whitespace()
                    .map(|x| x.parse::<f32>().unwrap())
                    .collect::<Vec<_>>()
            });
        let props: Vec<_> = rows.by_ref().take(5).collect();
        let pipe = Pipe {
            depth: 1.,
            spacing: 10.,
            diameter: 0.1,
            capacity_per_day: 0.02,
        };
        for row in rows {
            let mut layers: Vec<_> = (0..8)
                .map(|i| Layer {
                    bottom: props[0][i],
                    thickness: props[1][i],
                    field_capacity: props[2][i],
                    coca: props[3][i],
                    conductivity: props[4][i],
                    storage: row[3 + i],
                    ice: 0.,
                })
                .collect();
            let out = drain(&mut layers, &pipe, row[0]);
            assert_eq!(out.depth, row[1]);
            assert_eq!(out.saturated_thickness, row[2]);
            assert_eq!(out.donors, [(5, row[1])]);
            for (i, l) in layers.iter().enumerate() {
                assert_eq!(l.storage, row[11 + i]);
            }
        }
    }

    #[test]
    fn native_drainage_and_donors() {
        let input = include_str!("../../docs/work-packages/20261212_tile_inlet/input.txt");
        let expected =
            include_str!("../../docs/work-packages/20261213_sediment_precision/expected.txt");
        let parse = |s: &str| {
            s.split_whitespace()
                .map(|v| v.parse::<f32>().unwrap())
                .collect::<Vec<_>>()
        };
        assert_eq!(input.lines().count(), expected.lines().count());
        for (case, (a, b)) in input.lines().zip(expected.lines()).enumerate() {
            let x = parse(a);
            let y = parse(b);
            let pipe = Pipe {
                depth: x[1],
                spacing: 8.,
                diameter: 0.1,
                capacity_per_day: x[2],
            };
            let mut layers: Vec<_> = (1..=4)
                .map(|i| Layer {
                    bottom: i as f32 * 0.25,
                    thickness: 0.25,
                    storage: x[i + 3],
                    ice: 0.,
                    field_capacity: 0.05,
                    coca: 0.96,
                    conductivity: i as f32 * 0.00001,
                })
                .collect();
            assert_eq!(saturated(&layers), x[3]);
            let out = drain(&mut layers, &pipe, x[0]);
            assert_eq!(out.depth, y[0], "case {case}");
            assert_eq!(out.saturated_thickness, y[1]);
            let mut total = 0.;
            for (j, take) in out.donors {
                assert_eq!(x[j + 4] - take, layers[j].storage);
                total += take;
            }
            assert!((total - out.depth).abs() < 1e-8);
            for (l, expected) in layers.iter().zip(&y[2..]) {
                assert_eq!(l.storage, *expected);
            }
        }
    }
}
