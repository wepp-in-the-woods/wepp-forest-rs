"""Re-use the U2 pulse test on both the unchanged and fixed-window resumable wave."""

from record import HERE, sub

U2 = HERE.parent / "u12"


def shadow(wave):
    # Same two substitutions as u12/horizon.py, on a copy of the wave only.
    begin = wave.index("    pub fn advance_observed(")
    end = wave.index("\n    }\n}", begin) + 6
    method = sub(wave[begin:end], "fn advance_observed(", "fn advance_bound(")
    method = sub(
        method, "        rain: f64,", "        rain:f64, window:f64, horizon:f64,"
    )
    method = sub(method, "rain * (left / dt)", "rain * ((horizon - elapsed) / window)")
    assert method.count("rain * (step / dt)") == 2
    return (
        wave
        + "\nimpl Wave {\n"
        + method.replace("rain * (step / dt)", "rain * (step / window)")
        + "\n}\n"
    )


def variants(resume):
    matrix = (U2 / "matrix.rs").read_text()
    # Keep the distributed part. Only replace the whole-day call and callback.
    matrix = (
        matrix[: matrix.index("// Shadow the allocation")]
        + matrix[matrix.index("struct Replay {") :]
    )
    matrix = (
        matrix[: matrix.index("    use std::cell::RefCell;")]
        + """
    let store = |w: &Wave| w.mean().retained_m + w.mean().mobile_m;
    let initial = store(&surface);
"""
        + matrix[matrix.index("    let shape = [(3600.") :]
    )
    i = matrix.index("    let mut entry = [0.; N];")
    matrix = (
        matrix[:i]
        + """
    let day=SurfaceDay::begin(surface,plane,room,forcing,net,area,opening,Recording::Full);
    let (wave,entry)=assemble(day,rooms,pulse,raw);
"""
        + matrix[matrix.index("    assert_eq!(\n        wave.accepted_m3") :]
    )
    matrix = sub(matrix, "super::soil::", "super::super::super::soil::")
    matrix = sub(
        matrix,
        "Wave::u12_retained(surface.len(), 0.0005);",
        "Wave::new(surface.len()); init.retain(0.0005);",
    )
    common = (
        (U2 / "supply.rs").read_text()
        + "\n"
        + matrix
        + "\n"
        + (HERE / "matrix.rs").read_text()
    )
    bound = sub(
        sub(resume, "s.surface.advance_observed(", "s.surface.advance_bound("),
        "water * (seconds / dt),",
        "water,dt,end-now,",
    )
    return (
        "\nmod original {use super::*;\n"
        + common
        + "\n}\nmod bound {\n"
        + bound
        + "\n"
        + (HERE / "compare.rs").read_text()
        + "\n"
        + common
        + "\n}\n"
    )
