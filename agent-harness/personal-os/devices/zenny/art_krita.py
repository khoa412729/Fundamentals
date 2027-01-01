"""Private, one-shot PyKrita adapter. No socket, shell, active-document attachment or implicit raster fallback."""
import os


def paint(root):
    import ctypes
    import hashlib
    import json
    import time
    import zipfile
    from pathlib import Path
    from krita import Krita, ManagedColor
    from PyQt5.QtCore import QPoint, Qt
    from PyQt5.QtGui import QColor, QImage, QPainterPath
    from PyQt5.QtWidgets import QApplication
    from .art_plan import expand, require, selection_bytes, NATIVE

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
                    maxRowStep=round(max(abs(a-b) for a,b in zip(rows,rows[1:])),2))

    def digest(file):
        return hashlib.sha256((root / file).read_bytes()).hexdigest()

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
    p, strokes = expand((root / 'plan.json').read_bytes())
    expected = os.environ['ZENNY_DESKTOP']
    require(p['backend'] == NATIVE and desktop() == expected and not app.documents(), 'occupied')
    require(not QApplication.activeModalWidget(), 'modal')
    window = app.activeWindow()
    hwnd = int(window.qwindow().winId())
    w, h = p['canvas']
    app.setBatchmode(True)
    doc = app.createDocument(w, h, root.name, 'RGBA', 'U8', '', 96)
    view = window.addView(doc)
    doc.setBatchmode(True)
    doc.waitForDone()
    if (root/'render.png').exists():
        base = QImage(str(root/'render.png')).convertToFormat(QImage.Format_ARGB32)
        require((base.width(),base.height()) == (w,h), 'render size')
        plate = doc.createNode('Render', 'paintlayer')
        doc.rootNode().addChildNode(plate, None)
        plate.setPixelData(base.bits().asstring(w*h*4),0,0,w,h)
        doc.refreshProjection()
        doc.waitForDone()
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
    requested = list(dict.fromkeys(s.get('preset', default) for s in strokes))
    for name in requested:
        require(name in catalogue, 'unavailable preset: '+name)
    preset = catalogue[requested[0]]
    view.setCurrentBrushPreset(preset)
    view.setEraserMode(False)
    view.setPaintingFlow(1)
    group = doc.createGroupLayer('Studio')
    doc.rootNode().addChildNode(group, None)
    layers = {}
    count = 0
    metrics = []
    start = time.monotonic()
    report = dict(version=1, job=root.name, backend=NATIVE, method='render-composite' if (root/'render.png').exists() else 'native-brush',
                  pid=os.getpid(), hwnd=hwnd, desktop=expected, document=docid.toString(),
                  canvas=p['canvas'], preset=preset.name(), presets=requested, plan=digest('plan.json'),
                  total=len(strokes), krita=app.version(), downgrades=[])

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
            group.addChildNode(layers[key], None)
            if key in p.get('layerStyles', {}):
                style = p['layerStyles'][key]
                node = layers[key]
                opacity = round(255 * style.get('opacity', 1))
                mode = style.get('blend', 'normal')
                node.setBlendingMode(mode)
                node.setOpacity(opacity)
                doc.waitForDone()
                require(node.blendingMode() == mode and node.opacity() == opacity, 'layer readback')
                report.setdefault('layerStyles', {})[key] = dict(blend=mode,opacityByte=opacity)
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
        require(not target.exists() and image.scaledToWidth(min(w,720),Qt.SmoothTransformation)
                .save(str(target),'PNG'), 'preview')

    progress('RUNNING')
    original_angles = {}
    before = snapshot()
    initial = before if mask is not None else None
    require((root/'render.png').exists() or measure(before)['bins'] == 1,'initial projection')
    with (root/'journal.jsonl').open('x', encoding='utf8') as journal:
        for start_at in range(0,len(strokes),p['batch']):
            batch = strokes[start_at:start_at+p['batch']]
            journal.write(json.dumps(dict(begin=start_at, count=len(batch)))+'\n')
            journal.flush()
            for s in batch:
                control()
                draw(s)
                count += 1
                journal.write(json.dumps(s,separators=(',',':'))+'\n')
                if count % 50 == 0:
                    progress('RUNNING')
            frame = snapshot()
            require(frame != before, 'unchanged batch')
            file = 'step-%04d.png' % count
            preview(frame,file)
            metrics.append(measure(frame))
            report.update(preview=file, checkpoint=count, metrics=metrics[-1])
            emit('analysis-%04d.json' % count,metrics[-1])
            journal.write(json.dumps(dict(checkpoint=count,sha256=digest(file)))+'\n')
            journal.flush()
            progress('RUNNING')
            before = frame
    control()
    require([n.name() for n in group.childNodes()] == list(layers), 'layer order')
    require(metrics[-1]['range'] > 0,'flat result')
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
