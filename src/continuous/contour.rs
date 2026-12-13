//! A representative graded furrow collecting uniform excess from a single OFE.
//! Forest CONRUN, TFAIL, RDAT and XINFLO use row length and grade for routing.
use crate::event;
use openwepp_input_contract::parsers::management::ContourScenario;

#[derive(Clone, Copy)]
pub(super) struct Contour {
    pub(super) grade: f32,
    pub(super) length: f32,
    pub(super) spacing: f32,
    pub(super) field_grade: f32,
    height: f32,
    active_days: Option<(usize, usize)>,
}

type PlaneRunoff = (Vec<event::Row>, f32, f32);
type RoutingError = Box<dyn std::error::Error>;

pub(super) struct RoutedRow {
    pub(super) surface: event::Surface,
    pub(super) runoff: PlaneRunoff,
    pub(super) next_spacing: f32,
}

impl Contour {
    pub(super) fn new(input: &ContourScenario, field_grade: f32) -> Result<Self, &'static str> {
        let row = Self {
            grade: input.cntslp as f32,
            length: input.rowlen as f32,
            spacing: input.rowspc as f32,
            height: input.rdghgt as f32,
            active_days: input.active_days,
            field_grade,
        };
        if [row.grade, row.length, row.spacing, row.height]
            .iter()
            .any(|v| !v.is_finite() || *v <= 0.)
        {
            return Err(
                "graded contour requires positive grade, row length, spacing and ridge height",
            );
        }
        Ok(row)
    }

    // Forest CONTIN includes CNTEND even when the log announces
    // deactivation on that date. Evaluate the schedule afresh each day.
    pub(super) fn active(self, day: usize) -> bool {
        self.active_days
            .is_none_or(|(start, end)| (start..=end).contains(&day))
    }

    /// Route a representative row and test its peak against the crest. The
    /// caller uses the downslope profile if the ridge fails.
    pub(super) fn route(
        self,
        surface: &event::Surface,
        mut origin: f64,
        melt: bool,
        solve: impl FnOnce(f32, f32) -> Result<PlaneRunoff, RoutingError>,
    ) -> Result<Option<RoutedRow>, RoutingError> {
        // RDAT uses row grade and length with the friction already
        // computed by FRCFAC from the entering rill geometry.
        let row = event::Surface {
            slope: self.grade,
            length_m: self.length,
            ..*surface
        };
        let bankfull = self.bankfull_rate(&row);
        if bankfull <= 0. {
            return Ok(None);
        }
        let alpha = event::alpha(&row);
        let runoff = solve(self.length, alpha)?;
        let forcing = event::PeakForcing {
            alpha,
            length: self.length,
            local_length: self.length,
            storm: runoff.1,
            surplus: 0.,
            rain_duration: 0.,
        };
        let (peak, _) = forcing.solve(
            &runoff.0,
            melt || event::multiple_ponds(&runoff.0),
            0.,
            &mut origin,
        );
        Ok((peak < bankfull).then_some(RoutedRow {
            surface: row,
            // XINFLO installs row spacing only on a runoff event.
            next_spacing: if runoff.2 > 0. {
                self.spacing
            } else {
                surface.rill_spacing_m
            },
            runoff,
        }))
    }

    /// Bankfull triangular section on a tilted field. At the downslope crest,
    /// Q = A * sqrt(8 g R S / f). Dividing by row catchment area gives m/s.
    pub(super) fn bankfull_rate(self, surface: &event::Surface) -> f32 {
        let row_angle = (2. * self.height / self.spacing).atan();
        let field_angle = self.field_grade.atan();
        if self.grade >= self.field_grade || row_angle <= field_angle {
            return 0.;
        }
        let lower = row_angle - field_angle;
        let upper = row_angle + field_angle;
        let side = self.height.hypot(0.5 * self.spacing);
        let depth = side * lower.sin();
        let section = 0.5 * depth.powi(2) * (1. / lower.tan() + 1. / upper.tan());
        let wetted = side + depth / upper.sin();
        let friction = if surface.rill_width_m >= surface.rill_spacing_m {
            8. * 9.807 * surface.slope / event::alpha(surface).powi(2)
        } else {
            let live = if surface.max_height_m > 0. {
                surface.canopy_height_m / surface.max_height_m * surface.max_live_friction
            } else {
                0.
            };
            1.11 + 4.5 * surface.rill_cover.powf(1.5544) + live
        };
        section * (8. * 9.807 * self.grade * section / (friction * wetted)).sqrt()
            / (self.length * self.spacing)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn contour_window_includes_both_endpoints() {
        let row = Contour {
            grade: 0.005,
            length: 20.,
            spacing: 1.,
            height: 0.1,
            field_grade: 0.09,
            active_days: Some((60, 180)),
        };
        assert!(!row.active(59));
        assert!(row.active(60));
        assert!(row.active(180));
        assert!(!row.active(181));
        assert!(
            Contour {
                active_days: Some((366, 366)),
                ..row
            }
            .active(366)
        );
        assert!(
            Contour {
                active_days: None,
                ..row
            }
            .active(1)
        );
    }

    #[test]
    fn conrun_uses_entering_spacing_before_xinflo_installs_the_row() {
        let row = Contour {
            grade: 0.005,
            length: 20.,
            spacing: 0.75,
            height: 0.30,
            active_days: None,
            field_grade: 0.094575,
        };
        let mut field = event::Surface {
            canopy_height_m: 0.,
            initial_roughness_m: 0.02,
            interrill_cover: 0.,
            max_height_m: 0.,
            max_live_friction: 0.,
            rill_cover: 0.,
            rill_spacing_m: 1.,
            rill_width_m: 0.15,
            roughness_m: 0.02,
            length_m: 135.9,
            slope: row.field_grade,
        };
        let route = |surface: &event::Surface, depth: f32| {
            row.route(surface, 0., false, |length, alpha| {
                assert_eq!(length, row.length);
                assert_eq!(
                    alpha,
                    event::alpha(&event::Surface {
                        slope: row.grade,
                        ..*surface
                    })
                );
                Ok((
                    vec![
                        event::Row::default(),
                        event::Row {
                            time: 1800.,
                            excess: depth,
                            ..event::Row::default()
                        },
                    ],
                    depth,
                    depth,
                ))
            })
            .unwrap()
            .unwrap()
        };
        assert_eq!(route(&field, 0.).next_spacing, field.rill_spacing_m);
        let first = route(&field, 0.056);
        assert_eq!(first.next_spacing, row.spacing);
        field.rill_spacing_m = first.next_spacing;
        let later = route(&field, 0.056);
        assert!(event::alpha(&later.surface) > event::alpha(&first.surface));
    }

    #[test]
    fn triangular_furrow_capacity_responds_to_ridge_and_grade() {
        let row = Contour {
            grade: 0.005,
            length: 20.,
            spacing: 1.,
            height: 0.1,
            active_days: None,
            field_grade: 0.09,
        };
        let surface = event::Surface {
            canopy_height_m: 0.,
            initial_roughness_m: 0.02,
            interrill_cover: 0.,
            max_height_m: 0.,
            max_live_friction: 0.,
            rill_cover: 0.,
            rill_spacing_m: 1.,
            rill_width_m: 0.15,
            roughness_m: 0.02,
            length_m: 20.,
            slope: row.grade,
        };
        let rate = row.bankfull_rate(&surface);
        assert!(rate > 0.);
        // A sustained input below bankfull uses the row. Overtopping routes
        // the full event downslope, with the original input available to solve.
        for (input_rate, held) in [(rate * 0.5, true), (rate * 2., false)] {
            let depth = input_rate * 3600.;
            let selected = row
                .route(&surface, 0., false, |length, _alpha| {
                    assert_eq!(length, row.length);
                    Ok((
                        vec![
                            event::Row::default(),
                            event::Row {
                                time: 3600.,
                                excess: depth,
                                ..event::Row::default()
                            },
                        ],
                        depth,
                        depth,
                    ))
                })
                .unwrap();
            assert_eq!(selected.is_some(), held);
        }
        // Same cross-section conveys the same m3/s. Doubling its contributing
        // length halves its limiting depth rate.
        assert_eq!(
            Contour { length: 40., ..row }.bankfull_rate(&surface),
            rate / 2.
        );
        assert!(
            Contour {
                height: 0.15,
                ..row
            }
            .bankfull_rate(&surface)
                > rate
        );
        assert_eq!(
            Contour {
                field_grade: 0.2,
                ..row
            }
            .bankfull_rate(&surface),
            0.
        );
        assert_eq!(
            Contour {
                field_grade: row.grade,
                ..row
            }
            .bankfull_rate(&surface),
            0.
        );
    }
}
