"""Read-only local index of small job descriptors. Use art export before reusing content."""
import json
import os
import re
from pathlib import Path
import sys

base=Path(os.environ['LOCALAPPDATA'])/'ZennyHarnessArt'
query=sys.argv[1].casefold() if len(sys.argv)>1 else ''
for d in sorted(base.iterdir()):
    if not re.fullmatch('[a-f0-9]{32}',d.name) or d.resolve()!=d:
        continue
    try:
        def descriptor(key):
            file=d/(key+'.json')
            if file.resolve()!=file or file.stat().st_size>262144:
                raise ValueError()
            return json.loads(file.read_bytes())
        receipt=descriptor('done')
        if receipt['status']!='EXPORTED' or receipt['job']!=d.name:
            continue
        plan=descriptor('plan')
        record=dict(job=d.name,version=plan['version'],backend=plan['backend'],method=receipt['method'],
                    source=receipt['plan'],preset=receipt.get('preset'),layers=receipt.get('layers'),
                    template=plan.get('assembly'),material=plan.get('finish'),parent=descriptor('intent').get('parent'))
        record["observations"] = []
        for note in sorted(d.glob("lesson-*.json")):
            try:
                if note.resolve() == note:
                    record["observations"].append(json.loads(note.read_bytes()))
            except (OSError, ValueError, RecursionError):
                continue
        row=json.dumps(record, ensure_ascii=False)
        if query in row.casefold():
            print(json.dumps(record))
    except (KeyError,TypeError,ValueError,OSError,RecursionError,AttributeError):
        continue
