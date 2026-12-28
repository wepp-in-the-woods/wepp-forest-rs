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
    assert "-14.9 mm" in loc("#stats").inner_text()
    p.screenshot(path=out / f"depth-{width}.png")
    loc("#hill").select_option("11")
    assert loc("#ofe").input_value() == "1"
    loc("#hill").press("ArrowDown")
    assert loc("#hill").input_value() == "12"
    p.evaluate("document.querySelector('#maps').scrollIntoView()")
    p.screenshot(path=out / f"maps-{width}.png")
    loc("#soil").scroll_into_view_if_needed()
    x, y = p.evaluate(
        """()=>{const c=el("soil"), k=grid.findIndex((v,i)=>v>20 && i>grid.length*.42 && i%c.width>c.width*.32 && grid[i+1]===v && grid[i+c.width]===v);return [(k%c.width+1)*c.clientWidth/c.width,(Math.floor(k/c.width)+1)*c.clientHeight/c.height]}"""
    )
    loc("#soil").click(position={"x": x, "y": y})
    assert loc("#hill").input_value() != "12"
    loc("#model").select_option("NASD")
    assert "96.5%" in loc("#choice").inner_text()
    loc('#compare button[data-key="ESD"]').click()
    assert "+56.3 mm" in loc("#stats").inner_text()
    loc("#model").select_option("CESD")
    loc('#limits button[data-key="pixel"]').press("Enter")
    assert "-282.1 mm" in loc("#stats").inner_text()
    loc("#policy").select_option("limit")
    loc("#basin").select_option("blackwood")
    assert "+329.2 mm" in loc("#stats").inner_text()
    loc("#policy").select_option("survey")
    assert "-11.1 mm" in loc("#stats").inner_text()
    loc("#policy").select_option("limit")
    loc("#which").select_option("used")
    loc("#metric").select_option("4")
    assert "plant" in loc("#diff").inner_text()
    loc("#ofe").select_option("2")
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for button, n in [("download", 2335), ("summaries", 30)]:
        with p.expect_download() as dl:
            loc("#" + button).click()
        with dl.value.path().open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == n
        if n == 2335:
            avg = (
                sum(float(r["drain_delta_m3"]) for r in rows)
                * 1000
                / sum(float(r["area_m2"]) for r in rows)
            )
            assert abs(avg - 329.164811) < 0.00001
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
        for target in sys.argv[2:] or [(HERE / "regolith.html").as_uri()]:
            for width in (1360, 390):
                check(b, target, width, Path(sys.argv[1]))
        b.close()
