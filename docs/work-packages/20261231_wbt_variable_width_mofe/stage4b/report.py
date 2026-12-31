"""No runtime dependencies. Build from the frozen data without model execution."""
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
pages=here.parents[3]/'tools/pages'
data=json.loads((here/'data.json').read_bytes())
assert len(data['panels'])==100 and len(data['details'])==36
styles='\n'.join((pages/name).read_text() for name in ['theme.css','reports.css'])
doc=(here/'study-viewer.html').read_text().replace('@styles',styles)
doc=doc.replace('@script',(here/'study.js').read_text())
payload=json.dumps(data,sort_keys=True,allow_nan=False,separators=(',',':'))
dest=Path(sys.argv[1]) if len(sys.argv)>1 else here/'cedar.html'
dest.write_text(doc.replace('@values',payload.replace('<',r'\u003c')))
