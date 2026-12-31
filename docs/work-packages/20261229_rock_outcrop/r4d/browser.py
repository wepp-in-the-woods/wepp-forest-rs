"""Check the published report and its offline copy at two viewport sizes."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    errors = []
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 900}, offline=offline)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.set_default_timeout(6000)
    loc = page.locator
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert "790" in loc("#worker").inner_text()
    for k in ["hills", "routing", "reader-D0", "reader-A", "soil-compact", "soil-base"]:
        loc("#comparison").select_option(k)
        for metric in ["wall", "cpu", "rss"]:
            loc("#metric").select_option(metric)
            assert loc("#chart svg circle").count() == (1 if k == "hills" else 5)
            assert loc("#timings tbody tr").count() == (1 if k == "hills" else 5)
            assert "NaN" not in loc("#ratio").inner_text()
    loc("#hillRange").press("End")
    assert loc("#hill").input_value() == "864"
    loc("#hill").fill("95")
    loc("#hill").press("Enter")
    assert "Hill 95" in loc("#workerText").inner_text()
    loc("[data-h='198']").press("Enter")
    assert "match exactly" in loc("#workerText").inner_text()
    loc("#largest").click()
    assert loc("#hill").input_value() != "198"
    loc("summary").first.press("Enter")
    assert loc("#groups tbody tr").count() == 5
    assert "97.5%" in loc("#footprint").inner_text()
    loc("#year").press("End")
    assert loc("#selected").inner_text() == "2003"
    loc("#year").press("Home")
    assert loc("#selected").inner_text() == "1980"
    for arm, n in [("A", "536.7"), ("D1", "1,038.6"), ("D0", "1,023.8")]:
        loc("#arm").select_option(arm)
        loc("#highest").press("Enter")
        assert n in loc("#annualBars").inner_text()
        assert "20,736" in loc("#storage").inner_text()
    loc("summary").last.press("Enter")
    assert "compact" in loc("#hashes").inner_text()
    for name in [
        "summary",
        "pairs",
        "per_hill",
        "cases",
        "annual",
        "hills",
        "routes",
        "legacy",
    ]:
        loc("#dataset").select_option(name)
        with page.expect_download() as dl:
            loc("#download").press("Enter")
        assert (
            dl.value.path().read_bytes()
            == Path(__file__).with_name("results").joinpath(name + ".csv").read_bytes()
        )
    if not offline:
        for anchor in loc("header nav a").all():
            assert page.request.get(anchor.evaluate("a => a.href")).ok
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    print(width, url, "ok")
    page.close()


if __name__ == "__main__":
    with (
        sync_playwright() as pw,
        pw.chromium.launch(executable_path=sys.argv[1]) as browser,
    ):
        for arg in sys.argv[2:]:
            for width in (1300, 390):
                check(
                    browser,
                    arg if arg.startswith("http") else Path(arg).resolve().as_uri(),
                    width,
                )
