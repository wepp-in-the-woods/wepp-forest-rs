set -euo pipefail
cd probe
cargo test --release --locked --lib --config profile.release.lto=false --config profile.release.codegen-units=16 hydraulic_study -- --test-threads=1 "$@" --nocapture
