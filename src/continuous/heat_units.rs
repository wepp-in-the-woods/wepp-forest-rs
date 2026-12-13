//! Crop initialization from Forest fc27eb682 YLDOPT/GROWOP/GDMAX and the
//! openWEPP ce22bcd direct_runtime/growth.rs monthly heat-unit calculation.
use openwepp_input_contract::parsers::{
    climate::ClimateMonthlyStats,
    management::{
        ManagementParseOutput, PlantCroplandData, PlantScenarioData, YearlyAnnualFallowData,
        YearlyCroplandBranch, YearlyScenarioData,
    },
};

use std::collections::HashMap;

// Forest XMONTH and GDMAX both use this leap-year calendar.
const ENDS: [usize; 13] = [0, 31, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335, 366];

/// TILAGE calls YLDOPT in year, OFE and phase order. BE and GDDMAX are
/// indexed by plant type. The first positive heat requirement persists,
/// while each year's last calibration of that type supplies GROW.
/// Keep BEINP in the original registry for the next calibration.
pub(super) fn calibrated(
    management: &ManagementParseOutput,
    years: usize,
    monthly: &ClimateMonthlyStats,
) -> Result<HashMap<(usize, usize), PlantCroplandData>, &'static str> {
    let mut result = HashMap::new();
    if !management
        .registries
        .plants
        .iter()
        .any(|p| matches!(&p.data, PlantScenarioData::Cropland(crop) if crop.terminal_line[2] > 0.))
    {
        return Ok(result);
    }
    let mut heat = vec![None; management.registries.plants.len()];
    for (year, slots) in management
        .schedule
        .slots
        .chunks_exact(management.topology_count)
        .take(years)
        .enumerate()
    {
        for &index in slots.iter().flat_map(|slot| &slot.yearly_refs) {
            let YearlyScenarioData::Cropland(phase) =
                &management.registries.yearlies[index - 1].data
            else {
                continue;
            };
            let id = phase.itype;
            let PlantScenarioData::Cropland(crop) = &management.registries.plants[id - 1].data
            else {
                continue;
            };
            if crop.terminal_line[2] <= 0. || phase.imngmt == 3 {
                continue;
            }
            let annual = match &phase.branch {
                YearlyCroplandBranch::AnnualOrFallow(a) => Some(a),
                // Inert perennial covers have no growth coefficient to adjust.
                YearlyCroplandBranch::Perennial(_)
                    if crop.canopy_line[2] == 0. && crop.residue_line[0] == 0. =>
                {
                    continue;
                }
                YearlyCroplandBranch::Perennial(_) => None,
            };
            let season = if let Some(value) = heat[id - 1] {
                value
            } else if let Some(dates) = annual {
                required(crop, dates, monthly)?
            } else if crop.growth_line[5] > 0. {
                crop.growth_line[5] as f32
            } else {
                gdmax(1, 365, monthly, crop.canopy_line[3] as f32)?
            };
            heat[id - 1] = Some(season);
            let dates = annual.map(|a| (a.jdplt, a.jdharv));
            let mut adjusted = crop.clone();
            adjusted.growth_line[5] = f64::from(season);
            adjusted.canopy_line[2] = f64::from(efficiency(crop, dates, season, monthly)?);
            result.insert((year, id), adjusted);
        }
    }
    Ok(result)
}

// Forest src/yldopt.for and src/growop.for. The unstressed run uses
// monthly temperature and radiation, never the daily crop's water stocks.
fn efficiency(
    crop: &PlantCroplandData,
    annual: Option<(usize, usize)>,
    season: f32,
    monthly: &ClimateMonthlyStats,
) -> Result<f32, &'static str> {
    let input = crop.canopy_line[2] as f32;
    let target = crop.terminal_line[2] as f32;
    if target <= 0. {
        return Ok(input);
    }
    let base = crop.canopy_line[3] as f32;
    let optimum = crop.residue_line[2] as f32;
    if optimum <= base || season <= 0. {
        return Err("optimum yield requires a positive temperature range and growing season");
    }
    let extinction = if crop.growth_line[2] > 0. {
        crop.growth_line[2] as f32
    } else {
        0.65
    };
    let limit = season * crop.growth_line[0] as f32;
    let (scale, decay) = if annual.is_some() {
        (0.5512, -6.8)
    } else {
        (0.2756, -13.6)
    };
    let (plant, harvest) = annual.unwrap_or((1, 365));
    if !(1..=366).contains(&plant) || !(1..=366).contains(&harvest) {
        return Err("optimum yield requires valid Julian planting and harvest dates");
    }
    let (end, next_year_end) = if harvest <= plant {
        (365.max(plant), harvest)
    } else {
        (harvest, 0)
    };
    let mut heat = 0.;
    let mut mass = 0.;
    let mut lai = 0.;
    for day in (plant..=end).chain(1..=next_year_end) {
        let month = ENDS.partition_point(|&last| last < day) - 1;
        let mean = (monthly.obmaxt[month] as f32 + monthly.obmint[month] as f32) / 2.;
        if mean > base {
            let degree = mean - base;
            heat += degree;
            let stress = (super::plant::GROW_HALF_PI * degree / (optimum - base))
                .sin()
                .max(0.);
            let par =
                0.02092 * monthly.radave[month] as f32 * (1. - (-extinction * (lai + 0.05)).exp());
            mass += 0.0001 * input * par * stress;
            lai = crop.terminal_line[1] as f32 * mass / (mass + scale * (decay * mass).exp());
        }
        // Equality still permits the next day, including across New Year.
        if heat > limit {
            break;
        }
    }
    let potential = crop.growth_line[6] as f32 * mass;
    if !potential.is_finite() || potential <= 0. {
        return Err("positive optimum yield requires positive potential crop yield");
    }
    let adjusted = input * target / potential;
    if adjusted.is_finite() && adjusted > 0. {
        Ok(adjusted)
    } else {
        Err("optimum yield produced an invalid biomass conversion coefficient")
    }
}

pub(super) fn required(
    crop: &PlantCroplandData,
    dates: &YearlyAnnualFallowData,
    monthly: &ClimateMonthlyStats,
) -> Result<f32, &'static str> {
    if crop.growth_line[5] > 0. {
        return Ok(crop.growth_line[5] as f32);
    }
    let base = crop.canopy_line[3] as f32;
    let heat = if dates.jdharv > dates.jdplt {
        gdmax(dates.jdplt, dates.jdharv, monthly, base)?
    } else {
        gdmax(dates.jdplt, 365, monthly, base)? + gdmax(1, dates.jdharv, monthly, base)?
    };
    if heat > 0. {
        Ok(heat)
    } else {
        Err("annual crop has no positive growing degree days in its growing season")
    }
}

pub(super) fn gdmax(
    start: usize,
    end: usize,
    monthly: &ClimateMonthlyStats,
    base: f32,
) -> Result<f32, &'static str> {
    // Forest always uses the leap-year table, including its two separate
    // partial-month contributions when the dates fall in the same month.
    if start == 0 || end < start || end > 366 {
        return Err("annual crop has invalid Julian planting or harvest date");
    }
    let first = ENDS.partition_point(|&last| last < start) - 1;
    let last = ENDS.partition_point(|&last| last < end) - 1;
    let increment = |month: usize, days: usize| {
        let mean = (monthly.obmaxt[month] as f32 + monthly.obmint[month] as f32) / 2.;
        (mean - base).max(0.) * days as f32
    };
    let mut heat = increment(first, ENDS[first + 1] - start + 1);
    for month in first + 1..last {
        heat += increment(month, ENDS[month + 1] - ENDS[month]);
    }
    Ok(heat + increment(last, end - ENDS[last]))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn barley() -> (PlantCroplandData, ClimateMonthlyStats) {
        let crop = PlantCroplandData {
            crunit: String::new(),
            canopy_line: [5.2, 3., 35., 4., 6.4, 60., 0., 0.152, 1., 0.0064],
            growth_line: [0.8, 1., 0.65, 0.99, 3., 1700., 0.42, 1.],
            mfocod: 2,
            residue_line: [0.0085, 0.0085, 15., 0.25, 0.005, 1.5, 0.25, 0., 14., 0.],
            terminal_line: [0., 5., 0.3],
            rcc: None,
            routing: None,
        };
        let monthly = ClimateMonthlyStats {
            obmaxt: [
                3.4, 7.3, 12.3, 16.9, 21.7, 26.5, 31.9, 31.3, 26., 17.6, 8.4, 3.1,
            ],
            obmint: [
                -4.1, -2.5, -0.4, 2.2, 5.1, 8.5, 11.3, 10.8, 6.5, 1.7, -1.2, -4.4,
            ],
            radave: [
                93., 178., 282., 395., 491., 562., 599., 515., 377., 228., 110., 74.,
            ],
            obrain: [0.; 12],
        };
        (crop, monthly)
    }

    #[test]
    fn optimum_yield_matches_forest_for_spring_winter_and_perennial_growth() {
        // docs/work-packages/20261213_hillslope_support/yield_probe.for
        let (mut crop, monthly) = barley();
        let spring = Some((100, 227));
        let auto = gdmax(100, 227, &monthly, 4.).unwrap();
        let winter = gdmax(288, 365, &monthly, 4.).unwrap() + gdmax(1, 227, &monthly, 4.).unwrap();
        let year = gdmax(1, 365, &monthly, 4.).unwrap();
        assert_eq!((auto, winter, year), (1602.8, 1809.3501, 2540.15));
        for (dates, season, target, expected) in [
            (spring, 1700., 0., 35.),
            (spring, 1700., 0.30, 8.631546),
            (spring, 1700., 0.60, 17.263092),
            (spring, auto, 0.30, 8.93781),
            (Some((288, 227)), winter, 0.30, 7.569701),
            (None, year, 0.30, 5.8583426),
            // Eight April days give exactly 0.8 × 55. Include the ninth.
            (spring, 55., 0.30, 3102.9724),
        ] {
            crop.terminal_line[2] = target;
            let be = efficiency(&crop, dates, season, &monthly).unwrap();
            assert!(
                (be - expected).abs() <= 2e-6 * expected,
                "{be} vs {expected}"
            );
        }
    }

    #[test]
    fn zero_potential_never_becomes_a_nonfinite_growth_coefficient() {
        let (mut crop, mut monthly) = barley();
        let spring = Some((100, 227));
        let value = efficiency(&crop, spring, 1700., &monthly).unwrap();
        crop.growth_line[2] = 0.;
        assert_eq!(efficiency(&crop, spring, 1700., &monthly).unwrap(), value);
        monthly.radave = [0.; 12];
        assert!(efficiency(&crop, spring, 1700., &monthly).is_err());
        crop.terminal_line[2] = 0.;
        assert_eq!(efficiency(&crop, spring, 1700., &monthly).unwrap(), 35.);
    }

    #[test]
    fn palouse_chickpea_and_overwinter_wheat_match_gdmax_exits() {
        let monthly = ClimateMonthlyStats {
            obmaxt: [
                2.3, 5.2, 9.6, 14.2, 18.8, 22.8, 28.5, 29., 24.2, 15.8, 6.6, 2.1,
            ],
            obmint: [
                -4.5, -3., -0.5, 1.9, 4.7, 7.3, 9.1, 9.1, 6.1, 2.1, -1.1, -4.5,
            ],
            radave: [0.; 12],
            obrain: [0.; 12],
        };
        // Measured separately at all three returns of the dated executable.
        assert_eq!(gdmax(115, 237, &monthly, 10.).unwrap(), 695.74994);
        assert_eq!(gdmax(288, 365, &monthly, 2.).unwrap(), 147.6);
        assert_eq!(gdmax(1, 227, &monthly, 2.).unwrap(), 1713.7998);
    }
}
