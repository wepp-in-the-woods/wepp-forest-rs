"""Manual, model-free checks for event summaries and suite isolation."""
import csv
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile

import event_report
import suite


def check():
    case = dict.fromkeys(event_report.GROUP, "fixture")
    # Day 1 crosses an hour, skips one slot, resumes, then skips two slots.
    # On day 2 there is export from storage without new detachment.
    daily = [{"year": "1", "julian_day": str(i), "ofe": "1", "method": "routed", "minutes": "5"}
             for i in (1, 2)]
    daily.append(dict(daily[-1], julian_day="3", method="hourly", minutes="60"))
    records = StringIO()
    writer = csv.writer(records)
    writer.writerow("year julian_day ofe start_min minutes detachment_kg_m deposition_kg_m "
                    "export_kg_m direct_mm return_mm".split())
    for day in (1, 2):
        for start in range(0, 1440, 5):
            active = day == 1 and start in (55, 60, 70, 85)
            writer.writerow([1, day, 1, start, 5, 1e-20 if active else 0, 0,
                             int(day == 2 and start == 0), int(start < 100), 0])
    records.seek(0)
    rows = list(csv.reader(records))
    storm, dry, hourly = event_report.event_rows(case, daily, iter(rows))
    assert storm["erosion_intervals"] == 4 and storm["erosion_runs"] == 3
    assert storm["erosion_discontinuous"] and not storm["direct_discontinuous"]
    assert storm["erosion_windows_min"] == "55-65|70-75|85-90"
    assert storm["erosion_gap_intervals"] == 3 and storm["longest_erosion_gap_intervals"] == 2
    assert dry["erosion_intervals"] == 0 and dry["export_intervals"] == 1
    assert not dry["erosion_discontinuous"] and not dry["export_discontinuous"]
    assert "erosion_intervals" not in hourly
    for broken in (rows[:-1], rows[:2] + rows[1:], rows[:5] + rows[6:]):
        try:
            list(event_report.event_rows(case, daily, iter(broken)))
        except ValueError:
            continue
        raise AssertionError("accepted missing or repeated slot")


def isolation():
    # No production executable or deck is needed for these checks.
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "forbidden"
        try:
            suite.require_manual()
        except SystemExit:
            pass
        else:
            raise AssertionError("a suite import allowed execution")
        for env in ({"CI": "true"}, {"GITHUB_ACTIONS": "true"}, {"PYTEST_CURRENT_TEST": "fixture"}):
            result = subprocess.run([sys.executable, "-B", suite.__file__, output, "--manual-run"],
                                    env=env, capture_output=True, text=True)
            assert result.returncode and "manual investigations" in result.stderr
            assert not output.exists()


if __name__ == "__main__":
    check()
    isolation()
    print("Event and isolation checks passed.")
