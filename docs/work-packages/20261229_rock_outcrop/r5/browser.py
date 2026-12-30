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
    assert "2,545.66" in loc("#steps").inner_text()
    assert "130.14" in loc("#water").inner_text()
    assert "6.16" in loc("#point").inner_text()
    assert loc("#chart svg polyline").count() == 4
    loc("#day").press("Home")
    assert "Day -3" in loc("#point").inner_text()
    loc("#chart").click()
    assert "Peak day" in loc("#point").inner_text()
    loc("#event").select_option("1999-11-25")
    assert "42.76" in loc("#point").inner_text()
    assert "15.38" in loc("#point").inner_text()
    loc("#shape").press("Space")
    assert "%" in loc("#point").inner_text()
    for name, n in [
        ("all", 100),
        ("other", 77),
        ("early", 12),
        ("late", 11),
        ("autumn_no_flags", 22),
        ("autumn", 23),
    ]:
        loc("#group").select_option(name)
        assert loc("#event option").count() == n + 1
        for m in ("B", "M", "D0", "D1"):
            loc("#case").select_option(m)
            assert m in loc("#flood").inner_text()
            assert "NaN" not in loc("#point").inner_text()
    loc("#event").select_option("1995-11-28")
    assert "7 estimated" in loc("#flags").inner_text()
    loc("#sample").select_option("unflagged")
    assert "7,638" in loc("#budget").inner_text()
    for summary in loc("summary").all():
        summary.press("Enter")
    assert loc("#omit tbody tr").count() == 16
    assert "322.92" in loc("#contacts").inner_text()
    assert "25.1%" in loc("#paths").inner_text()
    assert "112.43" in loc("#proxy").inner_text()
    assert "12.15" in loc("#armor").inner_text()
    assert loc("#dataset option").count() == 14
    for path in sorted(Path(__file__).with_name("results").glob("*.csv")):
        name = path.stem
        print("Checking", name, flush=True)
        # Keep the browser below its burst limit for consecutive downloads.
        page.wait_for_timeout(150)
        loc("#dataset").select_option(name)
        with page.expect_download() as dl:
            loc("#download").press("Enter")
        assert (
            dl.value.path().read_bytes()
            == Path(__file__).with_name("results").joinpath(name + ".csv").read_bytes()
        )
    if not offline:
        for anchor in loc("nav a").all():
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
