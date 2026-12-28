"""Manual Chromium checks for offline downloads and the built project site."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def check(browser, url, width, out):
    p = browser.new_page(viewport={"width": width, "height": 900})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    offline = url.startswith("file:")
    if offline:
        p.context.set_offline(True)
    response = p.goto(url)
    assert offline or response.ok
    p.wait_for_function(
        "document.querySelector('#loading').hidden || document.querySelector('#loading').innerText.includes('Unable')"
    )
    assert not errors, errors
    loc = p.locator
    for basin in ("blackwood", "cedar"):
        black = basin == "blackwood"
        loc("#basin").select_option(basin)
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert loc("#subdaily").is_visible() == black
        assert loc("#observedSnow").is_visible() == black
        assert loc("#classes tbody tr").count() == (5 if black else 2)
        p.evaluate("window.scrollTo(0,0)")
        p.screenshot(path=str(out / f"{basin}-{width}.png"))
        with (HERE / basin / "fit.csv").open() as f:
            scores = list(csv.DictReader(f))
        for period in dict.fromkeys(r["period"] for r in scores):
            loc("#period").select_option(period)
            for mask, step in [("measured", "monthly"), ("all", "daily")]:
                loc("#mask").select_option(mask)
                loc("#step").select_option(step)
                ref = [
                    r
                    for r in scores
                    if (r["period"], r["mask"], r["step"]) == (period, mask, step)
                ]
                for row, x in zip(loc("#fitTable tbody tr").all(), ref, strict=True):
                    assert row.locator("td").all_text_contents()[2:5] == [
                        f"{float(x[k]):.4f}" for k in ("nse", "kge", "joint")
                    ]
        loc("#year").select_option("1997")
        loc("#window").select_option("late")
        loc("#hydro svg").press("Home")
        assert "1997-08-01" in loc("#hydro .reading").inner_text()
        loc("#hydro svg").press("ArrowRight")
        assert "1997-08-02" in loc("#hydro .reading").inner_text()
        loc("#window").select_option("all")
        loc("#hill").select_option("1")
        loc("#term").select_option("soil")
        loc("#cycle svg").hover()
        loc("#event").select_option(index=1)
        assert loc("#event").input_value() in loc("#flood .reading").inner_text()
        p.evaluate("document.getElementById('events').scrollIntoView()")
        p.screenshot(path=str(out / f"{basin}-events-{width}.png"))
        if black:
            loc("#control").select_option("Survey")
            assert "Survey" in loc("#cycle .reading").inner_text()
            loc("#storm").select_option("2017-01-08")
            loc("#pulse svg").press("Home")
            assert "2017-01-08" in loc("#pulse .reading").inner_text()
            assert loc("#flights tbody tr").count() == 3
        loc("#dataset").select_option("hills")
        with p.expect_download() as dl:
            loc("#download").click()
        with dl.value.path().open() as f:
            assert len(list(csv.DictReader(f))) == (601 if black else 864)
        if not offline:
            for link in loc("a[href]").evaluate_all("nodes=>nodes.map(n=>n.href)"):
                if link.startswith("http://127.0.0.1"):
                    assert p.request.get(link).ok, link
        assert not errors, errors
    print(width, url, "passed", flush=True)
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for target in ((HERE / "boundary.html").as_uri(), *sys.argv[2:]):
            for width in (1360, 390):
                check(browser, target, width, Path(sys.argv[1]))
        browser.close()
