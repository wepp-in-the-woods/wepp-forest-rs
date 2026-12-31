"""Render the standalone hillslope study from a saved analysis or a fresh replay."""
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
pages = here.parents[3]/'tools/pages'
study = json.loads(Path(sys.argv[1]).read_text())
old = json.loads((here/'data.json').read_text())
for key in ['runs','cases','sources','forest','eligible','storms','checks']:
    assert study[key] == old[key], key
assert study['terrain']['array_sha256'] == old['terrain']['array_sha256']
styles = '\n'.join((pages/name).read_text() for name in ['theme.css','reports.css'])
template = (here/'study-viewer.html').read_text()
html = template.replace('@styles',styles).replace('@script',(here/'study.js').read_text())
data = json.dumps(study,sort_keys=True,allow_nan=False,separators=(',',':'))
Path(sys.argv[2]).write_text(html.replace('@values',data.replace('<',r'\u003c')))
