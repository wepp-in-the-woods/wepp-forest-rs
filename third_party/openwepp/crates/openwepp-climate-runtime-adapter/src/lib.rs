// Modified by Roger Lew for WEPP-Forest, December 2026. Derived from openWEPP ce22bcd (Apache-2.0).
#![allow(clippy::missing_errors_doc)]
#![allow(clippy::module_name_repetitions)]

//! Shared climate parser-to-runtime adapter logic consumed by hillslope and
//! watershed orchestrators.

use std::error::Error;
use std::fmt;

use openwepp_input_contract::parsers::climate::{
    BreakpointDay, ClimateDailyRecord, ClimateFile, NoBreakpointDay,
};

const CLIMATE_MIN_SUPPORTED_DATVER: f64 = 4.0;
const MAX_BREAKPOINTS_PER_DAY: usize = 1_500;
const CLIGEN_POLICY_ICLIG: i32 = 1;
const CLIGEN_LEGACY_OVERRIDE_ICLIG: i32 = 0;
const DATVER_ZERO_TOLERANCE: f64 = 1e-9;
const HOURS_TO_SECONDS: f64 = 3_600.0;
const MILLIMETERS_TO_METERS: f64 = 0.001;
// Legacy WEPP iclig=1 behavior for datver>=4.0 applies ip*=0.70.
// Provenance: /workdir/wepp-forest_260430_baseline/src/stmget.for:176-183
// and CLIM01 detailed spec P1 (openWEPP climate model detailed specification).
const CLIGEN_V4_IP_CORRECTION_FACTOR: f64 = 0.70;
const MAX_STORM_DURATION_HOURS: f64 = 23.999;
const DISAG_DEFAULT_INTERVAL_COUNT: usize = 11;
const DISAG_MIN_INTERVAL_SECONDS: f64 = 300.0;
const DISAG_MIN_TIMEP: f64 = 0.01;
const DISAG_MAX_TIMEP: f64 = 0.99;
const DISAG_MAX_IP: f64 = 60.0;
const DISAG_EQROOT_SOLVER_TOLERANCE: f64 = 0.59e-6;
const DISAG_CLOSURE_TOLERANCE: f64 = 1e-9;

/// Immutable climate runtime request built from parser output.
#[derive(Debug, Clone, PartialEq)]
pub struct SharedClimateRuntimeRequest {
    pub datver: f64,
    pub iclig: i32,
    pub itemp: i32,
    pub ibrkpt: i32,
    pub iwind: i32,
    pub station_id: String,
    pub daily_forcing: Vec<SharedClimateDailyForcing>,
}

/// Runtime daily forcing variants consumed by orchestrator boundaries.
#[derive(Debug, Clone, PartialEq)]
pub enum SharedClimateDailyForcing {
    NoBreakpoint(SharedNoBreakpointForcing),
    Breakpoint(SharedBreakpointForcing),
}

/// Runtime forcing row for `ibrkpt=0`.
#[derive(Debug, Clone, PartialEq)]
pub struct SharedNoBreakpointForcing {
    pub day: i32,
    pub mon: i32,
    pub year: i32,
    pub prcp: f64,
    pub stmdur: f64,
    pub timep: f64,
    pub ip: f64,
    pub ninten: usize,
    pub avrint: f64,
    pub mxint: f64,
    /// STMGET storm peak before DISAG averages rainfall into intervals (m/s).
    pub stmget_peak_m_s: f32,
    pub timem: Vec<f64>,
    pub intsty: Vec<f64>,
    pub tmax: f64,
    pub tmin: f64,
    pub rad: f64,
    pub vwind: f64,
    pub wind: f64,
    pub tdpt: f64,
}

/// Runtime forcing row for `ibrkpt=1`.
#[derive(Debug, Clone, PartialEq)]
pub struct SharedBreakpointForcing {
    pub day: i32,
    pub mon: i32,
    pub year: i32,
    pub nbrkpt: usize,
    pub stmstr: f64,
    pub prcp: f64,
    pub stmdur: f64,
    pub mxint: f64,
    pub timem: Vec<f64>,
    pub intsty: Vec<f64>,
    pub tmax: f64,
    pub tmin: f64,
    pub rad: f64,
    pub vwind: f64,
    pub wind: f64,
    pub tdpt: f64,
}

/// Typed climate runtime seam failures.
#[derive(Debug, Clone, PartialEq)]
pub enum SharedClimateRuntimeInputError {
    UnsupportedDatver {
        datver: f64,
    },
    UnsupportedItemp {
        itemp: i32,
    },
    EmptyDailyRecords,
    DayIndexOutOfRange {
        day_index: usize,
        available: usize,
    },
    NonFiniteField {
        field: &'static str,
        value: f64,
    },
    NegativeField {
        field: &'static str,
        value: f64,
    },
    PositivePrecipWithNonPositiveDuration {
        prcp: f64,
        stmdur: f64,
    },
    EmptyBreakpointSeries,
    NonMonotoneBreakpointTime {
        previous_s: f64,
        current_s: f64,
    },
    BreakpointCardinalityPolicyExceeded {
        value: usize,
        max: usize,
    },
    BreakpointCountOutOfRange {
        value: usize,
    },
    DisaggregationTimeNotStrictlyIncreasing {
        previous_s: f64,
        current_s: f64,
    },
    DisaggregationRootSolveDomain {
        a: f64,
    },
    DisaggregationRootSolveNonConvergent {
        a: f64,
    },
    DisaggregationClosureResidual {
        expected_prcp_m: f64,
        reconstructed_prcp_m: f64,
    },
    MissingRuntimeContextSymbol {
        symbol: String,
    },
    RuntimeContextSymbolOutOfRange {
        symbol: String,
        value: f64,
        allowed: &'static str,
    },
    InvalidCalendarDate {
        day: i32,
        mon: i32,
        year: i32,
    },
}

impl SharedClimateRuntimeInputError {
    #[must_use]
    pub const fn code(&self) -> &'static str {
        match self {
            Self::UnsupportedDatver { .. } => "CLIM-RUNTIME-E-001",
            Self::UnsupportedItemp { .. } => "CLIM-RUNTIME-E-002",
            Self::EmptyDailyRecords => "CLIM-RUNTIME-E-003",
            Self::DayIndexOutOfRange { .. } => "CLIM-RUNTIME-E-004",
            Self::NonFiniteField { .. } => "CLIM-RUNTIME-E-005",
            Self::NegativeField { .. } => "CLIM-RUNTIME-E-006",
            Self::PositivePrecipWithNonPositiveDuration { .. } => "CLIM-RUNTIME-E-007",
            Self::EmptyBreakpointSeries => "CLIM-RUNTIME-E-008",
            Self::NonMonotoneBreakpointTime { .. } => "CLIM-RUNTIME-E-009",
            // CLIM-RUNTIME-E-010 is intentionally retired by CLIM15 because
            // no reachable guard path can emit it under strict monotonic-time
            // policy.
            Self::BreakpointCardinalityPolicyExceeded { .. } => "CLIM-RUNTIME-E-011",
            Self::BreakpointCountOutOfRange { .. } => "CLIM-RUNTIME-E-011",
            Self::DisaggregationTimeNotStrictlyIncreasing { .. } => "CLIM-RUNTIME-E-012",
            Self::DisaggregationRootSolveDomain { .. } => "CLIM-RUNTIME-E-013",
            Self::DisaggregationRootSolveNonConvergent { .. } => "CLIM-RUNTIME-E-014",
            Self::DisaggregationClosureResidual { .. } => "CLIM-RUNTIME-E-015",
            Self::MissingRuntimeContextSymbol { .. } => "CLIM-RUNTIME-E-016",
            Self::RuntimeContextSymbolOutOfRange { .. } => "CLIM-RUNTIME-E-017",
            Self::InvalidCalendarDate { .. } => "CLIM-RUNTIME-E-018",
        }
    }
}

impl fmt::Display for SharedClimateRuntimeInputError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}: ", self.code())?;
        self.fmt_message(f)
    }
}

impl SharedClimateRuntimeInputError {
    fn fmt_message(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::UnsupportedDatver { datver } => write!(
                f,
                "unsupported climate datver {} (supports datver=0.0 override or datver>=4.0)",
                datver
            ),
            Self::UnsupportedItemp { itemp } => write!(
                f,
                "unsupported climate itemp {}; only continuous-daily itemp=1 is supported",
                itemp
            ),
            Self::EmptyDailyRecords => {
                f.write_str("climate parser output contains no daily forcing records")
            }
            Self::DayIndexOutOfRange {
                day_index,
                available,
            } => write!(
                f,
                "requested day index {} exceeds available climate records {}",
                day_index, available
            ),
            Self::NonFiniteField { field, value } => {
                write!(f, "non-finite climate field {}={}", field, value)
            }
            Self::NegativeField { field, value } => {
                write!(f, "negative climate field {}={}", field, value)
            }
            Self::PositivePrecipWithNonPositiveDuration { prcp, stmdur } => write!(
                f,
                "positive precipitation {} requires positive storm duration, got {}",
                prcp, stmdur
            ),
            Self::EmptyBreakpointSeries => {
                f.write_str("breakpoint forcing record contains zero breakpoint points")
            }
            Self::NonMonotoneBreakpointTime {
                previous_s,
                current_s,
            } => write!(
                f,
                "breakpoint timem must be strictly increasing ({} -> {})",
                previous_s, current_s
            ),
            Self::BreakpointCardinalityPolicyExceeded { value, max } => write!(
                f,
                "breakpoint count {} exceeds runtime policy max {}",
                value, max
            ),
            Self::BreakpointCountOutOfRange { value } => write!(
                f,
                "breakpoint count {} exceeds supported conversion range",
                value
            ),
            Self::DisaggregationTimeNotStrictlyIncreasing {
                previous_s,
                current_s,
            } => write!(
                f,
                "disaggregation time grid must be strictly increasing ({} -> {})",
                previous_s, current_s
            ),
            Self::DisaggregationRootSolveDomain { a } => {
                write!(f, "disaggregation root-solve domain invalid (a={})", a)
            }
            Self::DisaggregationRootSolveNonConvergent { a } => {
                write!(f, "disaggregation root solve failed to converge (a={})", a)
            }
            Self::DisaggregationClosureResidual {
                expected_prcp_m,
                reconstructed_prcp_m,
            } => write!(
                f,
                "disaggregation closure residual exceeded tolerance (expected={}, reconstructed={})",
                expected_prcp_m, reconstructed_prcp_m
            ),
            Self::MissingRuntimeContextSymbol { symbol } => write!(
                f,
                "missing required runtime context symbol {} for active winter forcing synthesis",
                symbol
            ),
            Self::RuntimeContextSymbolOutOfRange {
                symbol,
                value,
                allowed,
            } => write!(
                f,
                "runtime context symbol {}={} is out of domain (allowed {})",
                symbol, value, allowed
            ),
            Self::InvalidCalendarDate { day, mon, year } => write!(
                f,
                "invalid calendar date day={} mon={} year={}",
                day, mon, year
            ),
        }
    }
}

impl Error for SharedClimateRuntimeInputError {}

/// Build a shared climate runtime request from parser output.
pub fn build_climate_runtime_request(
    climate: &ClimateFile,
) -> Result<SharedClimateRuntimeRequest, SharedClimateRuntimeInputError> {
    build_with_iclig(climate, resolve_iclig(climate.datver)?)
}

/// Forest b96bfced INFILE uses the unadjusted CLIGEN peak for version 4 and later.
pub fn build_forest_climate_runtime_request(
    climate: &ClimateFile,
) -> Result<SharedClimateRuntimeRequest, SharedClimateRuntimeInputError> {
    let iclig = if climate.datver >= 4. {
        0
    } else {
        resolve_iclig(climate.datver)?
    };
    build_with_iclig(climate, iclig)
}

fn build_with_iclig(
    climate: &ClimateFile,
    iclig: i32,
) -> Result<SharedClimateRuntimeRequest, SharedClimateRuntimeInputError> {
    if climate.mode.itemp != 1 {
        return Err(SharedClimateRuntimeInputError::UnsupportedItemp {
            itemp: climate.mode.itemp,
        });
    }
    if climate.daily_records.is_empty() {
        return Err(SharedClimateRuntimeInputError::EmptyDailyRecords);
    }

    let mut daily_forcing = Vec::with_capacity(climate.daily_records.len());
    for record in &climate.daily_records {
        daily_forcing.push(adapt_daily_forcing(record, iclig)?);
    }

    Ok(SharedClimateRuntimeRequest {
        datver: climate.datver,
        iclig,
        itemp: climate.mode.itemp,
        ibrkpt: i32::from(climate.mode.breakpoint_enabled),
        iwind: climate.mode.iwind,
        station_id: climate.station_id.clone(),
        daily_forcing,
    })
}

/// Borrow one climate forcing day from a shared climate runtime request.
pub fn select_day_forcing(
    climate: &SharedClimateRuntimeRequest,
    day_index: usize,
) -> Result<&SharedClimateDailyForcing, SharedClimateRuntimeInputError> {
    climate
        .daily_forcing
        .get(day_index)
        .ok_or(SharedClimateRuntimeInputError::DayIndexOutOfRange {
            day_index,
            available: climate.daily_forcing.len(),
        })
}

fn adapt_daily_forcing(
    record: &ClimateDailyRecord,
    iclig: i32,
) -> Result<SharedClimateDailyForcing, SharedClimateRuntimeInputError> {
    match record {
        ClimateDailyRecord::NoBreakpoint(day) => Ok(SharedClimateDailyForcing::NoBreakpoint(
            adapt_no_breakpoint(day, iclig)?,
        )),
        ClimateDailyRecord::Breakpoint(day) => Ok(SharedClimateDailyForcing::Breakpoint(
            adapt_breakpoint(day)?,
        )),
    }
}

fn adapt_no_breakpoint(
    day: &NoBreakpointDay,
    iclig: i32,
) -> Result<SharedNoBreakpointForcing, SharedClimateRuntimeInputError> {
    require_non_negative("prcp", day.prcp)?;
    require_non_negative("stmdur", day.stmdur)?;
    require_non_negative("timep", day.timep)?;
    require_non_negative("ip", day.ip)?;
    require_finite("tmax", day.tmax)?;
    require_finite("tmin", day.tmin)?;
    require_finite("rad", day.rad)?;
    require_finite("vwind", day.vwind)?;
    require_finite("wind", day.wind)?;
    require_finite("tdpt", day.tdpt)?;

    let prcp = day.prcp * MILLIMETERS_TO_METERS;
    let stmdur_h = day.stmdur.min(MAX_STORM_DURATION_HOURS);
    let stmdur = stmdur_h * HOURS_TO_SECONDS;
    if prcp > 0.0 && stmdur <= 0.0 {
        return Err(
            SharedClimateRuntimeInputError::PositivePrecipWithNonPositiveDuration { prcp, stmdur },
        );
    }

    let ip = if iclig == CLIGEN_POLICY_ICLIG {
        day.ip * CLIGEN_V4_IP_CORRECTION_FACTOR
    } else {
        day.ip
    };
    let event_shape = build_no_breakpoint_event_shape(prcp, stmdur, day.timep, ip)?;

    Ok(SharedNoBreakpointForcing {
        day: day.day,
        mon: day.mon,
        year: day.year,
        prcp,
        stmdur,
        timep: event_shape.timep,
        ip: event_shape.ip,
        ninten: event_shape.ninten,
        avrint: event_shape.avrint,
        mxint: event_shape.mxint,
        stmget_peak_m_s: if stmdur_h > 0. {
            ip as f32 * ((day.prcp as f32 * 0.001) / (stmdur_h as f32 * 3600.))
        } else {
            0.
        },
        timem: event_shape.timem,
        intsty: event_shape.intsty,
        tmax: day.tmax,
        tmin: day.tmin,
        rad: day.rad,
        vwind: day.vwind,
        wind: day.wind,
        tdpt: day.tdpt,
    })
}

fn adapt_breakpoint(
    day: &BreakpointDay,
) -> Result<SharedBreakpointForcing, SharedClimateRuntimeInputError> {
    require_finite("tmax", day.tmax)?;
    require_finite("tmin", day.tmin)?;
    require_finite("rad", day.rad)?;
    require_finite("vwind", day.vwind)?;
    require_finite("wind", day.wind)?;
    require_finite("tdpt", day.tdpt)?;

    if day.breakpoints.is_empty() {
        if day.nbrkpt == 0 {
            return Ok(SharedBreakpointForcing {
                day: day.day,
                mon: day.mon,
                year: day.year,
                nbrkpt: day.nbrkpt,
                stmstr: 0.0,
                prcp: 0.0,
                stmdur: 0.0,
                mxint: 0.0,
                timem: Vec::new(),
                intsty: Vec::new(),
                tmax: day.tmax,
                tmin: day.tmin,
                rad: day.rad,
                vwind: day.vwind,
                wind: day.wind,
                tdpt: day.tdpt,
            });
        }
        return Err(SharedClimateRuntimeInputError::EmptyBreakpointSeries);
    }
    let effective_breakpoint_count = day.nbrkpt.max(day.breakpoints.len());
    if effective_breakpoint_count > MAX_BREAKPOINTS_PER_DAY {
        return Err(
            SharedClimateRuntimeInputError::BreakpointCardinalityPolicyExceeded {
                value: effective_breakpoint_count,
                max: MAX_BREAKPOINTS_PER_DAY,
            },
        );
    }

    let stmstr = day
        .breakpoints
        .first()
        .map(|point| point.timem)
        .ok_or(SharedClimateRuntimeInputError::EmptyBreakpointSeries)?;

    let mut timem = Vec::with_capacity(day.breakpoints.len());
    let mut pptcum = Vec::with_capacity(day.breakpoints.len());
    for point in &day.breakpoints {
        require_non_negative("timem", point.timem)?;
        require_non_negative("pptcum", point.pptcum)?;
        timem.push((point.timem - stmstr) * HOURS_TO_SECONDS);
        pptcum.push(point.pptcum * MILLIMETERS_TO_METERS);
    }

    let mut intsty = vec![0.0; timem.len()];
    let mut stmdur = 0.0;
    let mut mxint = 0.0;
    for index in 1..timem.len() {
        let previous_time = timem[index - 1];
        let current_time = timem[index];
        if current_time <= previous_time {
            return Err(SharedClimateRuntimeInputError::NonMonotoneBreakpointTime {
                previous_s: previous_time,
                current_s: current_time,
            });
        }

        let drain = pptcum[index] - pptcum[index - 1];
        if drain < 0.0 {
            return Err(SharedClimateRuntimeInputError::NegativeField {
                field: "drain",
                value: drain,
            });
        }

        let delta_time_s = current_time - previous_time;
        let intensity = if drain == 0.0 {
            0.0
        } else {
            drain / delta_time_s
        };
        intsty[index - 1] = intensity;
        stmdur += delta_time_s;
        if intensity > mxint {
            mxint = intensity;
        }
    }

    let prcp = *pptcum
        .last()
        .ok_or(SharedClimateRuntimeInputError::EmptyBreakpointSeries)?;
    if prcp > 0.0 && stmdur <= 0.0 {
        return Err(
            SharedClimateRuntimeInputError::PositivePrecipWithNonPositiveDuration { prcp, stmdur },
        );
    }

    Ok(SharedBreakpointForcing {
        day: day.day,
        mon: day.mon,
        year: day.year,
        nbrkpt: day.nbrkpt,
        stmstr,
        prcp,
        stmdur,
        mxint,
        timem,
        intsty,
        tmax: day.tmax,
        tmin: day.tmin,
        rad: day.rad,
        vwind: day.vwind,
        wind: day.wind,
        tdpt: day.tdpt,
    })
}

/// Forest DISAG/CONST/DBLEX with default REAL rounding. The root iteration
/// inside EQROOT is double precision, with REAL input and output.
pub fn forest_event_shape(
    depth: f32,
    duration: f32,
    timep: f32,
    ip: f32,
) -> Result<Vec<(f32, f32)>, SharedClimateRuntimeInputError> {
    if duration <= 0. || depth <= 0. {
        return Ok(Vec::new());
    }
    let mut shape = relative_shape(duration, timep, ip, 10)?;
    for (end, rate) in &mut shape {
        *end *= duration;
        *rate = *rate * depth / duration;
    }
    Ok(shape)
}

/// Forest src/disag.for, cases 3 and 4. All depths are metres, times
/// seconds and rates m/s. The application starts at the storm origin.
pub fn forest_sprinkler_shape(
    rain: f32,
    storm: f32,
    timep: f32,
    ip: f32,
    irrigation: f32,
    rate: f32,
) -> Result<Vec<(f32, f32)>, SharedClimateRuntimeInputError> {
    for (field, value) in [
        ("rain", rain),
        ("storm", storm),
        ("irrigation", irrigation),
        ("rate", rate),
    ] {
        require_non_negative(field, value.into())?;
    }
    if rain > 0. && storm == 0. {
        return Err(
            SharedClimateRuntimeInputError::PositivePrecipWithNonPositiveDuration {
                prcp: rain.into(),
                stmdur: 0.,
            },
        );
    }
    if irrigation == 0. {
        return forest_event_shape(rain, storm, timep, ip);
    }
    let applied = irrigation / rate;
    require_finite("sprinkler duration", applied.into())?;
    if rain == 0. {
        return forest_event_shape(irrigation, applied, 1., 1.);
    }
    let total = rain + irrigation;
    let duration = storm.max(applied);
    let average = total / duration;
    let mut shape = relative_shape(storm, timep, ip, if applied > storm { 9 } else { 10 })?;
    let mut start = 0.;
    for (end, intensity) in &mut shape {
        let overlap_rate = if *end * storm <= applied {
            rate
        } else if start * storm < applied {
            rate * (applied - start * storm) / (*end - start) / storm
        } else {
            0.
        };
        // Normalize even the rain-only tail against the combined mean.
        let relative = (*intensity * (rain / storm) + overlap_rate) / average;
        *intensity = relative * total / duration;
        start = *end;
        if applied > storm {
            *end = *end * storm / applied;
        }
        *end *= duration;
    }
    if applied > storm {
        shape.push((applied, (rate / average) * total / duration));
    }
    Ok(shape)
}

// EQROOT uses a quadratic Taylor approximation for inverse peak
// ratios from this value to unity (Forest src/eqroot.for).
const EQROOT_TAYLOR_MIN: f64 = 0.999;

fn relative_shape(
    duration: f32,
    timep: f32,
    ip: f32,
    intervals: usize,
) -> Result<Vec<(f32, f32)>, SharedClimateRuntimeInputError> {
    let peak = ip.clamp(1., 60.);
    let tp = if timep <= 0. { 0.01 } else { timep.min(0.99) };
    // Keep EQROOT's existing Taylor domain. In this range cancellation
    // in DBLEX affects both the root and the interval widths.
    let inverse_peak = 1. / peak;
    let taylor = inverse_peak >= EQROOT_TAYLOR_MIN as f32;
    let u = if taylor {
        solve_eqroot(1. / f64::from(peak))?
    } else {
        f64::from(forest_eqroot(inverse_peak)?)
    };
    for n in (2..=intervals).rev() {
        let df = 1. / n as f32;
        let mut fq = 0.;
        let mut prev = 0.;
        let mut prev_exact = 0.;
        let mut shape = Vec::with_capacity(n);
        for i in 1..=n {
            fq += df;
            let (end, rate) = if peak == 1. {
                (fq, 1.)
            } else if taylor {
                // A rounded endpoint error is amplified by the reciprocal
                // width. Round only after both time and rate are known.
                let fraction = i as f64 / n as f64;
                let peak = f64::from(peak);
                let tp = f64::from(tp);
                let end = if i == n {
                    1.
                } else if fraction <= tp {
                    let b = u / tp;
                    (1. + b * fraction / (peak * (-u).exp())).ln() / b
                } else {
                    let d = u / (1. - tp);
                    tp - (1. - d * (fraction - tp) / peak).ln() / d
                };
                let rate = (1. / n as f64) / (end - prev_exact);
                prev_exact = end;
                (end as f32, rate as f32)
            } else {
                let u = u as f32;
                // The dated Forest build evaluates logf and expf in double
                // and rounds their results back to REAL (portable_math.c).
                let b = u / tp;
                let a = peak * f64::from(-u).exp() as f32;
                let d = u / (1. - tp);
                let end = if i == n {
                    1.
                } else if fq <= tp {
                    (1. / b) * f64::from(1. + (b / a) * fq).ln() as f32
                } else {
                    tp - (1. / d) * f64::from(1. - (d / peak) * (fq - tp)).ln() as f32
                };
                (end, df / (end - prev))
            };
            if end * duration - prev * duration < 300. {
                break;
            }
            shape.push((end, rate));
            prev = end;
        }
        if shape.len() == n {
            return Ok(shape);
        }
    }
    Ok(vec![(1., 1.)])
}

#[allow(clippy::similar_names)]
fn build_no_breakpoint_event_shape(
    prcp_m: f64,
    stmdur_s: f64,
    timep: f64,
    ip: f64,
) -> Result<DisaggregatedEventShape, SharedClimateRuntimeInputError> {
    if prcp_m <= 0.0 || stmdur_s <= 0.0 {
        return Ok(DisaggregatedEventShape {
            timep,
            ip,
            ninten: 0,
            avrint: 0.0,
            mxint: 0.0,
            timem: Vec::new(),
            intsty: Vec::new(),
        });
    }

    let mut resolved_ip = ip.max(1.0);
    let mut resolved_timep = timep;
    if resolved_timep > 1.0 || (resolved_ip - 1.0).abs() <= 1e-12 {
        resolved_timep = 1.0;
    } else if resolved_timep <= 0.0 {
        resolved_timep = DISAG_MIN_TIMEP;
    }

    let (timedl, intdl) = build_disaggregation_shape(resolved_timep, resolved_ip, stmdur_s)?;
    let ninten = timedl.len();
    let avrint = prcp_m / stmdur_s;
    let mut timem = Vec::with_capacity(ninten);
    let mut intsty = Vec::with_capacity(ninten);
    for (t, i) in timedl.iter().zip(intdl.iter()) {
        timem.push(*t * stmdur_s);
        intsty.push(*i * prcp_m / stmdur_s);
    }

    for index in 1..timem.len() {
        let previous = timem[index - 1];
        let current = timem[index];
        if current <= previous {
            return Err(
                SharedClimateRuntimeInputError::DisaggregationTimeNotStrictlyIncreasing {
                    previous_s: previous,
                    current_s: current,
                },
            );
        }
    }

    let reconstructed_prcp_m = timem
        .windows(2)
        .zip(intsty.iter())
        .map(|(window, intensity)| (window[1] - window[0]) * *intensity)
        .sum::<f64>();
    if (reconstructed_prcp_m - prcp_m).abs() > DISAG_CLOSURE_TOLERANCE {
        return Err(
            SharedClimateRuntimeInputError::DisaggregationClosureResidual {
                expected_prcp_m: prcp_m,
                reconstructed_prcp_m,
            },
        );
    }

    let mxint = intsty.iter().copied().fold(0.0, f64::max);
    resolved_ip = resolved_ip.min(DISAG_MAX_IP);
    resolved_timep = resolved_timep.min(DISAG_MAX_TIMEP);

    Ok(DisaggregatedEventShape {
        timep: resolved_timep,
        ip: resolved_ip,
        ninten,
        avrint,
        mxint,
        timem,
        intsty,
    })
}

fn build_disaggregation_shape(
    timep: f64,
    ip: f64,
    duration_s: f64,
) -> Result<(Vec<f64>, Vec<f64>), SharedClimateRuntimeInputError> {
    let mut ninten = DISAG_DEFAULT_INTERVAL_COUNT;
    loop {
        if ninten <= 2 {
            return Ok((vec![0.0, 1.0], vec![1.0, 0.0]));
        }

        let (timedl, mut intdl) = if timep >= 1.0 && ip <= 1.0 {
            build_const_shape(ninten)
        } else {
            build_dblex_shape(ninten, timep, ip)?
        };
        intdl[ninten - 1] = 0.0;

        let minimum_spacing_ok = timedl
            .windows(2)
            .all(|window| (window[1] - window[0]) * duration_s >= DISAG_MIN_INTERVAL_SECONDS);
        if minimum_spacing_ok {
            return Ok((timedl, intdl));
        }

        ninten -= 1;
    }
}

#[allow(clippy::cast_precision_loss)]
fn build_const_shape(ninten: usize) -> (Vec<f64>, Vec<f64>) {
    let deltfq = 1.0 / (ninten as f64 - 1.0);
    let mut timedl = vec![0.0; ninten];
    let mut intdl = vec![0.0; ninten];
    let mut fqx = 0.0;
    for index in 1..ninten {
        fqx += deltfq;
        timedl[index] = fqx;
        intdl[index - 1] = 1.0;
    }
    intdl[ninten - 1] = 0.0;
    (timedl, intdl)
}

#[allow(clippy::cast_precision_loss)]
fn build_dblex_shape(
    ninten: usize,
    timep: f64,
    ip: f64,
) -> Result<(Vec<f64>, Vec<f64>), SharedClimateRuntimeInputError> {
    let ip = ip.min(DISAG_MAX_IP);
    let timep = timep.min(DISAG_MAX_TIMEP);
    let u = solve_eqroot(1.0 / ip)?;
    let b = u / timep;
    let a = ip * (-u).exp();
    let d = u / (1.0 - timep);
    let deltfq = 1.0 / (ninten as f64 - 1.0);

    let mut timedl = vec![0.0; ninten];
    timedl[ninten - 1] = 1.0;
    let mut intdl = vec![0.0; ninten];

    let mut fqx = 0.0;
    for index in 0..(ninten - 1) {
        let next = index + 1;
        if index < ninten - 2 {
            fqx += deltfq;
            timedl[next] = if fqx <= timep {
                (1.0 / b) * (1.0 + (b / a) * fqx).ln()
            } else {
                timep - (1.0 / d) * (1.0 - (d / ip) * (fqx - timep)).ln()
            };
        }

        let denominator = timedl[next] - timedl[index];
        intdl[index] = if denominator > 0.0 {
            deltfq / denominator
        } else {
            deltfq / 0.00001
        };
    }
    intdl[ninten - 1] = 0.0;
    Ok((timedl, intdl))
}

// Forest src/eqroot.for, called by DBLEX outside its double-precision
// Taylor branch. A and the empirical starting expressions are REAL.
// Promoting A before testing 0.2 changes the seed at peak ratio 5.
// The solver can accept that seed without a single Newton update.
fn forest_eqroot(a: f32) -> Result<f32, SharedClimateRuntimeInputError> {
    debug_assert!(a > 0. && a < EQROOT_TAYLOR_MIN as f32);
    if a <= 0.06 {
        return Ok(1. / a);
    }
    let seed = if a <= 0.2 {
        1. / a
    } else if a <= 0.5 {
        0.968_732 / a - 1.550_98 * a + 0.431_653
    } else if a <= 0.94 {
        1.132_43 / a - 0.928_240 * a - 0.207_111
    } else {
        1.5 - (6. * a - 3.75).sqrt()
    };
    let tolerance = f64::from(DISAG_EQROOT_SOLVER_TOLERANCE as f32);
    Ok(iterate_eqroot(f64::from(a), f64::from(seed), tolerance)? as f32)
}

/// WEPP's EQROOT iteration for storm disaggregation and shaped channel inflow.
pub fn solve_eqroot(a: f64) -> Result<f64, SharedClimateRuntimeInputError> {
    if !(a > 0.0 && a <= 1.0) {
        return Err(SharedClimateRuntimeInputError::DisaggregationRootSolveDomain { a });
    }

    if a <= 0.06 {
        return Ok(1.0 / a);
    }
    if a >= 1.0 {
        return Ok(0.0);
    }
    if a >= EQROOT_TAYLOR_MIN {
        return Ok((3.0 / 2.0) - (6.0 * a - (15.0 / 4.0)).sqrt());
    }

    let u = if a <= 0.2 {
        1.0 / a
    } else if a <= 0.5 {
        (0.968_732 / a) - 1.550_98 * a + 0.431_653
    } else if a <= 0.94 {
        (1.132_43 / a) - 0.928_240 * a - 0.207_111
    } else {
        (3.0 / 2.0) - (6.0 * a - (15.0 / 4.0)).sqrt()
    };

    iterate_eqroot(a, u, DISAG_EQROOT_SOLVER_TOLERANCE)
}

#[allow(clippy::many_single_char_names)]
fn iterate_eqroot(
    a: f64,
    mut u: f64,
    tolerance: f64,
) -> Result<f64, SharedClimateRuntimeInputError> {
    for _ in 0..32 {
        let e = (-u).exp();
        let f = (1.0 - e) / u;
        let d = a - f;
        let tmp = ((u + 1.0) * f) - 1.0;
        let r = a / tmp;
        let s = if r <= 1.0 {
            (d / a).abs()
        } else {
            (d / tmp).abs()
        };
        if s < tolerance {
            return Ok(u);
        }

        u *= 1.0 + d / (e - f);
    }

    Err(SharedClimateRuntimeInputError::DisaggregationRootSolveNonConvergent { a })
}

fn require_finite(field: &'static str, value: f64) -> Result<(), SharedClimateRuntimeInputError> {
    if value.is_finite() {
        Ok(())
    } else {
        Err(SharedClimateRuntimeInputError::NonFiniteField { field, value })
    }
}

fn require_non_negative(
    field: &'static str,
    value: f64,
) -> Result<(), SharedClimateRuntimeInputError> {
    require_finite(field, value)?;
    if value < 0.0 {
        Err(SharedClimateRuntimeInputError::NegativeField { field, value })
    } else {
        Ok(())
    }
}

fn resolve_iclig(datver: f64) -> Result<i32, SharedClimateRuntimeInputError> {
    require_finite("datver", datver)?;
    if datver.abs() <= DATVER_ZERO_TOLERANCE {
        Ok(CLIGEN_LEGACY_OVERRIDE_ICLIG)
    } else if datver >= CLIMATE_MIN_SUPPORTED_DATVER {
        Ok(CLIGEN_POLICY_ICLIG)
    } else {
        Err(SharedClimateRuntimeInputError::UnsupportedDatver { datver })
    }
}

#[derive(Debug, Clone, PartialEq)]
struct DisaggregatedEventShape {
    timep: f64,
    ip: f64,
    ninten: usize,
    avrint: f64,
    mxint: f64,
    timem: Vec<f64>,
    intsty: Vec<f64>,
}

#[cfg(test)]
mod tests {
    use std::fmt::Write as _;

    use openwepp_input_contract::parsers::climate::{
        ClimateDailyRecord, CompatibilityOptions, ParserMode as ClimateParserMode,
        parse_climate_from_str,
    };

    use super::{
        SharedClimateDailyForcing, SharedClimateRuntimeInputError, build_climate_runtime_request,
    };

    #[test]
    fn sprinkler_stops_during_the_eighth_p2_interval() {
        let shape =
            super::forest_sprinkler_shape(0.0003, 26172., 0.01, 11.01, 0.025, 5e-6).unwrap();
        // Year 1 day 180. Corrected production DISAG, Forest 863e7d9f1.
        let native = [
            (515.251587, 5.06469314e-6),
            (829.495361, 5.10607470e-6),
            (1192.26221, 5.09188658e-6),
            (1621.32214, 5.07768891e-6),
            (2146.44653, 5.06347760e-6),
            (2823.44312, 5.04923719e-6),
            (3777.59814, 5.03493493e-6),
            (5408.66357, 3.76768639e-6),
            (26172., 1.60539393e-9),
        ];
        assert_eq!(shape.len(), native.len());
        for ((end, rate), (time, expected)) in shape.into_iter().zip(native) {
            assert!((end - time).abs() < 0.002, "{end} vs {time}");
            assert!(
                (rate - expected).abs() < expected * 2e-6,
                "{rate} vs {expected}"
            );
        }
    }

    #[test]
    fn sprinkler_depth_accounts_for_both_sources_once() {
        for (rain, storm, irrigation, peak) in [
            (0.0003, 26172., 0., 11.01),
            (0., 0., 0.025, 1.),
            (0.0003, 26172., 0.025, 11.01),
            (0.0003, 0.020 / 5e-6, 0.020, 1.),
            (0.0003, 3600., 0.030, 1.),
            (0.0003, 10000., 0.010, 1.),
            (0.002, 120., 0.001, 3.),
            (0., 0., 0., 1.),
        ] {
            let shape =
                super::forest_sprinkler_shape(rain, storm, 0.01, peak, irrigation, 5e-6).unwrap();
            let mut previous = 0.;
            let mut depth = 0.;
            for (end, rate) in shape {
                let end = f64::from(end);
                assert!(end > previous && rate >= 0.);
                depth += (end - previous) * f64::from(rate);
                previous = end;
            }
            assert!((depth - f64::from(rain + irrigation)).abs() < 1e-7);
            assert!((previous - f64::from(storm.max(irrigation / 5e-6))).abs() < 0.01);
        }
        assert!(super::forest_sprinkler_shape(0., 0., 0., 0., 0.01, 0.).is_err());
    }

    fn build_breakpoint_fixture(nbrkpt: usize) -> String {
        let mut climate = format!(
            "5.30\n1 1 0\nTEST STATION 1500\nDAY MON YEAR NBRKPT TMAX TMIN RAD VWIND WIND TDPT\n45.0 -120.0 1000.0 30 2000 1\nMONTHLY MAX TEMP HEADER\n1 2 3 4 5 6 7 8 9 10 11 12\nMONTHLY MIN TEMP HEADER\n-5 -4 -3 -2 -1 0 1 2 3 4 5 6\nMONTHLY RAD HEADER\n100 101 102 103 104 105 106 107 108 109 110 111\nMONTHLY RAIN HEADER\n10 11 12 13 14 15 16 17 18 19 20 21\nDAILY HEADER\nDAILY UNITS\n1 1 2000 {nbrkpt} 11.0 1.0 180.0 2.0 170.0 -2.0\n"
        );
        if nbrkpt == 0 {
            return climate;
        }
        let denom_u32 = u32::try_from((nbrkpt - 1).max(1))
            .expect("breakpoint fixture helper expects small cardinalities");
        let denom = f64::from(denom_u32);
        for index in 0..nbrkpt {
            let idx_u32 = u32::try_from(index)
                .expect("breakpoint fixture helper expects small cardinalities");
            let idx = f64::from(idx_u32);
            let timem = (24.0 * idx) / denom;
            let pptcum = (120.0 * idx) / denom;
            writeln!(&mut climate, "{timem:.4} {pptcum:.3}")
                .expect("writing synthetic breakpoint fixture should succeed");
        }
        climate
    }

    #[test]
    fn cqr21_shared_climate_runtime_input_error_characterizes_codes_and_display_strings() {
        let cases = vec![
            (
                SharedClimateRuntimeInputError::UnsupportedDatver { datver: 3.99 },
                "CLIM-RUNTIME-E-001",
                "CLIM-RUNTIME-E-001: unsupported climate datver 3.99 (supports datver=0.0 override or datver>=4.0)",
            ),
            (
                SharedClimateRuntimeInputError::UnsupportedItemp { itemp: 2 },
                "CLIM-RUNTIME-E-002",
                "CLIM-RUNTIME-E-002: unsupported climate itemp 2; only continuous-daily itemp=1 is supported",
            ),
            (
                SharedClimateRuntimeInputError::EmptyDailyRecords,
                "CLIM-RUNTIME-E-003",
                "CLIM-RUNTIME-E-003: climate parser output contains no daily forcing records",
            ),
            (
                SharedClimateRuntimeInputError::DayIndexOutOfRange {
                    day_index: 2,
                    available: 1,
                },
                "CLIM-RUNTIME-E-004",
                "CLIM-RUNTIME-E-004: requested day index 2 exceeds available climate records 1",
            ),
            (
                SharedClimateRuntimeInputError::NonFiniteField {
                    field: "tmax",
                    value: f64::NAN,
                },
                "CLIM-RUNTIME-E-005",
                "CLIM-RUNTIME-E-005: non-finite climate field tmax=NaN",
            ),
            (
                SharedClimateRuntimeInputError::NegativeField {
                    field: "prcp",
                    value: -1.0,
                },
                "CLIM-RUNTIME-E-006",
                "CLIM-RUNTIME-E-006: negative climate field prcp=-1",
            ),
            (
                SharedClimateRuntimeInputError::PositivePrecipWithNonPositiveDuration {
                    prcp: 0.1,
                    stmdur: 0.0,
                },
                "CLIM-RUNTIME-E-007",
                "CLIM-RUNTIME-E-007: positive precipitation 0.1 requires positive storm duration, got 0",
            ),
            (
                SharedClimateRuntimeInputError::EmptyBreakpointSeries,
                "CLIM-RUNTIME-E-008",
                "CLIM-RUNTIME-E-008: breakpoint forcing record contains zero breakpoint points",
            ),
            (
                SharedClimateRuntimeInputError::NonMonotoneBreakpointTime {
                    previous_s: 1.0,
                    current_s: 1.0,
                },
                "CLIM-RUNTIME-E-009",
                "CLIM-RUNTIME-E-009: breakpoint timem must be strictly increasing (1 -> 1)",
            ),
            (
                SharedClimateRuntimeInputError::BreakpointCardinalityPolicyExceeded {
                    value: 1_501,
                    max: 1_500,
                },
                "CLIM-RUNTIME-E-011",
                "CLIM-RUNTIME-E-011: breakpoint count 1501 exceeds runtime policy max 1500",
            ),
            (
                SharedClimateRuntimeInputError::BreakpointCountOutOfRange { value: 1_501 },
                "CLIM-RUNTIME-E-011",
                "CLIM-RUNTIME-E-011: breakpoint count 1501 exceeds supported conversion range",
            ),
            (
                SharedClimateRuntimeInputError::DisaggregationTimeNotStrictlyIncreasing {
                    previous_s: 2.0,
                    current_s: 1.0,
                },
                "CLIM-RUNTIME-E-012",
                "CLIM-RUNTIME-E-012: disaggregation time grid must be strictly increasing (2 -> 1)",
            ),
            (
                SharedClimateRuntimeInputError::DisaggregationRootSolveDomain { a: 0.0 },
                "CLIM-RUNTIME-E-013",
                "CLIM-RUNTIME-E-013: disaggregation root-solve domain invalid (a=0)",
            ),
            (
                SharedClimateRuntimeInputError::DisaggregationRootSolveNonConvergent { a: 0.3 },
                "CLIM-RUNTIME-E-014",
                "CLIM-RUNTIME-E-014: disaggregation root solve failed to converge (a=0.3)",
            ),
            (
                SharedClimateRuntimeInputError::DisaggregationClosureResidual {
                    expected_prcp_m: 0.1,
                    reconstructed_prcp_m: 0.2,
                },
                "CLIM-RUNTIME-E-015",
                "CLIM-RUNTIME-E-015: disaggregation closure residual exceeded tolerance (expected=0.1, reconstructed=0.2)",
            ),
            (
                SharedClimateRuntimeInputError::MissingRuntimeContextSymbol {
                    symbol: "snow.runtime_swe".to_string(),
                },
                "CLIM-RUNTIME-E-016",
                "CLIM-RUNTIME-E-016: missing required runtime context symbol snow.runtime_swe for active winter forcing synthesis",
            ),
            (
                SharedClimateRuntimeInputError::RuntimeContextSymbolOutOfRange {
                    symbol: "snow.options.rst".to_string(),
                    value: 2.0,
                    allowed: "0.0..=1.0",
                },
                "CLIM-RUNTIME-E-017",
                "CLIM-RUNTIME-E-017: runtime context symbol snow.options.rst=2 is out of domain (allowed 0.0..=1.0)",
            ),
            (
                SharedClimateRuntimeInputError::InvalidCalendarDate {
                    day: 31,
                    mon: 2,
                    year: 2000,
                },
                "CLIM-RUNTIME-E-018",
                "CLIM-RUNTIME-E-018: invalid calendar date day=31 mon=2 year=2000",
            ),
        ];

        for (error, expected_code, expected_display) in cases {
            assert_eq!(error.code(), expected_code);
            assert_eq!(error.to_string(), expected_display);
        }
    }

    #[test]
    fn runtime_request_accepts_breakpoint_cardinality_at_1500_boundary() {
        let climate =
            parse_climate_from_str(&build_breakpoint_fixture(1_500), ClimateParserMode::Strict)
                .expect("strict parser should accept 1500 breakpoint rows");

        let request = build_climate_runtime_request(&climate)
            .expect("runtime seam should accept 1500 breakpoint rows");

        let forcing = request
            .daily_forcing
            .first()
            .expect("one forcing day expected");
        match forcing {
            SharedClimateDailyForcing::Breakpoint(day) => {
                assert_eq!(day.nbrkpt, 1_500);
                assert_eq!(day.timem.len(), 1_500);
            }
            SharedClimateDailyForcing::NoBreakpoint(_) => panic!("expected breakpoint forcing"),
        }
    }

    #[test]
    fn runtime_request_accepts_breakpoint_zero_cardinality_dry_day() {
        let climate =
            parse_climate_from_str(&build_breakpoint_fixture(0), ClimateParserMode::Strict)
                .expect("strict parser should accept zero-breakpoint dry-day fixtures");

        let request = build_climate_runtime_request(&climate)
            .expect("runtime seam should accept breakpoint-mode dry-day fixtures");

        let forcing = request
            .daily_forcing
            .first()
            .expect("one forcing day expected");
        match forcing {
            SharedClimateDailyForcing::Breakpoint(day) => {
                assert_eq!(day.nbrkpt, 0);
                assert!(day.timem.is_empty());
                assert!(day.intsty.is_empty());
                assert!(day.stmstr.abs() < 1e-12);
                assert!(day.prcp.abs() < 1e-12);
                assert!(day.stmdur.abs() < 1e-12);
                assert!(day.mxint.abs() < 1e-12);
            }
            SharedClimateDailyForcing::NoBreakpoint(_) => panic!("expected breakpoint forcing"),
        }
    }

    #[test]
    fn runtime_request_rejects_breakpoint_cardinality_over_1500_even_with_parser_override() {
        let climate = parse_climate_from_str(
            &build_breakpoint_fixture(1_501),
            ClimateParserMode::Compatibility(CompatibilityOptions {
                allow_single_storm: false,
                allow_breakpoint_cardinality_override: true,
                allow_legacy_zero_drain_non_positive_dtime: false,
            }),
        )
        .expect("compat parser should allow >1500 breakpoint rows with explicit override");

        let error = build_climate_runtime_request(&climate)
            .expect_err("runtime seam must reject >1500 breakpoint rows");
        assert_eq!(error.code(), "CLIM-RUNTIME-E-011");
        assert!(matches!(
            error,
            SharedClimateRuntimeInputError::BreakpointCardinalityPolicyExceeded {
                value: 1_501,
                max: 1_500
            }
        ));
    }

    #[test]
    fn runtime_request_rejects_malformed_positive_cardinality_with_empty_series() {
        let mut climate =
            parse_climate_from_str(&build_breakpoint_fixture(2), ClimateParserMode::Strict)
                .expect("strict parser should accept fixture");
        let record = climate.daily_records.first_mut().expect("one forcing day");
        match record {
            ClimateDailyRecord::Breakpoint(day) => {
                day.breakpoints.clear();
            }
            ClimateDailyRecord::NoBreakpoint(_) => panic!("expected breakpoint forcing"),
        }

        let error = build_climate_runtime_request(&climate)
            .expect_err("positive-cardinality breakpoint day without rows must fail");
        assert_eq!(error.code(), "CLIM-RUNTIME-E-008");
        assert!(matches!(
            error,
            SharedClimateRuntimeInputError::EmptyBreakpointSeries
        ));
    }

    #[test]
    fn runtime_request_rejects_declared_cardinality_over_1500_when_rows_are_truncated() {
        let mut climate =
            parse_climate_from_str(&build_breakpoint_fixture(1_500), ClimateParserMode::Strict)
                .expect("strict parser should accept 1500 breakpoint rows");
        let record = climate.daily_records.first_mut().expect("one forcing day");
        match record {
            ClimateDailyRecord::Breakpoint(day) => {
                day.nbrkpt = 1_501;
            }
            ClimateDailyRecord::NoBreakpoint(_) => panic!("expected breakpoint forcing"),
        }

        let error = build_climate_runtime_request(&climate)
            .expect_err("runtime seam must enforce declared cardinality policy");
        assert_eq!(error.code(), "CLIM-RUNTIME-E-011");
        assert!(matches!(
            error,
            SharedClimateRuntimeInputError::BreakpointCardinalityPolicyExceeded {
                value: 1_501,
                max: 1_500
            }
        ));
    }

    #[test]
    fn runtime_request_rejects_non_monotone_breakpoint_times_with_e009() {
        let mut climate =
            parse_climate_from_str(&build_breakpoint_fixture(3), ClimateParserMode::Strict)
                .expect("strict parser should accept fixture");
        let record = climate.daily_records.first_mut().expect("one forcing day");
        match record {
            ClimateDailyRecord::Breakpoint(day) => {
                let first_timem = day
                    .breakpoints
                    .first()
                    .expect("first breakpoint point should exist")
                    .timem;
                day.breakpoints
                    .get_mut(1)
                    .expect("second breakpoint point should exist")
                    .timem = first_timem;
            }
            ClimateDailyRecord::NoBreakpoint(_) => panic!("expected breakpoint forcing"),
        }

        let error = build_climate_runtime_request(&climate)
            .expect_err("runtime seam must reject non-monotone breakpoint timem");
        assert_eq!(error.code(), "CLIM-RUNTIME-E-009");
        assert!(matches!(
            error,
            SharedClimateRuntimeInputError::NonMonotoneBreakpointTime { .. }
        ));
    }

    #[test]
    fn runtime_request_rejects_negative_breakpoint_drain_with_e006() {
        let mut climate =
            parse_climate_from_str(&build_breakpoint_fixture(3), ClimateParserMode::Strict)
                .expect("strict parser should accept fixture");
        let record = climate.daily_records.first_mut().expect("one forcing day");
        match record {
            ClimateDailyRecord::Breakpoint(day) => {
                day.breakpoints
                    .first_mut()
                    .expect("first breakpoint point should exist")
                    .pptcum = 0.02;
                day.breakpoints
                    .get_mut(1)
                    .expect("second breakpoint point should exist")
                    .pptcum = 0.01;
            }
            ClimateDailyRecord::NoBreakpoint(_) => panic!("expected breakpoint forcing"),
        }

        let error = build_climate_runtime_request(&climate)
            .expect_err("runtime seam must reject negative breakpoint drain");
        assert_eq!(error.code(), "CLIM-RUNTIME-E-006");
        assert!(matches!(
            error,
            SharedClimateRuntimeInputError::NegativeField {
                field: "drain",
                value
            } if value < 0.0
        ));
    }
}

#[cfg(test)]
mod forest_storm_tests {
    use super::forest_event_shape;

    #[test]
    fn topanga_inverse_peak_uses_the_real_seed_boundary() {
        // Native src/eqroot.for on adjacent REAL inputs. The seed may
        // satisfy the stopping test before the first Newton step.
        // Expected bits from docs/work-packages/20261214_topanga_cover/eqroot.f90.
        for (boundary, bits) in [
            (0.06_f32, [0x41855556, 0x41855556, 0x41855555]),
            (0.2, [0x409ee238, 0x409ee237, 0x409ee23c]),
            (0.5, [0x3fcbfbe3, 0x3fcbfbe1, 0x3fcbfbdf]),
            (0.94, [0x3e000e26, 0x3e000e1e, 0x3e000e14]),
        ] {
            let neighbors = [boundary.next_down(), boundary, boundary.next_up()];
            for (a, expected) in neighbors.into_iter().zip(bits) {
                let root = super::forest_eqroot(a).unwrap();
                assert_eq!(root.to_bits(), expected, "inverse peak {a:?}");
                let u = f64::from(root);
                let relative_error = ((1. - (-u).exp()) / u / f64::from(a) - 1.).abs();
                assert!(
                    relative_error
                        <= super::DISAG_EQROOT_SOLVER_TOLERANCE + f64::from(f32::EPSILON)
                );
            }
        }
    }

    #[test]
    fn topanga_p78_rainfall_keeps_native_intervals_and_depth() {
        // Burned P78 on 2006/094. Native DISAG output at a peak ratio of five.
        let depth = 0.0445_f32;
        let duration = 10_440.;
        let fit = forest_event_shape(depth, duration, 0.1, 5.).unwrap();
        let endpoints = [
            1135.6707, 1477.9269, 1896.0576, 2433.5767, 3187.1716, 4458.346, duration,
        ];
        assert_eq!(fit.len(), endpoints.len());
        let mut start = 0.;
        let mut integrated = 0.;
        for (&(end, rate), expected) in fit.iter().zip(endpoints) {
            assert_eq!(end, expected);
            assert!(end > start && rate > 0.);
            integrated += f64::from(rate) * (f64::from(end) - f64::from(start));
            start = end;
        }
        let rounding = fit.len() as f64 * f64::from(f32::EPSILON * depth);
        assert!((integrated - f64::from(depth)).abs() <= rounding);
    }

    #[test]
    fn mcminnville_storm_peak_exceeds_the_outlet_conductivity() {
        // OFE 3, 2015/351. Native IRS enters GRNA at this conductivity.
        let record = super::NoBreakpointDay {
            day: 17,
            mon: 12,
            year: 2015,
            prcp: 97.8,
            stmdur: 10.3,
            timep: 0.1,
            ip: 5.3,
            tmax: 8.9,
            tmin: 2.2,
            rad: 53.,
            vwind: 10.2,
            wind: 144.,
            tdpt: 3.8,
        };
        let day = super::adapt_no_breakpoint(&record, 0).unwrap();
        let conductivity = 1.38297519e-5_f32;
        assert!(day.mxint < f64::from(conductivity));
        assert_eq!(day.stmget_peak_m_s, 1.39789663e-5_f32);
        assert!(day.stmget_peak_m_s > conductivity);
    }

    #[test]
    fn inverse_peak_taylor_boundary_keeps_order_depth_and_peak() {
        // Neighbors of the existing EQROOT branch, using the Forest
        // DISAG boundary probe's 2 mm over 2 hours and central peak.
        let boundary = 1. / super::EQROOT_TAYLOR_MIN as f32;
        let depth = 0.002_f32;
        let duration = 7200.;
        for peak in [boundary.next_down(), boundary, boundary.next_up()] {
            let fit = forest_event_shape(depth, duration, 0.5, peak).unwrap();
            let mut start = 0.;
            let mut integrated = 0_f64;
            for &(end, rate) in &fit {
                assert!(end > start && rate > 0.);
                assert!(rate <= peak * depth / duration);
                integrated += f64::from(rate) * (f64::from(end) - f64::from(start));
                start = end;
            }
            assert_eq!(start, duration);
            let rounding = fit.len() as f64 * f64::from(f32::EPSILON * depth);
            assert!((integrated - f64::from(depth)).abs() <= rounding);
        }
    }

    #[test]
    fn arcane_one_step_above_unity_preserves_the_peak_bound() {
        let peak = 1_f32.next_up();
        let shape = forest_event_shape(28_800., 28_800., 0.125, peak).unwrap();
        assert_eq!(shape.len(), 10);
        for (time, rate) in shape {
            assert!(time > 0. && rate > 0. && rate <= peak);
        }
    }
}
