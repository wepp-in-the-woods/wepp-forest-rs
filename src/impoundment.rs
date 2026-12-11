//! Channel sediment entering an impoundment, from Forest src/wshimp.for.
//! Class order is clay, silt, small aggregates, large aggregates, sand.

#[derive(Clone, Copy)]
pub struct ChannelSediment {
    pub volume_m3: f32,
    pub concentration_kg_m3: [f32; 5],
    pub diameter_ft: [f32; 5],
}

pub struct PondSediment {
    pub concentration_mg_l: f32,
    pub fraction: [f32; 5],
    pub diameter_mm: [f32; 5],
}

/// Mix connected channels at the WSHIMP inlet. The caller supplies their
/// combined water volume as computed by WSHIQI.
pub fn channel_sediment_inflow(channels: &[ChannelSediment], volume_m3: f32) -> PondSediment {
    let mut mass = [0_f64; 5];
    let mut diameter_mm = [0_f32; 5];
    for (i, class_mass) in mass.iter_mut().enumerate() {
        let mut moment = 0.;
        let mut diameter_ft = 0_f32;
        for channel in channels {
            let load = f64::from(channel.volume_m3) * f64::from(channel.concentration_kg_m3[i]);
            *class_mass += load;
            moment += load * f64::from(channel.diameter_ft[i]);
            diameter_ft = diameter_ft.max(channel.diameter_ft[i]);
        }
        if *class_mass > 0. {
            diameter_ft = (moment / *class_mass) as f32;
        }
        diameter_mm[i] = diameter_ft * (1000. / 3.281);
    }
    let total: f64 = mass.iter().sum();
    PondSediment {
        concentration_mg_l: if volume_m3 > 0. {
            (total / f64::from(volume_m3) * 1000.) as f32
        } else {
            0.
        },
        fraction: mass.map(|m| if total > 0. { (m / total) as f32 } else { 0. }),
        diameter_mm,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn channel_order_preserves_clay_and_sand_loads() {
        let clay = ChannelSediment {
            volume_m3: 100.,
            concentration_kg_m3: [1., 0., 0., 0., 0.],
            diameter_ft: [0.001; 5],
        };
        let sand = ChannelSediment {
            concentration_kg_m3: [0., 0., 0., 0., 1.],
            diameter_ft: [0.003; 5],
            ..clay
        };
        for channels in [[clay, sand], [sand, clay]] {
            let mix = channel_sediment_inflow(&channels, 200.);
            assert_eq!(mix.concentration_mg_l, 1000.);
            assert_eq!(mix.fraction, [0.5, 0., 0., 0., 0.5]);
            assert_eq!(mix.diameter_mm[0], 0.001 * (1000. / 3.281));
            assert_eq!(mix.diameter_mm[4], 0.003 * (1000. / 3.281));
        }
        let third = ChannelSediment {
            volume_m3: 50.,
            concentration_kg_m3: [2., 0., 0., 0., 0.],
            ..sand
        };
        let mix = channel_sediment_inflow(&[clay, sand, third], 250.);
        assert_eq!(mix.concentration_mg_l, 1200.);
        assert_eq!(mix.fraction, [2. / 3., 0., 0., 0., 1. / 3.]);
        assert!((mix.diameter_mm[0] - 0.002 * (1000. / 3.281)).abs() < 1e-6);
        let clear = ChannelSediment {
            concentration_kg_m3: [0.; 5],
            ..third
        };
        let mix = channel_sediment_inflow(&[clear], clear.volume_m3);
        assert_eq!(mix.concentration_mg_l, 0.);
        assert_eq!(mix.fraction, [0.; 5]);
        assert_eq!(mix.diameter_mm, [0.003 * (1000. / 3.281); 5]);
    }
}
