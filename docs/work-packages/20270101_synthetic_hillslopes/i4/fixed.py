"""Use the same connected solver in every case, including a one-section control."""

from pathlib import Path


def patch(name, before, after):
    path = Path("src/continuous", name)
    text = path.read_text()
    assert text.count(before) == 1
    path.write_text(text.replace(before, after))


# The separate five-minute peak report needs the single-section surface solver.
patch(
    "driver.rs",
    "let report_peak = hourly_balance",
    "let report_peak = false && hourly_balance",
)
patch(
    "d6.rs",
    "(self.arrivals.len() > 1).then(|| hourly::SurfaceLink {",
    "Some(hourly::SurfaceLink {",
)
patch("d6.rs", "(count > 1).then(|| Refinement {", "Some(Refinement {")
patch("d6.rs", "fn active(&self, hour: usize)", "fn active(&self, _hour: usize)")
patch("d6.rs", "self.hours.get() & (1 << hour) != 0", "true")
