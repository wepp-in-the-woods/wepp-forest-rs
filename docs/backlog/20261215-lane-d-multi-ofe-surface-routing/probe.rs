//! Scratch check for the management readers and one prescribed late pulse.
use laned_review::ofe_routing::cascade::{CascadeSegment, route_single_ofe};
use laned_review::ofe_routing::kinematic_wave::{CellParameters, KinematicWaveMesh};
use openwepp_input_contract::parsers::management::{
    ParseMode, PlantScenarioData, parse_management_document_from_path, parse_management_from_path,
};

fn main() {
    const HOUR: f64 = 3600.0;
    const WIDTH_M: f64 = 10.0;
    const LENGTH_M: f64 = 100.0;
    const EXCESS_M: f64 = 0.010;
    const RAIN_M: f64 = 0.020;
    let mode = ParseMode::Compatibility;
    assert!(parse_management_from_path("forest.man.yaml", mode).is_err());
    for path in ["legacy.man", "forest.man.yaml", "native.man"] {
        let p = parse_management_document_from_path(path, mode).unwrap();
        let plant = &p.registries.plants[0];
        let routing = match &plant.data {
            PlantScenarioData::Cropland(c) => c.routing,
            PlantScenarioData::Forest(f) => f.routing,
        };
        println!("{path} {} {} {routing:?}", p.datver, plant.meta.landuse);
        assert_eq!(routing.is_some(), path != "legacy.man");
        if path != "native.man" {
            continue;
        }
        let r = routing.unwrap();
        let mut cell = CellParameters::bare(0.05, r.skin_friction_coefficient_ko);
        cell.drag_coefficient = r.form_drag_coefficient;
        cell.element_tip_height_m = r.roughness_element_height_m;
        cell.roughness_concentration = r.roughness_concentration;
        cell.vegetation_drag_coefficient = r.vegetation_drag_coefficient;
        cell.leaf_area_index = 1.0;
        cell.canopy_height_m = 0.5;
        let segment = CascadeSegment {
            mesh: KinematicWaveMesh::uniform(LENGTH_M, 20, cell),
            width_m: WIDTH_M,
        };
        // Donor active defaults in direct_runtime/laned_active.rs. Include six drain hours.
        let hours = (1..30).map(|h| f64::from(h) * HOUR).collect::<Vec<_>>();
        let rate = |t: f64, depth: f64| {
            if (23.0 * HOUR..24.0 * HOUR).contains(&t) {
                depth / HOUR
            } else {
                0.0
            }
        };
        let res = route_single_ofe(
            &segment,
            &|_, t| rate(t, EXCESS_M),
            &|t| rate(t, RAIN_M),
            None,
            &hours,
            30.0 * HOUR,
            HOUR / 4.0,
            300.0,
        )
        .unwrap();
        let (day, tail) = res.outlet_bin_outflow_m2.split_at(24 * 4);
        let before = day.iter().sum::<f64>() * WIDTH_M;
        let after = tail.iter().sum::<f64>() * WIDTH_M;
        let held = res.mass_balance.storage_change_m2 * WIDTH_M;
        let clamp = res.mass_balance.positivity_clamp_m2 * WIDTH_M;
        let residual = LENGTH_M * WIDTH_M * EXCESS_M - before - after - held;
        println!(
            "m³ before={before} after={after} held={held} clamp={clamp} unadjusted_residual={residual}"
        );
    }
}
