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
report = here/'cedar.html'
data=json.loads((here/'data.json').read_text())

def test(browser,url,width,offline):
    page=browser.new_page(viewport={'width':width,'height':900},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.context.set_offline(offline)
    page.goto(url)
    assert not errors,errors
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if not offline:
        for link in page.locator('a').evaluate_all('a=>a.map(e=>e.href)'):
            if link.startswith('http://127.0.0.1:') and '#' not in link:
                assert page.request.get(link).ok,link
    assert page.locator('#event option').count()==23
    page.locator('#k').focus()
    page.keyboard.press('Tab')
    assert page.evaluate("document.activeElement.id==='day' && document.activeElement.matches(':focus-visible')")
    page.keyboard.press('Home')
    assert page.locator('#when').inner_text()==data['panels'][data['focus'][0]]['date'][0]
    page.locator('#lateral').hover()
    assert page.locator('#day').input_value()=='10'
    for h in data['selections']:
        i=str(h['hill'])
        page.select_option('#hill',i)
        for k in ('10','25'):
            page.select_option('#k',k)
            for j,storm in enumerate(data['focus']):
                page.select_option('#storm',storm)
                page.locator('#day').press('End')
                for z,case in enumerate(('rect','equal','g2')):
                    expected=data['details'][case+k+'-'+i]
                    index=(j+1)*22*len(expected['planes'])-1
                    number=expected['values'][index][expected['columns'].index('lin')]
                    actual=page.locator('#detail tbody tr').nth(z).locator('td').first.inner_text()
                    assert abs(float(actual.replace(',',''))-number)<.00501
    page.select_option('#cohort','25')
    page.select_option('#scope','all')
    assert page.locator('#event option').count()==100
    for stamp in [min(data['panels']),*data['focus']]:
        page.select_option('#event',stamp)
        assert page.locator('#eventTable tbody tr').count()==6
        assert not page.locator('svg').evaluate_all("vs=>vs.some(v=>/NaN|Infinity|undefined/.test(v.outerHTML))")
    page.select_option('#show','25')
    page.uncheck('#prior')
    assert page.locator('#eventTable tbody tr').count()==3
    page.locator('#q').hover()
    assert page.locator('#cursor').input_value()=='10'
    page.locator('#cursor').press('End')
    assert data['panels'][stamp]['date'][-1] in page.locator('#readout').inner_text()
    page.select_option('#mask','autumn_no_flags')
    assert '22 weeks' in page.locator('#scores').inner_text()
    page.select_option('#year','1999')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    with page.expect_download() as event:
        page.locator('#csv').click()
    with event.value.path().open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==22 and float(rows[14]['g225_m3_s'])==data['panels'][stamp]['g225']['q'][14]
    with page.expect_download() as event:
        page.locator('#all').click()
    assert json.loads(event.value.path().read_text())==data
    if not offline:
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(Path(sys.argv[1]).parent/f'cedar-{width}.png'))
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
