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


def produce(data):
    tools = data['tools']
    if 'recipe' not in data:
        return doctor(tools)
    recipe, out = data['recipe'], Path(data['folder'])
    op = recipe['operation']
    paths = {k: Path(v) for k, v in data['inputs'].items()}
    if op == 'check_route':
        settings(recipe['settings'])
        return {'valid': True}
    if op == 'material':
        return material_task(recipe,paths,out)
    if op == 'proofs':
        return proofs(recipe,paths,out)
    if op == 'vector':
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
    if op == 'surface':
        script = data['script']
        args = [tools['blender'], '-b', '--factory-startup', '--disable-autoexec', '--offline-mode',
                '--python-exit-code', '1', '--python-expr', 'exec(compile(__import__("sys").stdin.read(), "art_surface.py", "exec"))',
                '--', str(out/'surface')]
        for key, path in paths.items():
            if key not in ('model','color','roughness','metallic','normal','hdri'):
                raise ValueError('Unknown map')
            suffixes = ['.glb'] if key == 'model' else ['.jpg','.jpeg','.exr','.png','.hdr']
            if path.suffix.lower() not in suffixes:
                raise ValueError('Unexpected file type')
            args.extend(['--'+key, str(path)])
        for key in ('slot','object','normal-format'):
            if key in recipe:
                args.append('--'+key+'='+str(recipe[key]))
        with (out/'surface.log').open('xb') as log:
            subprocess.run(args, input=script.encode('utf8'), check=True, stdout=log, stderr=log)
        records = {}
        for ext in ('png','blend','glb'):
            path = out/'surface'/('surface.'+ext)
            if not path.stat().st_size:
                raise ValueError('Empty surface output')
            with path.open('rb') as f:
                records[ext] = hashlib.file_digest(f,'sha256').hexdigest()
        return dict(main='surface/surface.blend', artifacts=records)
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
