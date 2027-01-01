"""Entry point embedded after the selected modules. No dynamic module or command names."""
import base64
import json
from pathlib import Path


def finish(payload):
    data = json.loads(base64.b64decode(payload))
    src = Path(data['src']) if data['src'] else None
    output = Path(data['output'])
    if data['action'] == 'edit':
        edit(src)
        result = dict(status='OBSERVED', summary='Physical Paint')
    elif data['action'] == 'layers':
        result = revise(src, output, opacity=[(int(data['setting']), float(data['opacity']))])
    elif data['action'] == 'soundtrack':
        output.mkdir()
        recipe = output / 'recipe.json'
        recipe.write_text(data['recipe'], encoding='utf8')
        changes = None
        if data['setting']:
            changes = output / 'edits.json'
            changes.write_text(data['setting'], encoding='utf8')
        mix(recipe, src, output/'audio')
        result = audacity(output/'audio', output/'soundtrack.aup4', changes)
    else:
        raise ValueError('Unknown edit')
    print(json.dumps(result))
