"""Private, one-shot PyKrita adapter. No socket, shell, active-document attachment or implicit raster fallback."""
import os


def plate_rect(source, target, fit):
    """Floating point destination, clipped at the target without allocating an oversized cover."""
    sw, sh = source
    w, h = target
    if min(sw,sh,w,h) <= 0 or fit not in ('exact','stretch','contain','cover'):
        raise ValueError('Invalid plate size or fitting mode')
    if fit == 'exact' and source != target:
        raise ValueError('Plate %sx%s, canvas %sx%s. Match dimensions or set plateFit '
                         'to contain, cover or stretch.' % (sw,sh,w,h))
    if fit in ('exact','stretch'):
        return (0,0,w,h)
    k = (min if fit == 'contain' else max)(w/sw,h/sh)
    return ((w-sw*k)/2,(h-sh*k)/2,sw*k,sh*k)


def paint(root):
    import ctypes
    import hashlib
    import json
    import time
    import zipfile
    from pathlib import Path
    from krita import Krita, ManagedColor
    from PyQt5.QtCore import QPoint, Qt, QRectF
    from PyQt5.QtGui import QColor, QImage, QPainter, QPainterPath
    from PyQt5.QtWidgets import QApplication
    from .art_plan import stream_paint, require, selection_bytes, NATIVE

    def emit(file, data):
        temp = root / (file + '.part')
        with temp.open('x', encoding='utf8') as f:
            json.dump(data, f)
        os.replace(temp, root / file)

    def measure(image):
        thumb = image.scaled(160,160,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        values, bins, rows = [], {}, []
        for y in range(thumb.height()):
            row = []
            for x in range(thumb.width()):
                c = thumb.pixelColor(x,y)
                key = '%x%x%x' % (c.red()//16,c.green()//16,c.blue()//16)
                bins[key] = bins.get(key,0)+1
                row.append((54*c.red()+183*c.green()+19*c.blue())//256)
            rows.append(sum(row)/len(row))
            values.extend(row)
        return dict(range=max(values)-min(values), bins=len(bins),
                    dominant=sorted(bins,key=bins.get,reverse=True)[:5],
                    maxRowStep=round(max((abs(a-b) for a,b in zip(rows,rows[1:])),default=0),2))

    def digest(file):
        result = hashlib.sha256()
        with (root / file).open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                result.update(block)
        return result.hexdigest()

    def desktop():
        user = ctypes.windll.user32
        user.GetThreadDesktop.restype = ctypes.c_void_p
        handle = user.GetThreadDesktop(ctypes.windll.kernel32.GetCurrentThreadId())
        buf = ctypes.create_unicode_buffer(128)
        size = ctypes.c_ulong()
        require(user.GetUserObjectInformationW(ctypes.c_void_p(handle), 2, buf, ctypes.sizeof(buf),
                                               ctypes.byref(size)), 'desktop query')
        return buf.value

    app = Krita.instance()
    next_poll = 0.
    def preflight_control():
        nonlocal next_poll
        if time.monotonic() >= next_poll:
            next_poll = time.monotonic()+.05
            while (root/'pause').exists() and not (root/'cancel').exists():
                time.sleep(.1)
            if (root/'cancel').exists():
                raise InterruptedError()
    p, strokes = stream_paint((root / 'plan.json').read_bytes(),preflight_control)
    expected = os.environ['ZENNY_DESKTOP']
    require(p['backend'] == NATIVE and desktop() == expected and not app.documents(), 'occupied')
    require(not QApplication.activeModalWidget(), 'modal')
    window = app.activeWindow()
    hwnd = int(window.qwindow().winId())
    w, h = p['canvas']
    app.setBatchmode(True)
    parent = p.get('nativeSource',False)
    plate_path = root/'render.png'
    kra_source = root/'source.kra'
    require(parent == kra_source.is_file(), 'KRA parent required for nativeSource')
    fit = p.get('plateFit','exact')
    if parent:
        intent = json.loads((root/'intent.json').read_bytes())
        require(digest('source.kra') == intent['sourceKra'], 'changed parent')
        doc = app.openDocument(str(kra_source))
        require(doc and doc.width() == w and doc.height() == h and doc.colorModel() == 'RGBA'
                and doc.colorDepth() == 'U8', 'match KRA dimensions and RGBA/U8')
    else:
        doc = app.createDocument(w, h, root.name, 'RGBA', 'U8', '', 96)
    view = window.addView(doc)
    doc.setBatchmode(True)
    doc.waitForDone()
    if parent:
        # The parent file is immutable. A previous selection is not a new editing request.
        if doc.selection():
            doc.setSelection(None)
            doc.waitForDone()
    elif plate_path.exists():
        base = QImage(str(plate_path)).convertToFormat(QImage.Format_ARGB32)
        dest = plate_rect((base.width(),base.height()), (w,h), fit)
        if (base.width(),base.height()) != (w,h):
            scaled = QImage(w,h,QImage.Format_ARGB32)
            scaled.fill(Qt.transparent)
            painter = QPainter(scaled)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawImage(QRectF(*dest),base,QRectF(base.rect()))
            painter.end()
            base = scaled
        plate = doc.createNode('Render', 'paintlayer')
        doc.rootNode().addChildNode(plate, None)
        plate.setPixelData(base.bits().asstring(w*h*4),0,0,w,h)
        doc.refreshProjection()
        doc.waitForDone()
    else:
        require('plateFit' not in p,'plateFit needs a plate')
    docid = doc.rootNode().uniqueId()
    mask = None
    if 'selection' in p:
        from krita import Selection
        mask = selection_bytes(p['selection'], w, h)
        region = Selection()
        region.setPixelData(mask, 0, 0, w, h)
        doc.setSelection(region)
        doc.waitForDone()
        require(bytes(doc.selection().pixelData(0, 0, w, h)) == mask, 'selection readback')
    default = 'b) Basic-5 Size'
    catalogue = app.resources('preset')
    emit('presets.json',sorted(catalogue))
    requested = list(strokes.presets)
    for name in requested:
        require(name in catalogue, 'unavailable preset: '+name)
    preset = catalogue[requested[0]]
    view.setCurrentBrushPreset(preset)
    view.setEraserMode(False)
    view.setPaintingFlow(1)
    group = doc.createGroupLayer('Revision '+root.name[:8] if parent else 'Studio')
    doc.rootNode().addChildNode(group, None)
    layers = {}
    count = 0
    groups = {}
    changed = False
    start = time.monotonic()
    report = dict(version=1, job=root.name, backend=NATIVE, method='render-composite' if (root/'render.png').exists() else 'native-brush',
                  pid=os.getpid(), hwnd=hwnd, desktop=expected, document=docid.toString(),
                  canvas=p['canvas'], preset=preset.name(), presets=requested, plan=digest('plan.json'),
                  total=len(strokes), krita=app.version(), downgrades=[])

    report['catalog'] = digest('presets.json')
    if parent:
        report.update(method='native-revision', sourceKra=digest('source.kra'))
    elif plate_path.exists():
        report.update(plateFit=fit,plateRect=dest)

    def check():
        require(len(app.documents()) == 1 and desktop() == expected and not QApplication.activeModalWidget() and
                int(app.activeWindow().qwindow().winId()) == hwnd and
                app.activeDocument().rootNode().uniqueId() == docid and
                view.document().rootNode().uniqueId() == docid and
                doc.width() == w and doc.height() == h and
                view.currentBrushPreset().name() == preset.name(), 'target changed')

    def progress(state):
        report.update(status=state, strokes=count, layers=list(layers),
                      elapsedMs=int(1000*(time.monotonic()-start)))
        emit('progress.json', report)

    def control():
        if (root/'pause').exists():
            progress('PAUSED')
            while (root/'pause').exists() and not (root/'cancel').exists():
                time.sleep(.1)
            check()
            progress('RUNNING')
        if (root/'cancel').exists():
            raise InterruptedError()

    def draw(s):
        nonlocal preset
        check()
        chosen = s.get('preset', default)
        if chosen != preset.name():
            preset = catalogue[chosen]
            view.setCurrentBrushPreset(preset)
            view.setEraserMode(False)
            check()
        key = s['layer']
        if key not in layers:
            layers[key] = doc.createNode(key, 'paintlayer')
            label = p.get('layerStyles',{}).get(key,{}).get('group')
            if label and label not in groups:
                groups[label] = doc.createGroupLayer(label)
                require(group.addChildNode(groups[label],None), 'group attach')
            require(groups.get(label,group).addChildNode(layers[key], None), 'layer attach')
            if key in p.get('layerStyles', {}):
                style = p['layerStyles'][key]
                node = layers[key]
                opacity = round(255 * style.get('opacity', 1))
                mode = style.get('blend', 'normal')
                node.setBlendingMode(mode)
                node.setOpacity(opacity)
                doc.waitForDone()
                require(node.blendingMode() == mode and node.opacity() == opacity, 'layer readback')
                report.setdefault('layerStyles', {})[key] = dict(blend=mode,opacityByte=opacity,group=label)
                if 'mask' in style:
                    from krita import Selection
                    matte = selection_bytes(style['mask'],w,h)
                    coverage = Selection()
                    coverage.setPixelData(matte,0,0,w,h)
                    alpha = doc.createTransparencyMask(key+' matte')
                    alpha.setSelection(coverage)
                    require(node.addChildNode(alpha,None),'mask attach')
                    doc.waitForDone()
                    require(bytes(alpha.selection().pixelData(0,0,w,h)) == matte,'mask readback')
                    report['layerStyles'][key]['mask'] = hashlib.sha256(matte).hexdigest()
        node = layers[key]
        if doc.activeNode().uniqueId() != node.uniqueId():
            doc.setActiveNode(node)
        require(doc.activeNode().uniqueId() == node.uniqueId() and not node.locked(), 'layer')
        ink = QColor('#'+s['color'])
        view.setForeGroundColor(ManagedColor.fromQColor(ink, view.canvas()))
        observed = view.foregroundColor().colorForCanvas(view.canvas())
        require(max(abs(a-b) for a,b in zip(ink.getRgb(),observed.getRgb())) <= 3, 'color')
        view.setBrushSize(s['width'])
        flow = s.get('flow', 1)
        view.setPaintingFlow(flow)
        if 'flow' in s:
            require(abs(view.paintingFlow()-flow) <= .01, 'flow readback')
        if 'rotation' in s or preset.name() in original_angles:
            original_angles.setdefault(chosen, view.brushRotation())
            rotation = s.get('rotation', original_angles[chosen])
            view.setBrushRotation(rotation)
            require(abs((view.brushRotation()-rotation+180)%360-180) <= .01, 'rotation readback')
        path = s['path']
        if all(pt[2] == 1 and pt[3] == path[0][3] for pt in path):
            view.setPaintingOpacity(path[0][3])
            line = QPainterPath()
            line.moveTo(*path[0][:2])
            for pt in path[1:]:
                line.lineTo(*pt[:2])
            node.paintPath(line, 'ForegroundColor', 'None')
        else:
            for a, b in zip(path, path[1:]):
                control()
                check()
                view.setPaintingOpacity((a[3]+b[3])/2)
                node.paintLine(QPoint(round(a[0]),round(a[1])), QPoint(round(b[0]),round(b[1])),
                               a[2], b[2], 'ForegroundColor')
        doc.waitForDone()

    def snapshot():
        doc.refreshProjection()
        doc.waitForDone()
        check()
        data = bytes(doc.pixelData(0,0,w,h))
        require(len(data) == w*h*4, 'projection')
        return QImage(data,w,h,QImage.Format_ARGB32).copy()

    def preview(image, file):
        target = root / file
        require(not target.exists() and image.scaled(min(w,720),min(h,720),Qt.KeepAspectRatio,Qt.SmoothTransformation)
                .save(str(target),'PNG'), 'preview')

    progress('RUNNING')
    original_angles = {}
    before = snapshot()
    initial = before if mask is not None else None
    require(plate_path.exists() or measure(before)['bins'] == 1,'initial projection')
    if parent:
        require(QImage(str(plate_path)).convertToFormat(QImage.Format_ARGB32) == before,
                'reopened KRA projection differs from parent PNG')
        report['parentReopened'] = True
    with (root/'journal.jsonl').open('x', encoding='utf8') as journal:
        from itertools import islice
        sequence = iter(strokes)
        for start_at in range(0,len(strokes),p['batch']):
            size = min(p['batch'],len(strokes)-start_at)
            batch = islice(sequence,size)
            journal.write(json.dumps(dict(begin=start_at, count=size))+'\n')
            journal.flush()
            for s in batch:
                control()
                draw(s)
                count += 1
                journal.write(json.dumps(s,separators=(',',':'))+'\n')
                if count % 50 == 0:
                    progress('RUNNING')
            frame = snapshot()
            changed |= frame != before
            file = 'step-%04d.png' % count
            preview(frame,file)
            report.update(preview=file, checkpoint=count, metrics=measure(frame))
            emit('analysis-%04d.json' % count,report['metrics'])
            journal.write(json.dumps(dict(checkpoint=count,sha256=digest(file)))+'\n')
            journal.flush()
            progress('RUNNING')
            before = frame
    control()
    expected_nodes = {}
    for key,node in layers.items():
        label = p.get('layerStyles',{}).get(key,{}).get('group')
        if label:
            expected_nodes[groups[label].uniqueId().toString()] = label
        else:
            expected_nodes[node.uniqueId().toString()] = key
    require([(n.uniqueId().toString(),n.name()) for n in group.childNodes()] ==
            list(expected_nodes.items()),'layer order')
    for label,subgroup in groups.items():
        require([n.name() for n in subgroup.childNodes()] ==
                [k for k in layers if p['layerStyles'].get(k,{}).get('group') == label], 'group order')
    require(changed,'no visible batch')
    if mask is not None:
        old = initial.bits().asstring(w*h*4)
        new = frame.bits().asstring(w*h*4)
        for i, allowed in enumerate(mask):
            if not allowed and old[4*i:4*i+4] != new[4*i:4*i+4]:
                raise ValueError('projection changed outside selection')
        report['outsideSelectionChanged'] = 0
    png, kra = root/'final.png', root/'editable.kra'
    require(not png.exists() and not kra.exists(), 'occupied')
    require(frame.save(str(png),'PNG') and QImage(str(png)).convertToFormat(QImage.Format_ARGB32) == frame,
            'PNG verification')
    require(doc.saveAs(str(kra)), 'save')
    doc.waitForDone()
    with zipfile.ZipFile(kra) as z:
        require('maindoc.xml' in z.namelist() and z.testzip() is None, 'KRA verification')
    if parent:
        require(digest('source.kra') == report['sourceKra'], 'parent modified')
    report.update(png=digest('final.png'), kra=digest('editable.kra'),journal=digest('journal.jsonl'))
    progress('EXPORTED')
    emit('done.json',report)


def invoke():
    import json
    import traceback
    from pathlib import Path
    base = Path(os.environ['ZENNY_ART'])
    import re
    expected = Path(os.environ['LOCALAPPDATA'])/'ZennyHarnessArt'
    if (not re.fullmatch('[a-f0-9]{32}',base.name) or not base.is_dir() or
            not re.fullmatch('ZennyArt[a-f0-9]{32}',os.environ['ZENNY_DESKTOP']) or
            base.parent != expected or base.resolve() != base or
            not (base/'claimed').is_file() or (base/'claimed').read_bytes()!=base.name.encode() or
            (base/'done.json').exists() or (base/'journal.jsonl').exists()):
        return
    try:
        paint(base)
    except Exception as e:
        (base/'failure.txt').write_text(traceback.format_exc(),encoding='utf8')
        temp = base/'error.part'
        temp.write_text(json.dumps(dict(status='CANCELLED' if isinstance(e,InterruptedError) else 'RECONCILE',
                                        error=type(e).__name__)))
        temp.rename(base/'done.json')


if os.environ.get('ZENNY_ART') and os.environ.get('ZENNY_DESKTOP'):
    from PyQt5.QtCore import QTimer
    QTimer.singleShot(1500, invoke)
