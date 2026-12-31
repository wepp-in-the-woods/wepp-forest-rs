import csv
import functools
import os
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

x = Path(__file__).parent
file = x / "cedar-anisotropy.html"
temporary = tempfile.TemporaryDirectory()
output = Path(temporary.name)
site = output / "site/wepp-forest-rs"
site.mkdir(parents=True, exist_ok=True)
if not (site / file.name).exists():
    (site / file.name).symlink_to(file)
server = ThreadingHTTPServer(
    ("127.0.0.1", 0),
    functools.partial(SimpleHTTPRequestHandler, directory=output / "site"),
)
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ["chrome"])
    for width in [1240, 390]:
        for offline in [True, False]:
            page = b.new_page(viewport={"width": width, "height": 890}, offline=offline)
            page.set_default_timeout(15000)
            errors = []
            page.on(
                "pageerror", lambda err, errors=errors: errors.append(str(err.stack))
            )
            page.goto(
                file.as_uri()
                if offline
                else sys.argv[1]
                if len(sys.argv) > 1
                else f"http://127.0.0.1:{server.server_port}/wepp-forest-rs/{file.name}"
            )
            loc = page.locator
            assert not errors, errors
            print(
                width,
                "offline",
                offline,
                loc("#selectedTitle").inner_text(),
                page.evaluate("[document.documentElement.scrollWidth,innerWidth]"),
            )
            page.screenshot(path=output / f"head-{width}.png")
            page.screenshot(path=output / f"full-{width}.png", full_page=True)

            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert page.evaluate(
                "Array.from(document.links).filter(a=>a.hash).every(a=>document.getElementById(a.hash.slice(1)))"
            )
            assert loc("#pick").input_value() == "1999-11-25"
            loc("#mainKey button").last.click()
            assert (
                loc('#week [data-series="1"]').evaluate("t=>t.style.opacity") == "0.12"
            )
            loc("#mainKey button").last.press("Enter")
            assert loc('#week [data-series="1"]').evaluate("t=>t.style.opacity") == "1"
            for phase in ["peak", "rise", "fall", "all"]:
                loc("#phase").select_option(phase)
                assert (
                    loc("#strips .outlet").count() == 3
                    and loc("#breakdown tr").count() == 4
                )
            for group, n in [
                ("Autumn", 23),
                ("Autumn unflagged", 22),
                ("All seasons", 100),
                ("Spring", 17),
                ("November", 15),
                ("October", 8),
            ]:
                loc("#pool").select_option(group)
                assert loc("#pick option").count() == n == loc(".tile").count()
                assert str(n) + " flood weeks" in loc("#groupTitle").inner_text()
                assert (
                    loc("#week polyline").count() == loc("#mean polyline").count() == 4
                )
                for label in ["response", "date", "size"]:
                    loc("#sort").select_option(label)
                for scale in ["shared", "local"]:
                    loc("#scale").select_option(scale)
            loc(".tile").first.press("Enter")
            assert loc("#pick").input_value() == "1994-10-27"
            loc("#prev").click()
            assert loc("#pick").input_value() != "1994-10-27"
            loc("#next").press("Enter")
            assert loc("#pick").input_value() == "1994-10-27"
            assert "22.12" in loc("#stats").inner_text()
            for target, element in [("metric", "week"), ("seasonMetric", "months")]:
                for option in loc("#" + target + " option").all():
                    val = option.get_attribute("value")
                    loc("#" + target).select_option(val)
                    assert loc("#" + element + " polyline").count() == (
                        4 if val in ["q", "total"] else 3
                    )
                    loc("#" + element + " input").press("Home")
                    assert loc("#" + element + " input").input_value() == "0"
                    loc("#" + element + " svg").click()
                    assert int(loc("#" + element + " input").input_value()) >= 2
            for option in loc("#season option").all():
                loc("#season").select_option(option.inner_text())
            loc("#pool").select_option("Autumn")
            loc("#pick").select_option("1995-11-28")
            assert "7 estimated" in loc("#flag").inner_text()
            loc("#pick").select_option("1994-10-27")
            loc("#metric").select_option("q")
            for key, n in [("download", 7), ("export", 161)]:
                with page.expect_download() as task:
                    loc("#" + key).click()
                with task.value.path().open() as f:
                    rows = list(csv.DictReader(f))
                assert len(rows) == n
                if n == 7:
                    assert round(float(rows[3]["observed_m3_s"]), 2) == 22.12
                for m in ["10_1", "30_1", "30_3"]:
                    with (x / "results/weeks.csv").open() as f:
                        ref = {
                            (v["model"], v["peak_date"], v["date"]): v["q"]
                            for v in csv.DictReader(f)
                        }
                    assert all(
                        abs(
                            float(ref[m, v["peak_date"], v["date"]])
                            - float(v["q_" + m + "_m3_s"])
                        )
                        < 1e-8
                        for v in rows
                    )
            for ref in ["30_1", "10_1"]:
                loc("#reference").select_option(ref)
                for period in loc("#period option").all():
                    loc("#period").select_option(period.inner_text())
                    assert loc("#flows tr").count() == 17
                    assert loc("#effectbars .delta").count() == (
                        8 if ref == "30_1" else 16
                    )
            with page.expect_download() as report:
                loc("#effectsCSV").click()
            with report.value.path().open() as f:
                assert len(list(csv.DictReader(f))) == 9 * 28
            for metric in ("store", "base", "ET"):
                loc("#effectMetric").select_option(metric)
                loc("#samples input").press("Home")
                assert loc("#samples polyline").count() == 3
                assert loc("#samples input").input_value() == "0"
            loc("#methods summary").click()
            assert loc("#checks").is_visible()
            assert not any(
                t in loc("main").inner_text()
                for t in ["undefined", "Infinity", "NaN", "@@"]
            )
            assert not errors, errors
            page.close()
server.shutdown()

temporary.cleanup()
