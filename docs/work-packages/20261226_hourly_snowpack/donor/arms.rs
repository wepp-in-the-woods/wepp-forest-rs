// Standalone sensitivity experiment. Each invocation runs a single hillslope.
pub(super) fn treatment() -> (bool, bool) {
    static ARM: std::sync::OnceLock<(bool, bool)> = std::sync::OnceLock::new();
    *ARM.get_or_init(|| match std::fs::read_to_string("inflow").unwrap().trim() {
        "same" => (false, false),
        "share" => (true, false),
        "wait" => (false, true),
        "both" => (true, true),
        other => panic!("unexpected experiment {other}"),
    })
}
