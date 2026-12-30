"""Check the paired comparisons and the exported values in Pages and file mode."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def test(browser, url, width):
    errors = []
    page = browser.new_page(
        viewport={"width": width, "height": 930}, offline=url.startswith("file:")
    )
    page.set_default_timeout(20000)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(url)
    loc = page.locator
    assert loc("#event option").count() == 23
    assert loc("#hill option").count() == 864
    assert loc("#material tbody tr").count() == 5
    assert "42.76" in loc("#read").inner_text()
    with page.expect_download() as download:
        loc("#csv").click()
    with download.value.path().open() as handle:
        daily = list(csv.DictReader(handle))
    assert len(daily) == 7 and daily[3]["date"] == "1999-11-25"
    assert daily[3]["F"] == daily[3]["E"] and round(float(daily[3]["obs"]), 2) == 42.76
    loc("#day").press("Home")
    assert "1999-11-22" in loc("#read").inner_text()
    loc("#water svg").click()
    assert "1999-11-25" in loc("#read").inner_text()
    loc("#day").press("End")
    assert "1999-11-28" in loc("#read").inner_text()
    loc("#group").select_option("all")
    assert loc("#event option").count() == 100
    for name in ["other", "autumn_no_flags", "autumn"]:
        loc("#group").select_option(name)
        loc("#event").press("Home")
    loc("#event").select_option("1999-11-25")
    for index in range(9):
        loc("#pair").select_option(str(index))
        loc("#contrast").click()
        assert loc("#toe tbody tr").count() == 2
        assert loc("#material tbody tr").count() >= 1
        assert not any(
            s in loc("main").inner_text()
            for s in ("Infinity", "undefined", "NaN", "@@")
        )
    loc("#pair").select_option("5")
    loc("#hill").select_option("741")
    assert (
        "407.582" in loc("#toe").inner_text() and "16.864" in loc("#toe").inner_text()
    )
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print(url, width, "ok")
    page.close()


if __name__ == "__main__":
    with (
        sync_playwright() as pw,
        pw.chromium.launch(executable_path=sys.argv[1]) as browser,
    ):
        for target in sys.argv[2:]:
            for width in [1280, 390]:
                test(
                    browser,
                    target
                    if target.startswith("http")
                    else Path(target).resolve().as_uri(),
                    width,
                )
