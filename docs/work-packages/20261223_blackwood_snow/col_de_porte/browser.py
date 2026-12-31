"""Manual browser verification. Accept a served Pages URL after the offline copy."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 940}, offline=offline)
    page.set_default_timeout(9000)
    issues = []
    page.on("pageerror", lambda e: issues.append(str(e)))
    page.on("requestfailed", lambda r: issues.append(r.url))
    page.goto(url)
    page.wait_for_selector("#plot svg")
    el = page.locator
    assert el("#clock").inner_text() == "2006-03-24"
    assert "25.18" in el("#values").inner_text()
    el("#show_other").press("Space")
    assert "265.59" in el("#values").inner_text()
    el("#forcing").select_option("reflection")
    assert "126.18" in el("#storage").inner_text()
    assert "25.18" in el("#values").inner_text()
    el("#cursor").press("ArrowRight")
    assert el("#clock").inner_text() == "2006-03-25"
    el("#zoom").press("Enter")
    assert el("#clock").inner_text() == "2006-03-25 12:00"
    el("#measure").select_option("depth")
    assert "Snow depth" in el("#plot").inner_text()
    el("#show_gate").uncheck()
    el("#rain").press("Enter")
    assert page.evaluate("pos===24 && rows.length===71")
    el("#cursor").press("ArrowRight")
    el("#forcing").select_option("hourly")
    assert el("#clock").inner_text() == "2005-12-31 02:00"
    assert "37.53" in el("#values").inner_text()
    with page.expect_download() as task:
        el("#export").click()
    with task.value.path().open() as f:
        rows = list(csv.DictReader(f))
        assert len(rows) == 71 and rows[24]["time"] == "2005-12-31 01:00"
        assert rows[24]["comparison"] == "reflection_bulk"
        for column, expected in [("q1", 31.8), ("q5", 37), ("bulk_out", 37.5253)]:
            assert abs(sum(float(r[column]) for r in rows[24:]) - expected) < 0.001
    el("#sample").select_option("dry_cold")
    assert "3,588" in el("#population").inner_text()
    el("#ref").select_option("q1")
    assert "0.023" in el("#population").inner_text()
    el("#subset").select_option("ice")
    assert (
        "3.29" in el("#timing").inner_text()
        and "64 events" in el("#timingNote").inner_text()
    )
    el("#cold").click()
    page.wait_for_function("loaded===2008")
    assert (
        "2.91" in el("#values").inner_text() and "cold" in el("#readout").inner_text()
    )
    el("#plot").hover(position={"x": 5, "y": 55})
    assert page.evaluate("pos===0")
    el("#year").select_option("1994")
    page.wait_for_function("loaded===1994")
    assert el("#storm").is_disabled()
    el("#measure").select_option("swe")
    el("#forcing").select_option("daily")
    el("#show_gate").check()
    el("#show_other").uncheck()
    assert page.evaluate("""async ()=>{
        let n=0;
        for(let year=1994;year<=2011;year++){
          await change(year);
          if(rows.length*24!==db.winters[year].hours||document.body.scrollWidth>innerWidth)return false;
          for(const [s,time,length] of db.events){
            if(year!==s)continue;
            await change(s,'storm',time);
            if(rows.length!==length+24||rows[24].time!==time||$('plot').innerHTML.includes('NaN'))return false;
            if(rows.some(r=>r.q5==null||r.q1==null||r.depth<=0))return false;
            n++;
          }
        }
        return n===308
    }""")
    if not offline:
        assert "Experimental Forest 4ed576ce" in el(".study-context").inner_text()
        assert el("a.brand").get_attribute("href") == "../package.md.html"
        for href in ["README.md.html", "../package.md.html", "../outflow/outflow.html"]:
            assert page.request.get(
                el('a[href="' + href + '"]').first.evaluate("e=>e.href")
            ).ok
    assert not issues, issues
    print(f"{width} px · 18 winters and 308 events OK · {url}")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for url in [
            Path(__file__).resolve().with_name("replay.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in (1360, 390):
                check(browser, url, width)
        browser.close()
