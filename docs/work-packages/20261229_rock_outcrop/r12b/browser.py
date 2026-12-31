"""Exercise local downloads, keyboard controls and the hosted report."""

import csv
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def download(page, button):
    with page.expect_download() as event:
        page.locator(button).click()
    with event.value.path().open() as handle:
        return list(csv.DictReader(handle))


def check(browser, url, width):
    errors = []
    page = browser.new_page(
        viewport={"width": width, "height": 900}, offline=url.startswith("file:")
    )
    page.set_default_timeout(8000)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(url)
    loc = page.locator
    assert not errors, errors
    assert loc("#hill option").count() == 864
    assert loc("#event option").count() == 23
    assert "42.76" in loc("#cursor").inner_text()
    assert loc("#paired tbody tr").count() == 4
    for k in ["recharge", "sept", "surface", "lateral", "autumn", "H_mm_h"]:
        loc("#layer").select_option(k)
        loc("#hill").select_option("793")
        assert "TOPAZ 3471" in loc("#hill option:checked").inner_text()
        assert "Hill 793" in loc("#hillTitle").inner_text()
    loc("#map").evaluate("""canvas=>{
     const i=107*W+276,box=canvas.getBoundingClientRect();
     canvas.dispatchEvent(new MouseEvent("click",{clientX:Math.round(box.left+(i%W+.5)*box.width/W),clientY:Math.round(box.top+(Math.floor(i/W)+.5)*box.height/Y)}));
    }""")
    assert loc("#hill").input_value() == "149"
    hills = download(page, "#csvHill")
    assert len(hills) == 864 and hills[148]["topaz"] == "671"
    for k in ["storage", "lateral", "surface", "recharge", "springs", "q"]:
        loc("#metric").select_option(k)
        loc("#month").press("End")
        assert loc("#monthlyRead").inner_text().startswith("Sep")
        loc("#monthlyPlot svg").click()
        assert not loc("#monthlyRead").inner_text().startswith("Sep")
    for subset, n in [("all", 22), ("dry", 8)]:
        loc("#lowWeeks").select_option(subset)
        weeks = download(page, "#saveLow")
        assert len(weeks) == 3 * n
        assert all(float(w["sim"]) > float(w["obs"]) for w in weeks)
        if subset == "dry":
            assert "1.176" in loc("#lowRead").inner_text()
    for sample, n in [
        ("autumn_no_flags", 22),
        ("other", 77),
        ("all", 100),
        ("autumn", 23),
    ]:
        loc("#sample").select_option(sample)
        assert loc("#event option").count() == n
        loc("#event").press("End")
        assert loc("#event").input_value() in loc("#cursor").inner_text()
    loc("#event").select_option("1994-10-27")
    assert "+3.98" in loc("#contrast").inner_text()
    loc("#event").select_option("1999-11-25")
    assert "-9.80" in loc("#contrast").inner_text()
    loc("#day").press("Home")
    assert "1999-11-22" in loc("#cursor").inner_text()
    loc("#hydro svg").click()
    assert "1999-11-25" in loc("#cursor").inner_text()
    week = download(page, "#save")
    assert len(week) == 7 and week[3]["date"] == "1999-11-25"
    assert round(float(week[3]["H_q"]), 2) == 15.52
    assert round(float(week[3]["C_q"]), 2) == 12.51
    assert float(week[3]["U_q"]) > 0
    assert not any(
        s in loc("main").inner_text() for s in ("NaN", "Infinity", "undefined", "@@")
    )
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if url.startswith("http"):
        for anchor in loc("a").all():
            href = anchor.evaluate("a=>a.href")
            if urlsplit(href).netloc == urlsplit(url).netloc and "#" not in href:
                assert page.request.get(href).ok, href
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
                check(
                    browser,
                    target
                    if target.startswith("http")
                    else Path(target).resolve().as_uri(),
                    width,
                )
