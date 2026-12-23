// Only in the S2 archived copy. Keep each trial on the same input,
// with fresh drivers, enrichment state and loads.
thread_local! {
    static REFINEMENT: std::cell::Cell<usize> = const { std::cell::Cell::new(1) };
}
fn points() -> usize {
    (DIRECT_WAVE1_GRID_POINTS - 1) * REFINEMENT.get() + 1
}
fn spacing() -> f64 {
    WAVE1_GRID_DX / REFINEMENT.get() as f64
}

pub fn compute_direct_wave1_continuity_quantum(
    inputs: &DirectWave1ContinuityInputs,
    exempt: bool,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    let original = station_trial(inputs, exempt);
    let Err(DirectRuntimeError::DirectClosureToleranceExceeded {
        field: "erosion.wave1.flux_closure",
    }) = original
    else {
        return original;
    };
    // Four successive halvings for this experiment. Any other
    // error or failure on the finest grid still stops the run.
    let mut result = None;
    for subdivision in [2, 4, 8, 16] {
        REFINEMENT.set(subdivision);
        let trial = station_trial(inputs, exempt);
        REFINEMENT.set(1);
        match trial {
            Ok(r) => {
                if result.is_none() {
                    result = Some(r);
                }
            }
            Err(DirectRuntimeError::DirectClosureToleranceExceeded {
                field: "erosion.wave1.flux_closure",
            }) if subdivision < 16 => {
                result = None;
            }
            Err(e) => return Err(e),
        }
    }
    Ok(result.unwrap())
}
