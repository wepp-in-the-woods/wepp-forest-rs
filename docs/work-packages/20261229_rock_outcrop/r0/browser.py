"""Manual offline / local Pages checks. Pass either the file or the served URL."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    errors = []
    page = browser.new_page(
        viewport={"width": width, "height": 900}, offline=url.startswith("file:")
    )
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    loc = page.locator
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert (
        "793" in loc("#selected").inner_text()
        and "55.0%" in loc("#profile").inner_text()
    )
    assert "64 hills · 67" in loc("#count").inner_text()
    assert "11.1%" in loc("#outcome").inner_text()
    assert "238.1" in loc("#budget").inner_text()
    assert "0 cm" in loc("#restriction").inner_text()
    # Click near the watershed interior and check the selected WEPP identity.
    # The phone viewport maps several 10 m cells into one CSS pixel.
    target = page.evaluate("""() => {
        const rect=canvas.getBoundingClientRect();
        const i=grid.findIndex((v,i)=>{
            if (!v || at(v).hill===793 || i<grid.length/2) return false;
            for(let dy=-5;dy<=5;dy++)for(let dx=-5;dx<=5;dx++){
                if(grid[i+dy*width+dx]!==v)return false
            }
            return true
        });
        return [(i%width+.5)*rect.width/width,
                (Math.floor(i/width)+.5)*rect.height/height,at(grid[i]).hill]
    }""")
    loc("#terrain").click(position={"x": target[0], "y": target[1]})
    assert int(loc("#hill").input_value()) == target[2]
    loc("#terminal").click()
    assert "149" == loc("#hill").input_value()
    loc("#hill").press("ArrowDown")
    assert "150" in loc("#selected").inner_text()
    loc("#layer").select_option("1")
    loc("#layer").select_option("2")
    loc("#filter").select_option("all_forest_origin")
    assert "60 hills" in loc("#count").inner_text()
    loc("#target").select_option("61829")
    assert "7 hills" in loc("#count").inner_text()
    loc("#contacts button").first.click()
    assert "143" in loc("#selected").inner_text()
    loc("#filter").select_option("all")
    assert "8 hills" in loc("#count").inner_text()
    loc("#target").select_option("0")
    assert "68 hills" in loc("#count").inner_text()
    loc("#unit").select_option("61859")
    assert "393 assigned" in loc("#unitInfo").inner_text()
    loc("#component").select_option(label="Zygore")
    assert "H1" in loc("#layers").inner_text()
    loc("#basis").select_option("assigned")
    assert "83.3" in loc("#stores").inner_text()
    loc("#oct").click()
    assert "156.2" in loc("#budget").inner_text()
    loc("#chart g").first.focus()
    assert "1994-10-24" in loc("#hover").inner_text()
    loc("#season").select_option("all")
    assert loc("#date option").count() == 100
    loc("#exposure").select_option("assigned")
    assert "29.7" in loc("#budget").inner_text()
    for button, count in [
        ("exportHills", 71),
        ("exportSurvey", 80),
        ("exportEvents", 100),
    ]:
        with page.expect_download() as dl:
            loc("#" + button).click()
        assert len(dl.value.path().read_text().splitlines()) == count + 1
    page.evaluate("for(let i=1;i<=864;i++){if(!centers.has(i))throw Error(i)}")
    assert page.evaluate(
        "Array.from(document.links).every(a=>!a.hash||document.querySelector(a.hash))"
    )
    assert not errors, errors
    page.close()
    print(width, url, "passed")


if __name__ == "__main__":
    with (
        sync_playwright() as p,
        p.chromium.launch(executable_path=sys.argv[1]) as browser,
    ):
        for url in sys.argv[2:]:
            for width in (1300, 390):
                check(
                    browser,
                    url if url.startswith("http") else Path(url).resolve().as_uri(),
                    width,
                )
