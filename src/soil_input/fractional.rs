//! YAML v2 owns the footprint and one independent lower boundary per OFE.
use super::*;
use serde_yaml_ng::Value;
use soil::{RestrictiveLayer, SoilDatver, SoilOfe};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Footprint {
    source_key: String,
    rock_area_fraction: f64,
    // Value is required even when explicitly null. The inner object is
    // checked by the same closed mineral schema as v1.
    #[serde(deserialize_with = "Value::deserialize")]
    mineral: Value,
    specialization: Option<Specialization>,
}

pub struct Hillslope {
    pub profile: SoilProfile,
    pub(crate) surfaces: Vec<Surface>,
}
pub(crate) struct Surface {
    pub mineral: f64,
    pub bottom: Option<RestrictiveLayer>,
}

impl Hillslope {
    pub(super) fn legacy(profile: SoilProfile) -> Self {
        Self {
            profile,
            surfaces: vec![],
        }
    }
}

fn convert(f: Footprint, prep: &Preparation) -> Result<Option<Ofe>> {
    label(&f.source_key)?;
    if !(0. ..=1.).contains(&f.rock_area_fraction) {
        return Err("rock_area_fraction must be finite and in [0,1]".into());
    }
    if f.rock_area_fraction == 1. {
        if !f.mineral.is_null() || f.specialization.is_some() {
            return Err("full rock requires mineral: null and no soil specialization".into());
        }
        return Ok(None);
    }
    let map = f
        .mineral
        .as_mapping()
        .ok_or("a positive soil area requires a mineral profile")?;
    if map.contains_key("source_key") || map.contains_key("specialization") {
        return Err("source_key and specialization belong on the OFE".into());
    }
    let mut base: Ofe = serde_yaml_ng::from_value(f.mineral)?;
    if let Some(d) = prep.minimum_depth_mm
        && base.layers.last().is_some_and(|l| d > l.bottom_mm)
    {
        return Err("minimum_depth_mm cannot extend a v2 profile".into());
    }
    base.source_key = Some(f.source_key);
    base.specialization = f.specialization;
    Ok(Some(base))
}

fn document(yaml: &str) -> Result<Document<Footprint>> {
    let doc: Document<Footprint> = serde_yaml_ng::from_str(yaml)?;
    if doc.schema != "wepp-forest-soil-v2" || doc.ofes.is_empty() {
        return Err("expected wepp-forest-soil-v2 with at least one OFE".into());
    }
    let p = &doc.preparation;
    if matches!((p.minimum_depth_mm,p.maximum_depth_mm),(Some(a),Some(b)) if a>b) {
        return Err("conflicting soil depth limits".into());
    }
    if doc.ofes.iter().all(|f| f.rock_area_fraction == 1.) && p != &Preparation::default() {
        return Err("soil preparation requires at least one mineral profile".into());
    }
    Ok(doc)
}

pub(super) fn export(yaml: &str) -> Result<String> {
    let doc = document(yaml)?;
    let mut ofes = Vec::new();
    for f in doc.ofes {
        if f.rock_area_fraction != 0. {
            return Err("7778 cannot represent exposed rock".into());
        }
        ofes.push(convert(f, &doc.preparation)?.ok_or("missing mineral profile")?);
    }
    let text = render_document(Document {
        schema: "wepp-forest-soil-v1".into(),
        ofes,
        preparation: doc.preparation,
        frost_and_conductivity_adjustment: doc.frost_and_conductivity_adjustment,
    })?;
    if parse(&text)?
        .ofes
        .iter()
        .any(|o| o.layers.iter().any(|l| l.ksat_mm_h == Some(0.)))
    {
        return Err("legacy 7778 floors zero mineral conductivity".into());
    }
    Ok(text)
}

pub(super) fn load(yaml: &str) -> Result<Hillslope> {
    let doc = document(yaml)?;
    let p = doc.preparation;
    let mut profile = SoilProfile {
        datver: SoilDatver::V7778,
        datver_raw: 7778.,
        datver_alias_applied: false,
        comment: String::new(),
        ntemp: doc.ofes.len(),
        ksflag: doc.frost_and_conductivity_adjustment,
        ofes: Vec::new(),
        restrictive_layer: None,
    };
    let mut surfaces = Vec::new();

    for (i, f) in doc.ofes.into_iter().enumerate() {
        let mineral = 1. - f.rock_area_fraction;
        let resolved = convert(f, &p).map_err(|e| format!("OFE {}: {e}", i + 1))?;
        let bottom = if let Some(mut o) = resolved {
            if let Some(spec) = &o.specialization {
                label(&spec.lookup)?;
                if let Some(texture) = &spec.texture {
                    label(texture)?;
                }
            }
            o.resolve(&p).map_err(|e| format!("OFE {}: {e}", i + 1))?;
            // Reuse the V7778 numerical parser without forcing adjacent
            // profiles to have the same lower boundary.
            let mut text = format!("7778\nAny comments:\n1 {}\n", u8::from(profile.ksflag));
            o.render(&mut text)?;
            let mut one = parse(&text)?;
            profile.ofes.push(one.ofes.remove(0));
            one.restrictive_layer
        } else {
            // Surface identity only. No fabricated horizons or storage.
            profile.ofes.push(SoilOfe {
                slid: "Rock outcrop".into(),
                texid: String::new(),
                nsl: 0,
                salb: 0.,
                sat: 0.,
                ki: 0.,
                kr: 0.,
                shcrit: 0.,
                avke: 0.,
                policy: None,
                layers: vec![],
            });
            None
        };
        surfaces.push(Surface { mineral, bottom });
    }
    Ok(Hillslope { profile, surfaces })
}

#[cfg(test)]
mod tests {
    use super::*;
    const BOUNDARY: &str =
        include_str!("../../docs/work-packages/20261229_rock_outcrop/r6/boundary.soil.yaml");
    const SELECTION: &str = include_str!(
        "../../docs/work-packages/20261229_rock_outcrop/r7/example/selection.soil.yaml"
    );

    #[test]
    fn native_selection_and_r6_endpoints() {
        let selected = load(SELECTION).unwrap();
        assert_eq!(selected.profile.ofes.len(), selected.surfaces.len());
        let hill = load(BOUNDARY).unwrap();
        assert_eq!(hill.surfaces[0].mineral, 0.75);
        let layers = &hill.profile.ofes[0].layers;
        assert_eq!(layers.len(), 2);
        assert_eq!(
            (layers[0].depth_mm, layers[0].ksat_mm_h),
            (200., Some(100.))
        );
        assert_eq!(
            (layers[1].depth_mm, layers[1].ksat_mm_h),
            (330., Some(32.4))
        );
        assert_eq!(hill.surfaces[1].mineral, 0.);
        assert!(hill.profile.ofes[1].layers.is_empty() && hill.surfaces[1].bottom.is_none());
        assert!(super::super::export(BOUNDARY).is_err());
    }

    #[test]
    fn independent_boundaries_and_lossless_export_only() {
        let first = BOUNDARY
            .split("- source_key: synthetic-outcrop")
            .next()
            .unwrap()
            .replace("fraction: 0.25", "fraction: 0");
        let second = first.split_once("ofes:\n").unwrap().1;
        assert!(export(&format!("{first}{second}")).is_ok());
        let pair = format!(
            "{first}{}",
            second.replace("conductivity_mm_h: 0.10", "conductivity_mm_h: 0")
        );
        let hill = load(&pair).unwrap();
        assert_eq!(hill.surfaces[0].bottom.as_ref().unwrap().kslast_mm_h, 0.1);
        assert_eq!(hill.surfaces[1].bottom.as_ref().unwrap().kslast_mm_h, 0.);
        assert!(export(&pair).is_err());
        let zero = first.replace("surface_ksat_mm_h: 100.0", "surface_ksat_mm_h: 0");
        assert_eq!(
            load(&zero).unwrap().profile.ofes[0].layers[0].ksat_mm_h,
            Some(0.)
        );
        assert!(export(&zero).is_err());
    }

    #[test]
    fn refuse_missing_inconsistent_and_duplicate_evidence() {
        for (a, b) in [
            ("fraction: 0.25", "fraction: .nan"),
            ("fraction: 0.25", "fraction: -0.01"),
            ("fraction: 1.0", "fraction: 1.1"),
            ("fraction: 1.0", "fraction: 0.99"),
            ("fraction: 0.25", "fraction: 1.0"),
            ("mineral: null", ""),
            (
                "mineral: null",
                "mineral: null\n  specialization: {lookup: forest}",
            ),
            (
                "name: Mineral control",
                "source_key: nested\n    name: control",
            ),
            ("texture: L", "texture: L\n    texture: CL"),
            ("fraction: 0.25", "fraction: 0.25\n  extra: true"),
            ("ofes:", "preparation: {minimum_depth_mm: 331}\nofes:"),
            (
                "ofes:",
                "preparation: {minimum_depth_mm: 300, maximum_depth_mm: 200}\nofes:",
            ),
        ] {
            assert!(load(&BOUNDARY.replace(a, b)).is_err(), "{a} -> {b}");
        }
    }
}
