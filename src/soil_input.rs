//! Resolve the immutable base plus one optional specialization per OFE.
//! Matches WEPPpy c2a61084b, WeppSoilUtil.to_7778disturbed and prep_multi_ofe_hillslope.
//! V7778 is the common numerical boundary for direct input and compatibility export.
use openwepp_input_contract::parsers::soil::{self, SoilProfile};
use serde::Deserialize;
use std::{error::Error, fmt::Write, fs, path::Path};

mod fractional;
pub use fractional::Hillslope;
pub(crate) use fractional::Surface;

type Result<T> = std::result::Result<T, Box<dyn Error>>;
const SURFACE_MM: f64 = 200.;
const UPPER_MM: f64 = 500.;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Document<T = Ofe> {
    schema: String,
    frost_and_conductivity_adjustment: bool,
    ofes: Vec<T>,
    #[serde(default)]
    preparation: Preparation,
}

#[derive(Default, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Preparation {
    initial_saturation_fraction: Option<f64>,
    bottom_conductivity_mm_h: Option<f64>,
    minimum_depth_mm: Option<f64>,
    maximum_depth_mm: Option<f64>,
    upper_lateral_to_vertical_ratio: Option<f64>,
    lower_lateral_to_vertical_ratio: Option<f64>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Ofe {
    source_key: Option<String>,
    name: String,
    texture: String,
    soil_albedo: f64,
    initial_saturation_fraction: f64,
    interrill_erodibility_kg_s_m4: f64,
    rill_erodibility_s_m: f64,
    critical_shear_pa: f64,
    layers: Vec<Layer>,
    bottom_boundary: Boundary,
    specialization: Option<Specialization>,
}

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Layer {
    bottom_mm: f64,
    fine_earth_bulk_density_g_cm3: f64,
    vertical_ksat_mm_h: f64,
    lateral_to_vertical_ratio: f64,
    prepared_fc_m3_m3: f64,
    prepared_wp_m3_m3: f64,
    sand_pct: f64,
    clay_pct: f64,
    organic_matter_pct: f64,
    cec_meq_per_100g: f64,
    rock_dry_mass_pct: f64,
}

#[derive(Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Boundary {
    enabled: u8,
    thickness_mm: f64,
    conductivity_mm_h: f64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Specialization {
    lookup: String,
    land_use: Option<String>,
    texture: Option<String>,
    interrill_erodibility_kg_s_m4: Option<Override>,
    rill_erodibility_s_m: Option<Override>,
    critical_shear_pa: Option<Override>,
    surface_ksat_mm_h: Option<Override>,
    bottom_conductivity_mm_h: Option<Override>,
    remove_first_layer_at_organic_matter_pct: Option<f64>,
    first_layer_bulk_density_g_cm3: Option<f64>,
    first_layer_retention: Option<Retention>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Retention {
    prepared_wp_m3_m3: f64,
    prepared_fc_m3_m3: f64,
}

#[derive(Deserialize)]
#[serde(untagged, deny_unknown_fields)]
enum Override {
    Set(f64),
    Scale { multiply: f64 },
}

fn apply(field: &mut f64, value: &Option<Override>) -> Result<()> {
    let Some(value) = value else { return Ok(()) };
    *field = match value {
        Override::Set(v) => *v,
        Override::Scale { multiply } => {
            nonnegative(*multiply)?;
            *field * multiply
        }
    };
    nonnegative(*field)
}

fn nonnegative(value: f64) -> Result<()> {
    if value.is_finite() && value >= 0. {
        Ok(())
    } else {
        Err("expected a finite nonnegative soil value".into())
    }
}

fn label(s: &str) -> Result<String> {
    if s.trim().is_empty() || s.contains(['\r', '\n', '\0']) {
        return Err("invalid soil label".into());
    }
    if !s.contains('\'') {
        return Ok(format!("'{s}'"));
    }
    if s.contains('"') {
        return Err("soil label cannot contain both quote styles".into());
    }
    Ok(format!("\"{s}\""))
}

impl Ofe {
    fn validate(&self) -> Result<()> {
        if self.layers.is_empty()
            || !(0. ..=1.).contains(&self.soil_albedo)
            || !(0. ..=1.).contains(&self.initial_saturation_fraction)
            || self.bottom_boundary.enabled > 1
        {
            return Err("invalid soil dimensions, albedo, saturation or bottom flag".into());
        }
        for v in [
            self.interrill_erodibility_kg_s_m4,
            self.rill_erodibility_s_m,
            self.critical_shear_pa,
            self.bottom_boundary.thickness_mm,
            self.bottom_boundary.conductivity_mm_h,
        ] {
            nonnegative(v)?;
        }
        let mut top = 0.;
        for l in &self.layers {
            if !l.bottom_mm.is_finite() || l.bottom_mm <= top {
                return Err("layer bottoms must be finite and strictly increasing".into());
            }
            top = l.bottom_mm;
            if !(0. <= l.prepared_wp_m3_m3
                && l.prepared_wp_m3_m3 <= l.prepared_fc_m3_m3
                && l.prepared_fc_m3_m3 <= 1.)
                || l.fine_earth_bulk_density_g_cm3 <= 0.
                || l.sand_pct + l.clay_pct > 100.
                || [
                    l.sand_pct,
                    l.clay_pct,
                    l.organic_matter_pct,
                    l.rock_dry_mass_pct,
                ]
                .iter()
                .any(|x| !(0. ..=100.).contains(x))
            {
                return Err("invalid layer retention, density or composition".into());
            }
            for v in [
                l.fine_earth_bulk_density_g_cm3,
                l.vertical_ksat_mm_h,
                l.lateral_to_vertical_ratio,
                l.cec_meq_per_100g,
            ] {
                nonnegative(v)?;
            }
        }
        Ok(())
    }

    fn split_surface(&mut self) {
        if let Some(i) = self.layers.iter().position(|l| l.bottom_mm >= SURFACE_MM)
            && self.layers[i].bottom_mm > SURFACE_MM
        {
            let mut upper = self.layers[i].clone();
            upper.bottom_mm = SURFACE_MM;
            self.layers.insert(i, upper);
        }
    }

    fn resolve(&mut self, p: &Preparation) -> Result<()> {
        self.validate()?;
        self.split_surface();
        let mut developed = false;
        if let Some(s) = &self.specialization {
            developed = s
                .land_use
                .as_ref()
                .is_some_and(|name| name.to_ascii_lowercase().contains("developed"));
            apply(
                &mut self.interrill_erodibility_kg_s_m4,
                &s.interrill_erodibility_kg_s_m4,
            )?;
            apply(&mut self.rill_erodibility_s_m, &s.rill_erodibility_s_m)?;
            apply(&mut self.critical_shear_pa, &s.critical_shear_pa)?;
            for l in self
                .layers
                .iter_mut()
                .take_while(|l| l.bottom_mm <= SURFACE_MM)
            {
                apply(&mut l.vertical_ksat_mm_h, &s.surface_ksat_mm_h)?;
            }
            if let Some(limit) = s.remove_first_layer_at_organic_matter_pct {
                if !(0. ..=100.).contains(&limit) {
                    return Err("invalid organic matter limit".into());
                }
                if self.layers[0].organic_matter_pct >= limit {
                    self.layers.remove(0);
                }
            }
            let first = self
                .layers
                .first_mut()
                .ok_or("specialization removes every layer")?;
            if let Some(bd) = s.first_layer_bulk_density_g_cm3 {
                if !(0.6..=2.2).contains(&bd) {
                    return Err("disturbed bulk density outside 0.6 to 2.2 g/cm3".into());
                }
                first.fine_earth_bulk_density_g_cm3 = bd;
                if let Some(r) = &s.first_layer_retention {
                    first.prepared_wp_m3_m3 = r.prepared_wp_m3_m3;
                    first.prepared_fc_m3_m3 = r.prepared_fc_m3_m3;
                }
            } else if s.first_layer_retention.is_some() {
                return Err("retention override requires first-layer density".into());
            }
            apply(
                &mut self.bottom_boundary.conductivity_mm_h,
                &s.bottom_conductivity_mm_h,
            )?;
        }
        self.split_surface();
        if let Some(v) = p.initial_saturation_fraction {
            self.initial_saturation_fraction = v;
        }
        if let Some(k) = p.bottom_conductivity_mm_h {
            nonnegative(k)?;
            if !developed {
                self.bottom_boundary.conductivity_mm_h = k;
            }
        }
        for d in [p.minimum_depth_mm, p.maximum_depth_mm]
            .into_iter()
            .flatten()
        {
            if !d.is_finite() || d <= 0. {
                return Err("expected positive soil depth in mm".into());
            }
        }
        if let Some(d) = p.minimum_depth_mm {
            let last = self.layers.last_mut().unwrap();
            last.bottom_mm = last.bottom_mm.max(d);
        }
        if let Some(d) = p.maximum_depth_mm
            && let Some(i) = self.layers.iter().position(|l| l.bottom_mm >= d)
        {
            self.layers.truncate(i + 1);
            self.layers[i].bottom_mm = d;
        }
        for v in [
            p.upper_lateral_to_vertical_ratio,
            p.lower_lateral_to_vertical_ratio,
        ]
        .into_iter()
        .flatten()
        {
            if !v.is_finite() || v < 1. {
                return Err("anisotropy override must be finite and at least one".into());
            }
        }
        for l in &mut self.layers {
            if let Some(ratio) = if l.bottom_mm <= UPPER_MM {
                p.upper_lateral_to_vertical_ratio
            } else {
                p.lower_lateral_to_vertical_ratio
            } {
                l.lateral_to_vertical_ratio = ratio;
            }
        }
        self.split_surface();
        self.validate()
    }

    fn render(&self, text: &mut String) -> Result<()> {
        writeln!(
            text,
            "{} {} {} {} {} {} {} {}",
            label(&self.name)?,
            label(&self.texture)?,
            self.layers.len(),
            self.soil_albedo,
            self.initial_saturation_fraction,
            self.interrill_erodibility_kg_s_m4,
            self.rill_erodibility_s_m,
            self.critical_shear_pa
        )?;
        for l in &self.layers {
            writeln!(
                text,
                "{} {} {} {} {} {} {} {} {} {} {}",
                l.bottom_mm,
                l.fine_earth_bulk_density_g_cm3,
                l.vertical_ksat_mm_h,
                l.lateral_to_vertical_ratio,
                l.prepared_fc_m3_m3,
                l.prepared_wp_m3_m3,
                l.sand_pct,
                l.clay_pct,
                l.organic_matter_pct,
                l.cec_meq_per_100g,
                l.rock_dry_mass_pct
            )?;
        }
        let b = &self.bottom_boundary;
        writeln!(
            text,
            "{} {} {}",
            b.enabled, b.thickness_mm, b.conductivity_mm_h
        )?;
        Ok(())
    }
}

fn render(yaml: &str) -> Result<String> {
    if v2(yaml)? {
        return fractional::export(yaml);
    }
    render_document(serde_yaml_ng::from_str(yaml)?)
}

fn v2(yaml: &str) -> Result<bool> {
    let value: serde_yaml_ng::Value = serde_yaml_ng::from_str(yaml)?;
    Ok(value.get("schema").and_then(|x| x.as_str()) == Some("wepp-forest-soil-v2"))
}

fn render_document(mut doc: Document) -> Result<String> {
    if doc.schema != "wepp-forest-soil-v1" || doc.ofes.is_empty() {
        return Err("expected wepp-forest-soil-v1 with at least one OFE".into());
    }
    let mut text = "7778\n".to_string();
    for (i, o) in doc.ofes.iter_mut().enumerate() {
        o.resolve(&doc.preparation)
            .map_err(|e| format!("OFE {}: {e}", i + 1))?;
        if let Some(k) = &o.source_key {
            writeln!(text, "# OFE {} source {}", i + 1, label(k)?)?;
        }
        if let Some(s) = &o.specialization {
            writeln!(text, "# OFE {} specialization {}", i + 1, label(&s.lookup)?)?;
            if let Some(t) = &s.texture {
                writeln!(text, "# texture {}", label(t)?)?;
            }
        }
    }
    writeln!(
        text,
        "Any comments:\n{} {}",
        doc.ofes.len(),
        u8::from(doc.frost_and_conductivity_adjustment)
    )?;
    for o in &doc.ofes {
        if o.bottom_boundary != doc.ofes[0].bottom_boundary {
            return Err("Forest requires a common resolved bottom boundary across OFEs".into());
        }
        o.render(&mut text)?;
    }
    Ok(text)
}

fn parse(text: &str) -> Result<SoilProfile> {
    Ok(soil::parse_soil(
        text,
        soil::SoilParserOptions {
            mode: soil::ParserMode::Compatibility,
            allow_legacy_aliases: true,
            ..Default::default()
        },
    )?)
}

pub fn read(path: &Path) -> Result<Hillslope> {
    let text = fs::read_to_string(path)?;
    if path.extension().is_some_and(|ext| ext == "yaml") {
        if v2(&text)? {
            return fractional::load(&text);
        }
        parse(&render_document(serde_yaml_ng::from_str(&text)?)?).map(Hillslope::legacy)
    } else {
        parse(&text).map(Hillslope::legacy)
    }
}

pub fn export(yaml: &str) -> Result<String> {
    let text = render(yaml)?;
    parse(&text)?;
    Ok(text)
}

#[cfg(test)]
mod tests {
    use super::*;
    const CEDAR: &str = include_str!("../docs/run-files/v1/cedar.soil.yaml");

    #[test]
    fn specialization_is_replaceable_without_drift() {
        let original = export(CEDAR).unwrap();
        assert!(original.contains("\n200 0.9 100 10 "));
        assert!(original.contains("\n330 0.9 32.4 10 "));
        let doubled = CEDAR.replace(
            "surface_ksat_mm_h: 100.0",
            "surface_ksat_mm_h: {multiply: 2}",
        );
        assert!(export(&doubled).unwrap().contains("\n200 0.9 64.8 10 "));
        let bare = export(CEDAR.split("  specialization:").next().unwrap()).unwrap();
        assert!(bare.contains("\n200 0.9 32.4 10 "));
        assert!(bare.contains("9336240 0.0123 1.5848"));
        assert_eq!(original, export(CEDAR).unwrap());
    }

    #[test]
    fn exact_clip_and_density_after_removal() {
        let yaml=CEDAR.replace("    land_use: forest","    remove_first_layer_at_organic_matter_pct: 12.5\n    first_layer_bulk_density_g_cm3: 1.1\n    first_layer_retention: {prepared_fc_m3_m3: 0.3, prepared_wp_m3_m3: 0.1}\n    land_use: developed")
            + "  minimum_depth_mm: 2000\n  maximum_depth_mm: 330\n  upper_lateral_to_vertical_ratio: 20\n";
        let text = export(&yaml).unwrap();
        assert!(text.contains("\n200 1.1 32.4 20 0.3 0.1 "));
        assert_eq!(text.matches("\n330 ").count(), 1);
        assert!(text.ends_with("1 10000 0.01\n"));
    }

    #[test]
    fn reject_unknown_duplicate_nonfinite_and_incompatible_fields() {
        for (a, b) in [
            ("soil-v1", "soil-v2"),
            ("surface_ksat_mm_h:", "typo:"),
            (
                "surface_ksat_mm_h:",
                "surface_ksat_mm_h: 2\n    surface_ksat_mm_h:",
            ),
            ("100.0\n    interrill", ".nan\n    interrill"),
            ("bottom_mm: 940.0", "bottom_mm: 330.0"),
            ("prepared_fc_m3_m3: 0.3841", "prepared_fc_m3_m3: 0.01"),
        ] {
            assert!(export(&CEDAR.replace(a, b)).is_err(), "{a}");
        }
    }

    #[test]
    fn reject_incompatible_bottom_conditions() {
        let ofe = CEDAR
            .split_once("ofes:\n")
            .unwrap()
            .1
            .split("preparation:")
            .next()
            .unwrap();
        let two = CEDAR.replace(
            "preparation:",
            &format!(
                "{}preparation:",
                ofe.replace("land_use: forest", "land_use: developed")
            ),
        );
        assert!(
            export(&two)
                .unwrap_err()
                .to_string()
                .contains("common resolved bottom")
        );
        let both = two.replace("land_use: developed", "land_use: forest");
        assert_eq!(parse(&export(&both).unwrap()).unwrap().ofes.len(), 2);
    }
}
