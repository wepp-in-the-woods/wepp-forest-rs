//! Each experimental branch replaces just this module.
use super::contract::{Input, Output};

pub const NAMES: &[&str] = &[];

pub fn simulate(name: &str, _input: &Input<'_>) -> Result<Output, String> {
    Err(format!("unknown candidate {name}"))
}
