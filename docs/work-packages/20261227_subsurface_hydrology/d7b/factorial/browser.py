"""Check offline and project-path navigation, charts, selectors and CSV."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def check(browser, url, width, out):
    p = browser.new_page(viewport={"width": width, "height": 920})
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
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert loc("#runs tbody tr").count() == 8 and loc("#risks tbody tr").count() == 7
    p.screenshot(path=out / f"cedar-{width}.png")
    loc("#period").select_option("1995–2003")
    loc("#mask").select_option("measured")
    assert "3,049" in loc("#sample").inner_text()
    loc("#step").select_option("monthly")
    assert "103 monthly" in loc("#sample").inner_text()
    loc('[data-key="both04"]').press("Enter")
    assert loc("#right").input_value() == "both04"
    loc("#event").select_option("1999-11-25")
    assert "42.76" in loc("#flood .reading").inner_text()
    loc("#flood svg").press("ArrowRight")
    assert "1999-11-26" in loc("#flood .reading").inner_text()
    loc("#variable").select_option("base")
    loc("#state svg").hover()
    assert "Groundwater release" in loc("#monthly .key").inner_text()
    p.evaluate("document.getElementById('storms').scrollIntoView()")
    p.screenshot(path=out / f"flood-{width}.png")
    loc("#year").select_option("2003")
    loc("#span").select_option("summer")
    loc("#hydro svg").press("Home")
    assert "2003-08-01" in loc("#hydro .reading").inner_text()
    loc('nav a[href="#conclusions"]').click()
    assert "88%" in loc("#contrast .case").first.inner_text()
    assert "48%" in loc("#contrast .case").last.inner_text()
    p.screenshot(path=out / f"conclusions-{width}.png")
    for i, date in enumerate(("1994-10-27", "1999-11-25")):
        loc("#contrast button").nth(i).press("Enter")
        assert loc("#event").input_value() == date
        assert loc("#left").input_value() == "half" and loc("#right").input_value() == "both"
        assert loc("#variable").input_value() == "soil"
        assert date in loc("#flood .reading").inner_text()
    loc("#dataset").select_option("summary")
    with p.expect_download() as download:
        loc("#download").click()
    with download.value.path().open() as f:
        rows = list(csv.DictReader(f))
        assert len(rows) == 8 and rows[0]["model"] == "map"
        assert abs(float(rows[0]["kge"]) - 0.750735375107) < 1e-9
    loc('nav a[href="#references"]').press("Enter")
    assert loc("#references").is_visible()
    citations = loc('a[href^="#ref-"]').evaluate_all("as => as.map(a => a.hash.slice(1))")
    entries = loc("#references li").evaluate_all("items => items.map(item => item.id)")
    assert entries and sorted(set(citations)) == sorted(entries)
    assert loc("#references li a").count() == len(entries)
    loc('a[href="#ref-brooks-2010"]').press("Enter")
    assert loc("#ref-brooks-2010:target").is_visible()
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    p.screenshot(path=out / f"references-{width}.png")
    if not offline:
        for link in loc("a[href]").evaluate_all("nodes=>nodes.map(n=>n.href)"):
            if link.startswith("http://127.0.0.1"):
                assert p.request.get(link).ok, link
    assert not errors, errors
    print(width, url, "passed", flush=True)
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for target in sys.argv[2:] or [(HERE / "cedar.html").as_uri()]:
            for width in (1360, 390):
                check(b, target, width, Path(sys.argv[1]))
        b.close()
