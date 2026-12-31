"""Verify the saved study at its publication path and disconnected from the network."""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
repo = here.parents[3]
report = here/'hillslopes.html'
data = json.loads((here/'data.json').read_text())


def test(browser, url, width, offline):
    page=browser.new_page(viewport={'width':width,'height':900},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.context.set_offline(offline)
    page.goto(url)
    assert not errors,errors
    assert page.locator('#water tbody tr').count()==15
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if not offline:
        for link in page.locator('a').evaluate_all('a=>a.map(e=>e.href)'):
            if link.startswith('http://127.0.0.1:'):
                assert page.request.get(link).ok,link
    page.locator('#detail summary').click()
    page.locator('#geometry').focus()
    page.keyboard.press('Tab')
    assert page.evaluate('document.activeElement.id')=='q'
    assert page.evaluate('document.activeElement.matches(":focus-visible")')
    page.keyboard.press('Home')
    page.keyboard.press('ArrowRight')
    assert page.locator('#hours [aria-current] th').inner_text()=='1'
    page.locator('#l').hover()
    assert page.locator('#hours [aria-current] th').inner_text()=='11'
    page.locator('#hill').focus()
    page.keyboard.press('ArrowDown')
    assert page.locator('#hill').input_value()=='961'
    for case in data['cases']:
        h=str(case['id'])
        page.select_option('#hill',h)
        for cap in ['3','5']:
            page.select_option('#cap',cap)
            for weather in data['storms']:
                page.select_option('#storm',weather)
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                for j,arm in enumerate(['rect','flatwidth','g2']):
                    expected=data['runs'][f'{h}-{cap}-{arm}-{weather}']
                    total=page.locator('#totals tbody tr').nth(j).locator('td').first.inner_text()
                    assert abs(float(total)-expected['surface'])<=.00501
    page.select_option('#hill','1883')
    page.select_option('#cap','3')
    page.select_option('#storm','wet')
    page.locator('#l').press('End')
    expected=data['runs']['1883-3-g2-wet']
    assert f"{expected['l'][23]:.4f}" in page.locator('#readout').inner_text()
    with page.expect_download() as event:
        page.locator('#export').click()
    with event.value.path().open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==9
    assert float(rows[-1]['lateral_h23_mm'])==expected['l'][23]
    assert float(rows[-1]['out_m3'])==expected['bands'][-1]['out']
    with page.expect_download() as event:
        page.locator('#all').click()
    assert json.loads(event.value.path().read_text())==data
    assert not errors,errors
    page.context.close()
    print(browser.version,width,url,'OK')


with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
    (Path(d)/'wepp-forest-rs').symlink_to(Path(sys.argv[1]).resolve())
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=d)) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        base=f'http://127.0.0.1:{server.server_port}/wepp-forest-rs/'
        chromium=pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv)>2 else None)
        for width in (1366,390):
            test(chromium,base+str(report.relative_to(repo/'docs')),width,False)
        test(chromium,report.as_uri(),390,True)
        chromium.close()
        server.shutdown()
