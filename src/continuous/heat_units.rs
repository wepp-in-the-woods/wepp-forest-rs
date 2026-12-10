//! Annual crop initialization from Forest b96bfced YLDOPT/GDMAX and the
//! openWEPP ce22bcd direct_runtime/growth.rs monthly heat-unit calculation.
use openwepp_input_contract::parsers::{
    climate::ClimateMonthlyStats,
    management::{PlantCroplandData, YearlyAnnualFallowData},
};

pub(super) fn required(
    crop: &PlantCroplandData,
    dates: &YearlyAnnualFallowData,
    monthly: &ClimateMonthlyStats,
) -> Result<f32, &'static str> {
    if crop.terminal_line[2] > 0. {
        return Err("annual crop optimum-yield biomass calibration is unsupported");
    }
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
    const ENDS: [usize; 13] = [0, 31, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335, 366];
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
