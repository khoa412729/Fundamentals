"""Portable project snapshots. Copy selected bytes only, never open native projects."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import unicodedata
import zipfile


def _ordinary(path, directory=False):
    # The installed host also holds the approved Windows handles during the task.
    for part in [*reversed(path.parents), path]:
        info = part.lstat()
        kind = stat.S_ISDIR if directory or part != path else stat.S_ISREG
        if (not kind(info.st_mode) or
                getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError('Use ordinary project files and directories')


def _names(names):
    # Check all paths, including intermediate directories, before writing.
    entries = {}
    for name in names:
        if not isinstance(name, str):
            raise ValueError('Expected relative file names')
        parts = name.split('/')
        for i, part in enumerate(parts):
            stem = part.partition('.')[0].rstrip(' ').upper()
            if (not part or part.endswith((' ', '.')) or
                    re.search(r'[\x00-\x1f<>:"\\|?*]', part) or
                    re.fullmatch(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]', stem)):
                raise ValueError('Unsafe project name')
            prefix = '/'.join(parts[:i+1])
            key = unicodedata.normalize('NFC', prefix).casefold()
            directory = i+1 != len(parts)
            if key in entries and (not directory or entries[key] != (prefix, True)):
                raise ValueError('Ambiguous project name')
            entries[key] = (prefix, directory)


def _copy_bytes(source, target=None):
    checksum = hashlib.sha256()
    size = 0
    while chunk := source.read(1024 * 1024):
        if target is not None:
            target.write(chunk)
        checksum.update(chunk)
        size += len(chunk)
    return checksum.hexdigest(), size


def _unique(fields):
    result = dict(fields)
    if len(fields) != len(result):
        raise ValueError('Duplicate inventory key')
    return result


def _validate(doc):
    if (not isinstance(doc, dict) or doc.get('format') != 'zenny-project-1' or
            not isinstance(doc.get('project'), str) or not isinstance(doc.get('metadata'), dict) or
            not isinstance(doc.get('files'), dict) or not doc['files']):
        raise ValueError('Invalid project inventory')
    _names(doc['files'])
    for row in doc['files'].values():
        if (not isinstance(row, dict) or type(row.get('bytes')) is not int or row['bytes'] < 0 or
                not isinstance(row.get('sha256'), str) or not re.fullmatch('[a-f0-9]{64}', row['sha256'])):
            raise ValueError('Missing size or digest')


def _inventory(inputs, paths, recipe):
    files = {}
    for name, path in sorted(paths.items()):
        pin = inputs[name]
        row = {k: pin[k] for k in ('sha256', 'role', 'author', 'license', 'source') if k in pin}
        row['bytes'] = path.stat().st_size
        files[name] = row
    doc = dict(format='zenny-project-1', project=recipe.get('project', ''),
               metadata=recipe.get('metadata', {}), files=files)
    _validate(doc)
    return doc


def _serialize(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True,
                      allow_nan=False).encode('utf8')


def _pack(path, doc, paths):
    # Native project formats, compressed images and media are already packed.
    # Use stored entries for bounded expansion and ZIP64 for large individual files.
    with zipfile.ZipFile(path, 'x') as bundle:
        bundle.writestr(zipfile.ZipInfo('inventory.json'), _serialize(doc))
        for name, row in doc['files'].items():
            info = zipfile.ZipInfo('project/' + name)
            info.file_size = row['bytes']
            with paths[name].open('rb') as src, bundle.open(info, 'w') as dst:
                if _copy_bytes(src, dst) != (row['sha256'], row['bytes']):
                    raise ValueError('Changed source ' + name)


def _check_zip(path, destination=None):
    with zipfile.ZipFile(path) as bundle:
        members = bundle.infolist()
        total = 0
        names = set()
        for info in members:
            mode = info.external_attr >> 16
            if (info.compress_type != zipfile.ZIP_STORED or info.compress_size != info.file_size or
                    info.flag_bits & 1 or info.is_dir() or info.filename != info.orig_filename or
                    info.filename in names or stat.S_IFMT(mode) not in (0, stat.S_IFREG) or
                    info.external_attr & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_DIRECTORY)):
                raise ValueError('Expected unique stored regular files')
            names.add(info.filename)
            total += info.file_size
        if total > path.stat().st_size or 'inventory.json' not in names:
            raise ValueError('Invalid stored sizes or missing inventory')
        doc = json.loads(bundle.read('inventory.json'), object_pairs_hook=_unique)
        _validate(doc)
        if names != {'inventory.json'} | {'project/' + name for name in doc['files']}:
            raise ValueError('Project contents differ from inventory')
        for name, row in doc['files'].items():
            member = 'project/' + name
            if bundle.getinfo(member).file_size != row['bytes']:
                raise ValueError('Changed size ' + name)
            with bundle.open(member) as source:
                if destination is None:
                    result = _copy_bytes(source)
                else:
                    target = destination / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    _ordinary(target.parent, directory=True)
                    with target.open('xb') as sink:
                        _copy_bytes(source, sink)
                    with target.open('rb') as saved:
                        result = _copy_bytes(saved)
            if result != (row['sha256'], row['bytes']):
                raise ValueError('Changed project file ' + name)
        return doc


def archive(recipe, paths, out):
    """Return the main file and a compact handoff. Keep full provenance in inventory.json."""
    op = recipe['operation']
    inputs = recipe['inputs']
    if not paths or inputs.keys() != paths.keys() or op not in ('archive', 'restore'):
        raise ValueError('Select project inputs')
    _ordinary(out, directory=True)
    for name, path in paths.items():
        if Path(inputs[name]['path']) != path:
            raise ValueError('Changed binding')
        _ordinary(path)
    summary = out / 'inventory.json'
    package = out / 'project.zip'
    project = out / 'project'
    if os.path.lexists(summary) or os.path.lexists(project) or os.path.lexists(package):
        raise FileExistsError('Select a fresh output')
    if op == 'archive':
        doc = _inventory(inputs, paths, recipe)
        # Never leave a publishable ZIP when a pinned source changes mid-copy.
        with tempfile.TemporaryDirectory(dir=out) as stage:
            pending = Path(stage) / 'snapshot.part'
            _pack(pending, doc, paths)
            if _check_zip(pending) != doc:
                raise ValueError('Inventory changed')
            if os.name == 'nt':
                pending.rename(package)  # Windows refuses an existing file.
            else:
                os.link(pending, package)
    else:
        if set(paths) != {'archive'}:
            raise ValueError('Restore requires one pinned archive')
        package = paths['archive']
    with package.open('rb') as stream:
        pin = hashlib.file_digest(stream, 'sha256').hexdigest()
    if op == 'restore':
        if pin != inputs['archive']['sha256']:
            raise ValueError('Changed archive')
        if package.stat().st_size > shutil.disk_usage(out).free:
            raise OSError('Insufficient disk space to restore the project')
        with tempfile.TemporaryDirectory(dir=out) as stage:
            target = Path(stage) / 'project'
            target.mkdir()
            doc = _check_zip(package, target)
            if os.path.lexists(project):
                raise FileExistsError('Project already exists')
            target.rename(project)
    data = _serialize(doc)
    with summary.open('xb') as stream:
        stream.write(data)
    if summary.read_bytes() != data:
        raise ValueError('Inventory readback failed')
    return dict(main='project.zip' if op == 'archive' else 'inventory.json',
                archiveSha256=pin, inventorySha256=hashlib.sha256(data).hexdigest(),
                files=len(doc['files']), bytes=sum(row['bytes'] for row in doc['files'].values()))
