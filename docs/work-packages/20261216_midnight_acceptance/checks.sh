#!/usr/bin/env bash
# Run at the repository root. A passing filter with no tests is not evidence.
set -euo pipefail
out=$(realpath "${1:?give a new scratch directory}")
mkdir "$out"
git rev-parse HEAD > "$out/revision"
git status --short > "$out/status"
rustc -Vv > "$out/toolchain"
cargo test --workspace --locked -- --format pretty > "$out/tests.log" 2>&1 || {
    tail -40 "$out/tests.log" >&2
    exit 1
}
grep '^test result:' "$out/tests.log"
grep ' \.\.\. ignored' "$out/tests.log" || true
while read -r id name; do
    if ! grep -Fxq "test $name ... ok" "$out/tests.log"; then
        echo "Missing successful $id test: $name" >&2
        exit 1
    fi
    echo "$id $name"
done > "$out/protections.txt" <<'TESTS'
MR-15 channel::confluence_tests::native_parabolic_mc4_routes_late_pulse_through_midnight
MR-15 channel::confluence_tests::mc4_acceptance_preserves_positive_rates_and_shared_midnight
MR-15 channel::confluence_tests::midnight_only_mc4_export_counts_half_an_interval
MR-15 channel::tests::first_and_last_hour_volumes_close_at_both_inlets
MR-15 channel::tests::hourly_pass_spreads_only_within_each_clock_hour
MR-15 channel::tests::peak_time_preserves_the_wshchr_endpoint_tie_order
MR-16 channel::interval::tests::tributary_pulses_keep_class_and_slot_at_midnight
MR-16 channel::interval::tests::dry_front_settles_only_the_arrivals_before_flow
MR-16 channel::interval::storage::tests::midnight_confluence_carries_both_origins_through_a_dry_day
MR-16 channel::interval::storage::tests::a_pulse_survives_drought_and_repeated_storage_without_losing_its_origin
MR-16 channel::interval::storage::tests::release_uses_the_same_budget_as_fresh_incision
MR-17 mccall_bare_ground_snow_releases_the_storm_only_once
MR-17 continuous::frost::conductivity_tests::p114_shallow_ice_can_thaw_in_the_first_hour
MR-17 continuous::frost::conductivity_tests::early_last_active_hour_publishes_liquid_and_ice_at_day_end
MR-17 continuous::frost::conductivity_tests::first_active_frost_hour_retains_carried_ice_with_daily_liquid
MR-18 impoundment::tests::pond_trials_stop_at_inlet_end_and_midnight
MR-18 impoundment::tests::midnight_losses_rerate_the_1980_culvert
MR-18 impoundment::tests::pond_release_follows_the_accepted_step
MR-18 impoundment::tests::no_flow_handoff_uses_only_sediment_still_suspended
MR-18 impoundment::tests::trace_pond_releases_publish_each_sediment_class
TESTS
cargo build --release --locked
cp target/release/wepp-forest-rs "$out/model"
sha256sum "$out/model"
unset WEPP_WQ_BUDGET_FILE WEPP_WQ_CONFIG
packages=docs/work-packages
python3 -B "$packages/20261216_mr02_winter/replay.py" "$out/winter" --verify
python3 -B "$packages/20261216_mr05_mr06_pass/replay.py" "$out/inlet" --verify
python3 -B "$packages/20261216_mr10_mr12_channel/grand_lake.py" "$out/channel" --check-onset
