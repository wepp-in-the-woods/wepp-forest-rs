//! Forest src/wshtc.for (C. Baffaut and Ascough II), unimpounded MC4.
//! WSHDRV resets HTCC daily and calls WSHRUN only above 0.001 m³ before
//! routing. Its independent unit 65 print limit is 0.005 m³ after routing.
//! The basis for these two historical reporting limits is undocumented.
const WSHRUN_LIMIT_M3: f32 = 0.001;
const TC_OUT_LIMIT_M3: f32 = 0.005;

pub(super) fn report_outlet(routed_m3: f32) -> bool {
    routed_m3 > TC_OUT_LIMIT_M3
}

#[derive(Default, Clone, Copy)]
pub(super) struct Path {
    pub hours: f32,
    hill_hours: f32,
    length_m: f32,
    slope: f32,
    roughness: f32,
}

impl Path {
    pub(super) fn reach(
        length_m: f32,
        slope: f32,
        roughness: f32,
        volume_m3: f32,
        duration_s: f32,
        [left, right, top]: [f32; 3],
        parents: [Option<Self>; 3],
    ) -> Self {
        if volume_m3 <= WSHRUN_LIMIT_M3 {
            return Self::default();
        }
        // WSHTC uses strict comparisons, left, top, right, then the
        // two side hills. First-order reaches also admit a top hill.
        let mut path = Self::default();
        let first = parents.iter().all(Option::is_none);
        for parent in parents.into_iter().flatten() {
            if parent.hours > path.hours {
                path = parent;
            }
        }
        let hill = if first {
            left.max(top).max(right)
        } else {
            left.max(right)
        };
        if hill > path.hours {
            path = Self {
                hill_hours: hill,
                ..Self::default()
            };
        }
        let length = length_m + path.length_m;
        let weighted = |upstream: f32, local: f32| {
            if path.length_m == 0. {
                local
            } else {
                (path.length_m * upstream + length_m * local) / length
            }
        };
        let slope = weighted(path.slope, slope);
        let roughness = weighted(path.roughness, roughness);
        let mean_m3_s = volume_m3 / duration_s;
        // WSHTC's empirical channel travel time in hours, length in km.
        let channel_hours = 0.4 * length * 1.0e-3 * roughness.powf(0.75)
            / (mean_m3_s.powf(0.25) * slope.powf(0.375));
        Self {
            hours: channel_hours + path.hill_hours,
            hill_hours: path.hill_hours,
            length_m: length,
            slope,
            roughness,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pre_routing_calculation_and_outlet_print_limits_are_independent() {
        let v = WSHRUN_LIMIT_M3;
        for volume in [v.next_down(), v, v.next_up()] {
            let path = Path::reach(100., 0.02, 0.04, volume, 600., [0.; 3], [None; 3]);
            assert_eq!(path.hours > 0., volume > v);
            assert!(!report_outlet(volume));
        }
        let v = TC_OUT_LIMIT_M3;
        assert!(!report_outlet(v.next_down()));
        assert!(!report_outlet(v));
        assert!(report_outlet(v.next_up()));
    }

    #[test]
    fn m4_day_30_hill_and_channel_travel_time() {
        // Forest b96bfced WSHTC on the same pre-routing inputs, element 4.
        let path = Path::reach(
            894.,
            0.019934835,
            0.04,
            532.491,
            43200.,
            [0., 0.5066932, 0.],
            [None; 3],
        );
        let expected = 0.92344797_f32;
        assert!((path.hours - expected).abs() <= f32::EPSILON);
    }

    #[test]
    fn extend_the_winning_path_or_restart_at_a_side_hill() {
        let head = Path::reach(100., 0.04, 0.05, 600., 600., [0., 0., 1.], [None; 3]);
        let other = Path {
            length_m: 200.,
            ..head
        };
        let branch = |side| {
            Path::reach(
                300.,
                0.02,
                0.03,
                600.,
                600.,
                [side, 0., 0.],
                [Some(head), Some(other), None],
            )
        };
        assert_eq!(branch(head.hours.next_down()).length_m, 400.);
        let path = branch(head.hours);
        assert_eq!(path.length_m, 400.);
        assert_eq!(path.hill_hours, 1.);
        assert_eq!(path.slope, 0.025);
        assert_eq!(path.roughness, 0.035);
        let restart = branch(head.hours.next_up());
        assert_eq!(restart.length_m, 300.);
        assert_eq!(restart.hill_hours, head.hours.next_up());
    }
}
