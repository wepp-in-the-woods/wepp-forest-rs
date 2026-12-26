"""Check the offline report and optional Pages copy on desktop and mobile."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def verify(browser, url, width):
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 930}, offline=offline)
    page.set_default_timeout(10000)
    issues = []
    page.on("pageerror", lambda e: issues.append(str(e)))
    page.on("requestfailed", lambda r: issues.append(r.url))
    page.goto(url)
    f = page.locator
    page.wait_for_selector("#plot svg")
    assert f("#clock").inner_text() == "2006-03-24"
    for s in ("404.32", "425.00"):
        assert s in f("#values").inner_text()
    f("#cursor").press("ArrowRight")
    assert f("#clock").inner_text() == "2006-03-25"
    f("#zoom").press("Enter")
    assert page.evaluate("rows.length===72 && pos===36")
    f("#plot").hover(position={"x": 6, "y": 45})
    assert page.evaluate("pos===0")
    f("#measure").select_option("depth")
    assert "Snow depth" in f("#plot").inner_text()
    f("#liquid").select_option("melt")
    assert "Modeled melt" in f("#plot").inner_text()
    f("#show_both").uncheck()
    f("#show_both").press("Space")
    assert f("#show_both").is_checked()
    f("#coldNight").click()
    assert f("#clock").inner_text() == "2006-02-01 06:00"
    assert "-10.2 / -0.1" in f("#readout").inner_text()
    assert f("#measure").input_value() == "temp"
    f("#rain").click()
    assert page.evaluate("pos===24 && rows.length===71")
    assert "33.32" in f("#focus").inner_text()
    assert "29.48" in f("#values").inner_text()
    with page.expect_download() as event:
        f("#export").click()
    with event.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
        assert len(rows) == 71 and rows[24]["time"] == "2005-12-31 01:00"
        for k, v in [("q1", 31.8), ("q5", 37), ("both_out", 29.48)]:
            assert abs(sum(float(r[k]) for r in rows[24:]) - v) < 0.01
    f("#sample").select_option("dry_cold")
    assert "3,588" in f("#population").inner_text()
    f("#subset").select_option("combined_match")
    for s in ("56 storms", "15 events", "45 events"):
        assert s in f("#timing").inner_text()
    f("#ref").select_option("q1")
    assert "1 m²" in f("#population").inner_text()
    f("#early").press("Enter")
    page.wait_for_function('rows[pos].time==="2007-03-16"')
    f('[data-open="1994"]').click()
    page.wait_for_function("loaded===1994")
    assert f("#storm").is_disabled()
    assert page.evaluate("""async ()=>{
       let checked=0, hours=0;
       for(let year=1994;year<=2011;year++){
         await change(year);
         if(rows.length*24!==raw.length||document.body.scrollWidth>innerWidth)return false;
         hours+=raw.length;
         for(const [s,time,n] of db.events){
           if(s!==year)continue;
           await change(s,"storm",time);
           if(rows[24].time!==time||rows.length!==n+24||$('storm').value!==time)return false;
           if(!rows.every(r=>r.depth>0 && r.q1!=null && r.q5!=null))return false;
           if($('plot').innerHTML.includes("NaN")||document.body.scrollWidth>innerWidth)return false;
           checked++;
         }
       }
       return checked===308 && hours===103968;
    }""")
    if not offline:
        assert "e00c9bad" in f(".study-context").inner_text()
        assert f("a.brand").get_attribute("href") == "../package.md.html"
        for link in page.locator("a[href]").all():
            href = link.get_attribute("href")
            if not href.startswith(("http", "#")):
                assert page.request.get(link.evaluate("e=>e.href")).ok
    assert not issues, issues
    print("18 winters and 308 events OK", width, url)
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path in [
            Path(__file__).resolve().with_name("coupled.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in (1360, 390):
                verify(b, path, width)
        b.close()
