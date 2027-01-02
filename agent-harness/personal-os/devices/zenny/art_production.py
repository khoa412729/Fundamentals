"""Appended to one reviewed adapter. Inputs and binaries held by ArtProduction."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def doctor(tools):
    import importlib
    checks = {}
    for name in ('cv2', 'numpy', 'PIL', 'sqlite3', 'tkinter'):
        try:
            module = importlib.import_module(name)
            checks[name] = getattr(module, '__version__', 'IMPORTED')
        except Exception as error:
            checks[name] = type(error).__name__
    for name in ('godot', 'inkscape', 'ffmpeg', 'ffprobe'):
        if not tools.get(name):
            checks[name] = tools.get(name + 'Error', 'UNBOUND')
            continue
        try:
            cmd = [tools[name], '-version' if name.startswith('ff') else '--version']
            raw = subprocess.run(cmd, capture_output=True, check=True, stdin=subprocess.DEVNULL)
            version = (raw.stdout or raw.stderr).decode(errors='replace').strip().splitlines()[0]
            checks[name] = version
            if name == 'godot':
                templates = Path(os.environ['APPDATA'])/'Godot'/'export_templates'
                release = version.split('.official')[0]
                checks['windowsExport'] = {kind: (templates/release/f'windows_{kind}_x86_64.exe').is_file()
                                           for kind in ('debug', 'release')}
        except Exception as error:
            checks[name] = type(error).__name__
    return checks


def vector_style(recipe, source):
    """Reuse design tokens only. Never replay a previous recipe's operations."""
    saved = json.loads(source.read_text(encoding='utf-8-sig'))
    palette = saved.get('palette', {})
    styles = saved.get('typography', {}).get('styles', {})
    if not isinstance(palette,dict) or not isinstance(styles,dict) or not (palette or styles):
        raise ValueError('Select a vector palette or named type styles')
    current = dict(recipe)
    if palette:
        current['palette'] = {**palette, **recipe.get('palette', {})}
    if styles and 'typography' in recipe:
        spec = recipe['typography']
        current['typography'] = dict(spec, styles={**styles, **spec.get('styles', {})})
    return current


def produce(data):
    tools = data['tools']
    if 'recipe' not in data:
        return doctor(tools)
    recipe, out = data['recipe'], Path(data['folder'])
    op = recipe['operation']
    paths = {k: Path(v) for k, v in data['inputs'].items()}
    if op == 'check_motion':
        return preflight_motion(paths['motion'],recipe['settings'])
    if op == 'check_actor':
        parse(paths['plan'].read_bytes())
        return {'valid': True}
    if op == 'check_route':
        settings(recipe['settings'])
        return {'valid': True}
    if op in ('archive','restore'):
        return archive(recipe, paths, out)
    if op == 'compare':
        if 'flipPpd' in recipe:
            return compare(recipe, paths, out, flip=flip_map(recipe['flipPpd']))
        return compare(recipe, paths, out)
    if op == 'cut':
        return cut(Path(tools['ffmpeg']), Path(tools['ffprobe']), recipe, paths, out)
    if op == 'material':
        return material_task(recipe,paths,out)
    if op == 'proofs':
        return proofs(recipe,paths,out)
    if op == 'vector':
        if 'style' in paths:
            recipe = vector_style(recipe,paths.pop('style'))
        return vector_set(tools['inkscape'], recipe, paths, out)
    if op == 'mix':
        src = out / 'sources'
        src.mkdir()
        for key, path in paths.items():
            if not re.fullmatch(r'[\w .-]+\.wav', key, re.I) or path.suffix.lower() != '.wav':
                raise ValueError('Use plain WAV file names')
            with path.open('rb') as inp, (src/key).open('xb') as dest:
                shutil.copyfileobj(inp, dest)
        plan = out/'mix-plan.json'
        plan.write_text(json.dumps(recipe['mix']), encoding='utf8')
        mix(plan, src, out/'audio')
        edits = None
        if 'tracks' in recipe:
            edits = out/'tracks.json'
            edits.write_text(json.dumps(recipe['tracks']), encoding='utf8')
        result = audacity(out/'audio', out/'soundtrack.aup4', edits)
        return dict(main='soundtrack.aup4', audio=str(out/'audio'/'mix.wav'), **result)
    if op == 'video':
        return dict(main='motion.mp4', video=deliver(Path(data['job']), out/'motion.mp4',
                    Path(tools['ffmpeg']), Path(tools['ffprobe']), paths.get('sound')))
    if op == 'playtest':
        result = preview(Path(tools['godot']), Path(data['job']), out/'playtest',
                         recipe.get('capture') is True, recipe.get('exportPack') is True,
                         recipe.get('exportWindows') is True, expected=data['expected'])
        (out/'test.json').write_text(json.dumps(result), encoding='utf8')
        return dict(main='test.json', playtest=result)
    if op in ('surface','derive'):
        script = data['script']
        args = [tools['blender'], '-b', '--factory-startup', '--disable-autoexec', '--offline-mode',
                '--python-exit-code', '1', '--python-expr', 'exec(compile(__import__("sys").stdin.buffer.read(), "art_surface.py", "exec"))',
                '--', str(out/op)]
        if op == 'derive':
            if set(paths) != {'model'} or type(recipe.get('ratio',0.5)) not in (float,int):
                raise ValueError('Use one embedded GLB model and a numeric ratio')
            args.extend(['--derive','--ratio',str(recipe.get('ratio',0.5))])
        for key, path in paths.items():
            if key not in ('model','color','roughness','metallic','normal','hdri'):
                raise ValueError('Unknown map')
            suffixes = ['.glb'] if key == 'model' else ['.jpg','.jpeg','.exr','.png','.hdr']
            if path.suffix.lower() not in suffixes:
                raise ValueError('Unexpected file type')
            args.extend(['--'+key, str(path)])
        for key in (('slot','object','normal-format') if op=='surface' else ()):
            if key in recipe:
                args.append('--'+key+'='+str(recipe[key]))
        log_path=out/(op+'.log')
        with log_path.open('xb') as log:
            process=subprocess.run(args, input=script.encode('utf8'), stdout=log, stderr=log)
        if process.returncode:
            raise RuntimeError(f'Blender failed. Inspect {log_path}')
        files = ({ext:'surface.'+ext for ext in ('png','blend','glb')} if op=='surface'
                 else {name:name for name in ('game.blend','game.glb','collision.glb','game.png','game.json')})
        records = {}
        for key,name in files.items():
            path=out/op/name
            if not path.stat().st_size:
                raise ValueError('Empty Blender output')
            with path.open('rb') as f:
                records[key]=hashlib.file_digest(f,'sha256').hexdigest()
        main='surface/surface.blend' if op=='surface' else 'derive/game.blend'
        return dict(main=main,artifacts=records)
    if op == 'package':
        records = []
        root = out.parent.parent/'assets'
        for ref in recipe['assets']:
            if not re.fullmatch('[0-9a-f]{64}', ref):
                raise ValueError('Select a cached asset by folder ID')
            folder = root/ref
            if folder.resolve() != folder:
                raise ValueError('Unexpected dependency redirect')
            credit = verify(folder)
            files = use(folder, out/ref, recipe.get('extractMaps') is True)
            records.append(dict(asset=ref, credit=credit, local=files))
        if not records:
            raise ValueError('Select project dependencies')
        (out/'credits.json').write_text(json.dumps(records,indent=2),encoding='utf8')
        return dict(main='credits.json', assets=len(records))
    raise ValueError('Unknown production task')
