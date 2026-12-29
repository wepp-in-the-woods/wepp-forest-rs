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
    assert loc("#hill option").count() == 102 and loc("#storm option").count() == 23
    assert (
        "793" in loc("#hillName").inner_text()
        and "55.0%" in loc("#mixture").inner_text()
    )
    assert "0 cm" in loc("#segment").inner_text()
    loc("#oct").click()
    assert "181.2" in loc("#timeline").inner_text()
    loc("#nov").click()
    assert "375.3" in loc("#timeline").inner_text()
    loc("#series g").first.focus()
    assert "1999-11-22" in loc("#readout").inner_text()
    loc("#stock").select_option("d_fc")
    assert "+0.76" in loc("#stockNote").inner_text()
    loc("#h612").click()
    loc("#h733").click()
    loc("#h149").click()
    assert loc("#ofe").input_value() == "5"
    loc("#partner").click()
    assert "control" in loc("#hillName").inner_text()
    loc("#partner").click()
    assert loc("#hill").input_value() == "149"
    loc("#h1").click()
    loc("#h790").click()
    loc("#ofe").select_option("1")
    loc("#profile g").nth(1).press("Enter")
    assert loc("#ofe").input_value() == "2"
    loc("#mapLayer").select_option(index=1)
    target = page.evaluate("""()=>{
        const rect=canvas.getBoundingClientRect();
        for (let i=0;i<grid.length;i++){
          const v=grid[i],r=cell(v);
          if(!r||r.hill===hill)continue;
          let ok=true;
          for(let a=-3;a<=3;a++)for(let b=-3;b<=3;b++)if(grid[i+a*nx+b]!==v)ok=false;
          if(ok)return [(i%nx+.5)*rect.width/nx,(Math.floor(i/nx)+.5)*rect.height/ny,r.hill,r.ofe];
        }
    }""")
    loc("#map").click(position={"x": target[0], "y": target[1]})
    assert [int(loc("#" + x).input_value()) for x in ("hill", "ofe")] == target[2:]
    loc("#axis").select_option("grade_change_pp")
    loc("#response").select_option("d_arrival")
    loc("#groupWeight").select_option("hill")
    loc("#scatter g").first.press("Enter")
    assert loc("#hill").input_value() == str(page.evaluate("D.contacts[0].hill"))
    loc("#group").select_option("control")
    loc("#weight").select_option("hill")
    assert "0.00 mm" in loc("#summary").inner_text()
    loc("#basin").select_option("blackwood")
    assert "7 / 7" in loc("#matched").inner_text()
    for button, count in [("saveDays", 7), ("saveContacts", 71), ("saveSummary", 11)]:
        with page.expect_download() as dl:
            loc("#" + button).click()
        assert len(dl.value.path().read_text().splitlines()) == count + 1
    if width == 1300 and url.startswith("file:"):
        page.evaluate("""()=>{
            for(const r of D.paired){
                choose(r.hill);
                if(/NaN|undefined|Infinity/.test(document.querySelector('main').innerText))throw Error(hill);
                for(const s of document.querySelectorAll('svg'))if(/NaN|undefined|Infinity/.test(s.innerHTML))throw Error(hill);
            }
        }""")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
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
