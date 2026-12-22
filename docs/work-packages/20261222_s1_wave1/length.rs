// The full OFE is a single physical length. Use its original input
// precision when the dry-toe branch divides efflen by slplen.
// Compare identical continuity operands at the adjacent lengths.
fn length_control(
    inputs: &DirectWave1ContinuityInputs,
    exempt: bool,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    if inputs.peakro_m_s > 0. || inputs.qin_m2_s == 0. {
        return compute_direct_wave1_continuity_quantum(inputs, exempt);
    }
    let mut full = inputs.clone();
    let length = inputs.slplen_m;
    assert_eq!(inputs.efflen_m, f64::from(length as f32));
    full.efflen_m = length;
    let r = compute_direct_wave1_continuity_quantum(&full, exempt)?;
    let replay = |d| {
        let mut alt = inputs.clone();
        alt.efflen_m = d;
        compute_direct_wave1_continuity_quantum(&alt, exempt)
            .map(|a| a.exported_sediment_kg_m * inputs.field_width_m)
    };
    let mixed = replay(inputs.efflen_m)?;
    if mixed != 0. {
        eprintln!(
            "LENGTH {} {} {} {} {} {} {} {}",
            inputs.efflen_m,
            length,
            inputs.qin_m2_s,
            r.inflow_sediment_kg_m * inputs.field_width_m,
            mixed,
            replay(length.next_down())?,
            r.exported_sediment_kg_m * inputs.field_width_m,
            replay(length.next_up())?
        );
    }
    Ok(r)
}
