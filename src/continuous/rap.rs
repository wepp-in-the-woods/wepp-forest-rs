//! Forest rap_state, DECOMP and GROW_RAP (51ad62af9).
use super::{
    perennial::Perennial,
    plant::{Plant, root_bands},
    portable::{exp, log, sin},
};
use openwepp_input_contract::parsers::{management::PlantCroplandData, soil::DisturbedPolicy};
use std::{cell::Cell, error::Error, fs, path::Path};

#[derive(Clone, Copy, Default)]
struct Bands {
    tree: f32,
    shrub: f32,
    perennial: f32,
    annual: f32,
}

fn number(raw: &str) -> Option<f64> {
    if raw.len() > 128 {
        return None;
    }
    raw.replace(['d', 'D'], "e")
        .parse::<f64>()
        .ok()
        .filter(|x| x.is_finite())
}

fn cover(text: &str, first: i32, years: usize, planes: usize) -> Result<Vec<Vec<Bands>>, String> {
    let mut lines = text.lines();
    let header = lines.next().ok_or("missing RAP calendar")?;
    if !header
        .split_ascii_whitespace()
        .map(number)
        .eq((0..years).map(|i| Some(f64::from(first + i as i32))))
    {
        return Err("RAP calendar must match consecutive simulation years".into());
    }
    let mut data = vec![vec![Bands::default(); years]; planes];
    for (i, plane) in data.iter_mut().enumerate() {
        for band in ["TREE", "SHRUB", "PERENNIAL", "ANNUAL", "LITTER", "BARE"] {
            let error = || format!("invalid RAP {band} record on OFE {}", i + 1);
            let mut values = lines.next().ok_or_else(error)?.split_ascii_whitespace();
            for year in &mut *plane {
                let raw = values.next().ok_or_else(error)?;
                if number(raw).ok_or_else(error)?.abs() > f64::from(f32::MAX) {
                    return Err(error());
                }
                // Forest reads directly to REAL after checking the wider value.
                let token = raw.replace(['D', 'd'], "e");
                let value = token.parse::<f32>().map_err(|_| error())?;
                if !value.is_finite() {
                    return Err(error());
                }
                match band {
                    "TREE" => year.tree = value,
                    "SHRUB" => year.shrub = value,
                    "PERENNIAL" => year.perennial = value,
                    "ANNUAL" => year.annual = value,
                    _ => (), // Litter and bare percentages have no dynamic consumer.
                }
            }
            if values.next().is_some() {
                return Err(error());
            }
        }
    }
    if lines.next().is_some() {
        return Err("extra RAP cover records".into());
    }
    Ok(data)
}

fn fire_date(text: &str) -> Option<(i32, i32)> {
    let mut fields = text.lines();
    let mut date = fields.next()?.split_ascii_whitespace();
    let mut integer = || {
        number(date.next()?)
            .filter(|x| x.fract() == 0. && (1.0..=9999.0).contains(x))
            .map(|x| x as i32)
    };
    let m = integer()? as usize - 1;
    let d = integer()?;
    let year = integer()?;
    if fields.next().is_some() || date.next().is_some() {
        return None;
    }
    let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    let days = [
        31,
        28 + i32::from(leap),
        31,
        30,
        31,
        30,
        31,
        31,
        30,
        31,
        30,
        31,
    ];
    (1..=*days.get(m)?)
        .contains(&d)
        .then(|| (year, days[..m].iter().sum::<i32>() + d))
}

pub(super) struct Run {
    first: i32,
    fire: (i32, i32),
    simulated: bool,
    data: Vec<Vec<Bands>>,
    // RDMAX is indexed by crop across planes in Forest.
    depths: Vec<Cell<Option<f32>>>,
}

pub(super) fn burn_code(policy: Option<&DisturbedPolicy>) -> i32 {
    match policy {
        Some(
            DisturbedPolicy::V9005 { burn_code, .. } | DisturbedPolicy::V9003 { burn_code, .. },
        ) => *burn_code,
        _ => 0,
    }
}

impl Run {
    pub fn read(
        dir: &Path,
        soil: &str,
        first: i32,
        years: usize,
        planes: usize,
        crops: usize,
    ) -> Result<Option<Self>, Box<dyn Error>> {
        if !dir.join("cancov.txt").try_exists()? {
            return Ok(None);
        }
        let name = Path::new(soil)
            .file_name()
            .ok_or("missing RAP soil basename")?;
        if Path::new(name).extension().is_none_or(|ext| ext != "sol") {
            return Err("RAP soil basename must end in .sol".into());
        }
        let file = dir.join(name).with_extension("cov");
        let text = fs::read_to_string(&file).map_err(|e| format!("{}: {e}", file.display()))?;
        let data = cover(&text, first, years, planes)?;
        let path = dir.join("firedate.txt");
        let fire = if path.try_exists()? {
            fire_date(&fs::read_to_string(path)?).ok_or("invalid Gregorian firedate.txt")?
        } else {
            (0, 0)
        };
        Ok(Some(Self {
            first,
            fire,
            simulated: dir.join("simfire.txt").try_exists()?,
            data,
            depths: vec![Cell::new(None); crops],
        }))
    }

    pub fn day(&self, plane: usize, crop: usize, year: usize, day: i32, code: i32) -> Day<'_> {
        let calendar = self.first + (year - 1) as i32;
        Day {
            code,
            bands: self.data[plane][year - 1],
            simulated: self.simulated,
            burn: (calendar, day) == self.fire,
            // GROW_RAP compares the two components independently, even in later years.
            after: calendar >= self.fire.0 && day >= self.fire.1,
            depth: &self.depths[crop - 1],
        }
    }
}

#[derive(Clone, Copy)]
pub(super) struct Day<'a> {
    code: i32,
    bands: Bands,
    simulated: bool,
    burn: bool,
    after: bool,
    depth: &'a Cell<Option<f32>>,
}

impl Day<'_> {
    pub fn removal(self) -> Option<f32> {
        if !self.burn {
            return None;
        }
        match self.code {
            201 | 301 | 401 => Some(0.25),
            202 | 302 | 402 => Some(0.75),
            203 | 303 | 403 => Some(0.95),
            _ => None,
        }
    }

    fn constrain(self, cover: f32) -> f32 {
        let Bands {
            tree,
            shrub,
            perennial,
            annual,
        } = self.bands;
        let other = shrub / 100. + perennial / 100. + annual / 100.;
        match self.code {
            302 | 303 if self.after => {
                if cover <= other {
                    cover
                } else if self.simulated {
                    tree / 100.
                } else {
                    other
                }
            }
            200..=299 if self.after => {
                if cover > shrub / 100. {
                    other
                } else {
                    cover
                }
            }
            400..=499 if self.after => {
                if cover > perennial / 100. {
                    perennial / 100. + shrub / 100. + annual / 100.
                } else {
                    cover
                }
            }
            200..=499 => cover.min((tree + shrub + perennial + annual) / 100.),
            _ => cover,
        }
    }

    pub fn grow(
        self,
        state: &mut Perennial,
        plant: &mut Plant,
        crop: &PlantCroplandData,
        tree: bool,
        fraction: f32,
        stress: f32,
        soil: f32,
    ) -> Result<(), &'static str> {
        let x = log(0.15 / 0.50 - 0.15);
        let cc2 = (x - log(0.25 / 0.80 - 0.25)) / (0.25 - 0.15);
        let cc1 = x + 0.15 * cc2;
        let f = fraction / (fraction + exp(cc1 - cc2 * fraction));
        let ff = f - f.min(state.canopy_fraction);
        state.canopy_fraction = f;
        let gain = (ff * (1. - exp(5. * (plant.cover - 1.))) * stress.sqrt()).max(0.);
        let cover = self.constrain(plant.cover + gain);
        if cover >= 1. || !cover.is_finite() || crop.canopy_line[0] == 0. {
            return Err("invalid RAP canopy logarithm or biomass coefficient");
        }
        plant.mass = log(1. - cover) / -(crop.canopy_line[0] as f32);
        state.peak_mass = plant.mass;
        state.live_mass = plant.mass;
        plant.cover = cover.max(0.);
        state.peak_cover = plant.cover;
        plant.height = crop.growth_line[7] as f32 * plant.cover;
        let max_lai = crop.terminal_line[1] as f32;
        plant.lai = if tree {
            max_lai * plant.cover
        } else {
            max_lai * plant.mass / (plant.mass + 0.2756 * exp(-13.6 * plant.mass))
        };
        let max_depth = self.depth.get().unwrap_or(crop.residue_line[5] as f32);
        let max_mass = crop.residue_line[7] as f32;
        let previous = state.root_mass;
        let prior_depth = plant.root;
        state.root_mass = (plant.mass * crop.residue_line[6] as f32).min(max_mass);
        if state.root_mass >= max_mass {
            if tree {
                self.depth.set(Some(max_depth.min(soil)));
            } else {
                plant.root = max_depth.min(soil);
            }
        } else if tree {
            plant.root = (plant.height * (max_depth / crop.growth_line[7] as f32))
                .max(0.1)
                .min(soil);
        } else {
            let floor =
                max_depth * 0.5 * (1. + sin(3.03 * fraction / crop.growth_line[0] as f32 - 1.47));
            plant.root = (plant.root + (state.root_mass - previous) / max_mass * max_depth)
                .max(floor)
                .min(max_depth)
                .min(soil);
        }
        let mut bands = [state.root_15, state.root_30, state.root_60];
        if state.root_mass < previous || plant.root < prior_depth {
            bands = root_bands([0.; 3], plant.root, 0., state.root_mass);
        } else if state.root_mass > previous {
            bands = root_bands(bands, plant.root, previous, state.root_mass);
        }
        [state.root_15, state.root_30, state.root_60] = bands;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cover_checks_all_six_records_and_calendar_per_plane() {
        let block = "1d1 21\n2 3\n4 5\n6 7\n8 9\n0 1\n";
        let data = format!("1986 1987\n{block}{block}");
        let parsed = cover(&data, 1986, 2, 2).unwrap();
        assert_eq!(parsed[0][0].tree, 10.);
        assert_eq!(parsed[1][1].annual, 7.);
        for bad in [
            data.replace("1987", "1986"),
            data.replace("0 1\n", "0 NaN\n"),
            data.replace("0 1\n", "0\n"),
            data.replace("8 9", "8 9 0"),
            format!("{data}\n"),
        ] {
            assert!(cover(&bad, 1986, 2, 2).is_err());
        }
        assert!(cover(&data, 1986, 2, 3).is_err());
        assert!(cover(&data, 1986, 2, 1).is_err());
    }

    #[test]
    fn exact_fire_and_later_anniversaries_have_distinct_effects() {
        assert_eq!(fire_date("2 29 2000"), Some((2000, 60)));
        assert_eq!(fire_date("2 29 1900"), None);
        assert_eq!(fire_date("6 1 2005\n\n"), None);
        assert_eq!(fire_date("6 1.1 2005"), None);
        let bands = Bands {
            tree: 15.,
            shrub: 8.,
            perennial: 6.,
            annual: 4.,
        };
        let run = Run {
            first: 2005,
            fire: fire_date("6 1 2005").unwrap(),
            simulated: true,
            data: vec![vec![bands; 2]],
            depths: vec![Cell::new(None)],
        };
        let day = |year, julian| run.day(0, 1, year, julian, 303);
        assert_eq!(day(1, 152).removal(), Some(0.95));
        assert_eq!(day(2, 152).removal(), None);
        assert_eq!(day(2, 151).constrain(0.7), 0.33);
        assert_eq!(day(2, 152).constrain(0.7), 0.15);
        assert_eq!(day(2, 152).constrain(0.17), 0.17);
        let observed = Day {
            simulated: false,
            ..day(1, 152)
        };
        assert!((observed.constrain(0.7) - 0.18).abs() < 1e-7);
        assert!(
            (Day {
                code: 201,
                ..observed
            }
            .constrain(0.09)
                - 0.18)
                .abs()
                < 1e-7
        );
        assert!(
            (Day {
                code: 403,
                ..observed
            }
            .constrain(0.07)
                - 0.18)
                .abs()
                < 1e-7
        );
    }

    #[test]
    fn mipa_decline_rebuilds_the_profile_from_a_single_stock() {
        // Same entering state and heat fraction as the Forest mode 11 driver.
        let mut crop = PlantCroplandData {
            crunit: String::new(),
            canopy_line: [14., 2., 0., 0., 0., 0., 0., 0., 0., 0.],
            growth_line: [0.8, 0., 0., 0., 0., 1000., 0., 5.],
            residue_line: [0., 0., 25., 0., 0., 2., 0.33, 0.5, 30., 40.],
            mfocod: 2,
            terminal_line: [0., 4., 0.],
            rcc: None,
            routing: None,
        };
        let mut plant = Plant::new(&crop, 0.9, 0., 1.4);
        plant.height = 1.;
        let mut state = Perennial::new(&plant, &crop, 1000.);
        state.canopy_fraction = 0.1;
        let depth = Cell::new(None);
        let day = Day {
            code: 300,
            after: false,
            burn: false,
            simulated: false,
            bands: Bands {
                tree: 33.4,
                ..Default::default()
            },
            depth: &depth,
        };
        day.grow(&mut state, &mut plant, &crop, false, 0.02, 0.8, 1.4)
            .unwrap();
        assert_eq!(plant.mass, 0.029033257);
        assert_eq!(state.root_mass, 0.009580975);
        assert!((plant.root - 0.015543878).abs() < 1e-7);
        assert_eq!(
            [state.root_15, state.root_30, state.root_60],
            [state.root_mass, 0., 0.]
        );
        assert!((state.canopy_fraction - 0.040972736).abs() < 1e-7);
        // With scheduled senescence the cap updates shared RDMAX. The
        // following uncapped tree uses the reduced crop depth.
        crop.residue_line[7] = 0.005;
        let prior = plant.root;
        day.grow(&mut state, &mut plant, &crop, true, 0.02, 0.8, 0.6)
            .unwrap();
        assert_eq!(plant.root, prior);
        assert_eq!(state.root_mass, 0.005);
        assert_eq!(depth.get(), Some(0.6));
        crop.residue_line[7] = 0.5;
        day.grow(&mut state, &mut plant, &crop, true, 0.02, 0.8, 1.4)
            .unwrap();
        assert!((plant.root - 0.2004).abs() < 1e-7);
        assert_eq!(plant.lai, 4. * plant.cover);
        assert!(state.root_30 > 0.);
        assert!((state.root_15 + state.root_30 - state.root_mass).abs() < 1e-8);
        plant.cover = 1.;
        assert!(
            Day { code: 0, ..day }
                .grow(&mut state, &mut plant, &crop, false, 0.02, 0.8, 1.4)
                .is_err()
        );
    }
}
