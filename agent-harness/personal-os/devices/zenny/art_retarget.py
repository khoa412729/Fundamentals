"""Retarget embedded glTF 2.0 joint channels. No scene import, binary plugins or URI resolution."""
import bisect
import hashlib
import json
import math
import re
import struct
import time
from pathlib import Path


def _motion_ok(condition, reason):
    if not condition:
        raise ValueError('Retarget: ' + reason)


def retarget_validate(config, count):
    _motion_ok(type(config) is dict and set(config) <=
               {'sha256', 'path', 'map', 'contacts', 'clip', 'skin', 'lock'}, 'unexpected field')
    digest = config.get('sha256')
    _motion_ok(type(digest) is str and re.fullmatch('[0-9a-f]{64}', digest), 'expected SHA-256')
    # Only the local Harness stages this file. The worker reads job/motion.glb exclusively.
    if 'path' in config:
        path = config['path']
        _motion_ok(type(path) is str and re.match(r'^(?:[a-zA-Z]:[\\/]|/)', path)
                   and path.lower().endswith('.glb') and '\0' not in path, 'expected absolute GLB path')
    for k in ('clip', 'skin'):
        _motion_ok(type(config.get(k, 0)) is int and config.get(k, 0) >= 0, 'invalid ' + k)
    mapping = config.get('map', {})
    _motion_ok(type(mapping) is dict and all(type(k) is str and k and type(v) is str and v
               for k, v in mapping.items()) and len(set(mapping.values())) == len(mapping), 'ambiguous map')
    _motion_ok(type(config.get('lock', True)) is bool, 'invalid lock flag')
    spans = config.get('contacts', [])
    _motion_ok(type(spans) is list, 'expected contact intervals')
    for i, span in enumerate(spans):
        _motion_ok(type(span) is list and len(span) == 3 and type(span[0]) is int and
                   type(span[1]) is int and 1 <= span[0] <= span[1] <= count+1 and
                   span[2] in ('foot_l', 'foot_r'), 'use [first, last, foot_l or foot_r]')
        _motion_ok(not any(a <= span[1] and span[0] <= b and name == span[2]
                           for a, b, name in spans[:i]), 'overlapping contact intervals')


def _motion_index(items, index):
    _motion_ok(type(index) is int and 0 <= index < len(items), 'invalid source index')
    return items[index]


def _motion_json(pairs):
    _motion_ok(len(pairs) == len(dict(pairs)), 'duplicate JSON key')
    return dict(pairs)


def _motion_payload(path, digest, staged=True):
    _motion_ok((not staged or path.name == 'motion.glb') and not path.is_symlink() and path.is_file(), 'missing staged GLB')
    raw = path.read_bytes()
    _motion_ok(hashlib.sha256(raw).hexdigest() == digest, 'source changed')
    _motion_ok(len(raw) >= 28, 'truncated GLB')
    magic, version, size, length, kind = struct.unpack_from('<4sIII4s', raw)
    end = 20 + length
    _motion_ok((magic, version, size, kind) == (b'glTF', 2, len(raw), b'JSON') and
               end+8 <= size and end % 4 == 0, 'invalid GLB header')
    doc = json.loads(raw[20:end], object_pairs_hook=_motion_json)
    n, kind = struct.unpack_from('<I4s', raw, end)
    _motion_ok(kind == b'BIN\0' and end+8+n == size and n % 4 == 0 and doc['asset']['version'] == '2.0'
               and len(doc['buffers']) == 1, 'expected one GLB 2.0 binary chunk')
    length = doc['buffers'][0]['byteLength']
    _motion_ok(type(length) is int and 0 < length <= n < length+4, 'invalid GLB buffer size')
    stack = [doc]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            _motion_ok('uri' not in item, 'pack all source resources into the GLB')
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif type(item) is float:
            _motion_ok(math.isfinite(item), 'non-finite JSON number')
    return doc, memoryview(raw)[end+8:end+8+length]


def _motion_array(doc, binary, index, kind):
    a = _motion_index(doc['accessors'], index)
    _motion_ok(a['type'] == kind and a['componentType'] == 5126 and not a.get('normalized')
               and 'sparse' not in a, 'use dense float motion channels')
    view = _motion_index(doc['bufferViews'], a['bufferView'])
    f = struct.Struct('<' + {'SCALAR':'f', 'VEC3':'3f', 'VEC4':'4f'}[kind])
    count, start, offset, length, stride = (a['count'], view.get('byteOffset', 0), a.get('byteOffset', 0),
                                            view['byteLength'], view.get('byteStride', f.size))
    _motion_ok(view['buffer'] == 0 and all(type(v) is int and v >= 0 for v in
               (count, start, offset, length, stride)) and count and stride >= f.size and
               (offset | start | stride) % 4 == 0 and start + length <= len(binary)
               and offset + stride*(count-1)+f.size <= length and
               'EXT_meshopt_compression' not in view.get('extensions', {}), 'invalid channel range')
    rows = [f.unpack_from(binary, start+offset+i*stride) for i in range(count)]
    _motion_ok(all(math.isfinite(x) for row in rows for x in row), 'non-finite motion sample')
    return rows


def _motion_tracks(doc, binary, clip, included):
    anim = _motion_index(doc['animations'], clip)
    channels, cache = {}, {}
    def values(index, kind):
        if (index, kind) not in cache:
            cache[index, kind] = _motion_array(doc, binary, index, kind)
        return cache[index, kind]
    for ch in anim['channels']:
        node, prop = ch['target'].get('node'), ch['target']['path']
        if node not in included or prop == 'weights':
            continue
        _motion_ok(prop in ('rotation', 'translation', 'scale') and (node, prop) not in channels,
                   'unknown or duplicate joint channel')
        sampler = _motion_index(anim['samplers'], ch['sampler'])
        mode = sampler.get('interpolation', 'LINEAR')
        times = [x[0] for x in values(sampler['input'], 'SCALAR')]
        keys = values(sampler['output'], 'VEC4' if prop == 'rotation' else 'VEC3')
        _motion_ok(mode in ('LINEAR', 'STEP', 'CUBICSPLINE') and (mode!='CUBICSPLINE' or len(times)>1) and times[0] >= 0 and
                   all(a < b for a,b in zip(times, times[1:])) and
                   len(keys) == len(times)*(3 if mode == 'CUBICSPLINE' else 1), 'invalid sampler')
        channels[node, prop] = times, keys, mode
    _motion_ok(channels, 'clip has no joint animation')
    return channels, max(v[0][-1] for v in channels.values())


def _motion_quat(xyzw):
    from mathutils import Quaternion
    _motion_ok(len(xyzw) == 4, 'quaternion length')
    q = Quaternion((xyzw[3], *xyzw[:3]))
    _motion_ok(q.magnitude > 0 and math.isfinite(q.magnitude), 'invalid quaternion')
    return q.normalized()


def _motion_sample(track, t, rotation):
    times, keys, mode = track
    i = max(0, bisect.bisect_right(times, t)-1)
    cubic = mode == 'CUBICSPLINE'
    current = keys[i*3+1 if cubic else i]
    if i+1 == len(times) or t <= times[i] or mode == 'STEP':
        return _motion_quat(current) if rotation else current
    dt = times[i+1] - times[i]
    u = (t-times[i])/dt
    if cubic:
        # glTF Hermite tangents are expressed per second, not per segment.
        result = tuple((1+2*u)*(1-u)**2*a + dt*u*(1-u)**2*b +
                       (3-2*u)*u*u*c + dt*(u-1)*u*u*d
                       for a,b,d,c in zip(*keys[i*3+1:i*3+5]))
    elif rotation:
        return _motion_quat(current).slerp(_motion_quat(keys[i+1]), u)
    else:
        result = tuple(a+(b-a)*u for a,b in zip(current, keys[i+1]))
    return _motion_quat(result) if rotation else result


def _motion_aliases():
    aliases = {'pelvis':['hips'], 'spine_01':['spine'], 'spine_02':['spine1', 'chest'],
               'spine_03':['spine2', 'upperChest'], 'neck_01':['neck'], 'head':[]}
    for suffix, side in [('l','Left'), ('r','Right')]:
        for target, names in [('clavicle',['Shoulder']), ('upperarm',['Arm','UpperArm']),
                              ('lowerarm',['ForeArm','LowerArm']), ('hand',['Hand']),
                              ('thigh',['UpLeg','UpperLeg']), ('calf',['Leg','LowerLeg']),
                              ('foot',['Foot']), ('ball',['ToeBase','Toes'])]:
            aliases[target+'_'+suffix] = [side+s for s in names]
        for finger in ('thumb','index','middle','ring','pinky'):
            links = ['Proximal','Intermediate','Distal'] if finger != 'thumb' else ['Metacarpal','Proximal','Distal']
            for n, link in enumerate(links,1):
                aliases[f'{finger}_{n:02d}_{suffix}'] = [
                    side+'Hand'+finger+str(n), side+('Little' if finger=='pinky' else finger)+link]
    return aliases


def _motion_mapping(doc, config):
    aliases = _motion_aliases()
    hints = {}
    for ext in ('VRMC_vrm', 'VRMC_vrm_animation'):
        entries = doc.get('extensions',{}).get(ext,{}).get('humanoid',{}).get('humanBones',{})
        hints.update({name.lower(): value['node'] for name,value in entries.items()})
    nodes = doc['nodes']
    if doc.get('skins'):
        joints = _motion_index(doc['skins'], config.get('skin',0))['joints']
    else:
        _motion_ok(hints and not config.get('skin',0), 'no skin or VRM humanoid metadata')
        joints = list(hints.values())
    names = {}
    for j in joints:
        label = _motion_index(nodes,j).get('name','')
        key = re.sub('[^a-z0-9]', '', label.lower()).removeprefix('mixamorig')
        names.setdefault(key,set()).add(j)
    override = config.get('map',{})
    _motion_ok(set(override) <= set(aliases), 'unknown target name')
    mapping = {}
    for bone, alternatives in aliases.items():
        if bone in override:
            matches = {j for j in joints if nodes[j].get('name') == override[bone]}
            _motion_ok(matches, 'missing source for '+bone)
        else:
            matches = {hints[k.lower()] for k in alternatives if k.lower() in hints and hints[k.lower()] in joints}
            if not matches:
                matches = set().union(*(names.get(k.lower().replace('_',''),set()) for k in [bone]+alternatives))
        _motion_ok(len(matches) <= 1, 'ambiguous joint '+bone+'; supply an exact map')
        if matches:
            mapping[bone] = next(iter(matches))
    required = {'pelvis', 'head'} | {k+'_'+s for k in ('upperarm','lowerarm','hand','thigh','calf','foot') for s in 'lr'}
    _motion_ok(required <= set(mapping), 'missing joints '+', '.join(sorted(required-set(mapping))))
    _motion_ok(len(mapping) == len(set(mapping.values())), 'one source joint mapped twice')
    return mapping


def _motion_hierarchy(nodes, mapping, rig=None):
    parent, included = {}, {}
    for i, node in enumerate(nodes):
        for child in node.get('children',[]):
            _motion_index(nodes,child)
            _motion_ok(child not in parent, 'multiple source parents')
            parent[child] = i
    for index in mapping.values():
        path = {}
        while index is not None and index not in included:
            _motion_ok(index not in path, 'source cycle')
            path[index] = parent.get(index)
            index = parent.get(index)
        included.update(reversed(list(path.items())))
    if rig is None:
        return included, None
    # Fold every skipped source helper into the next mapped child. Reject false
    # name matches that jump between limbs or reverse an actual parent chain.
    above = {}
    mapped_ids = set(mapping.values())
    for name, idx in mapping.items():
        bone = rig.data.bones[name].parent
        while bone and bone.name not in mapping:
            bone = bone.parent
        above[name] = bone.name if bone else None
        ref = parent.get(idx)
        while ref is not None and ref not in mapped_ids:
            ref = parent.get(ref)
        _motion_ok(ref == mapping.get(above[name]), 'different chain at '+name)
    return included, above


def _motion_trs(node):
    from mathutils import Matrix, Vector
    if 'matrix' in node:
        m = node['matrix']
        _motion_ok(len(m) == 16 and not set(node) & {'scale','rotation','translation'}, 'node transform')
        m = Matrix([m[i:i+4] for i in range(0,16,4)]).transposed()
        translation, rotation, scale = m.decompose()
    else:
        translation = Vector(node.get('translation',(0,0,0)))
        rotation = _motion_quat(node.get('rotation',(0,0,0,1)))
        scale = Vector(node.get('scale',(1,1,1)))
    _motion_ok(len(translation) == len(scale) == 3 and min(scale)>0, 'non-positive skeletal scale')
    return translation, rotation, scale


def _motion_globals(local, hierarchy, channels, t):
    from mathutils import Matrix
    world = {}
    for i, parent in hierarchy.items():
        def prop(name, index):
            if (i,name) in channels:
                return _motion_sample(channels[i,name], t, name=='rotation')
            return local[i][index]
        transform = Matrix.LocRotScale(prop('translation',0), prop('rotation',1), prop('scale',2))
        world[i] = transform if parent is None else world[parent] @ transform
    return world


def _motion_basis(points):
    from mathutils import Matrix
    x = (points['thigh_l']-points['thigh_r']).normalized()
    z = (points['head']-points['pelvis']).normalized()
    y = z.cross(x).normalized()
    _motion_ok(y.length>0, 'degenerate hip or spine axis')
    return Matrix((x,y,x.cross(y))).transposed().to_quaternion()


def _motion_leg(points):
    total = sum((points[a+'_'+s]-points[b+'_'+s]).length for s in 'lr'
                for a,b in [('thigh','calf'),('calf','foot')])
    _motion_ok(total > 0, 'zero leg length')
    return total*.5


def _motion_plant(bones, name, end):
    """Solve the thigh and shin against an ankle anchor, retaining the posed knee pole and foot orientation."""
    from mathutils import Vector
    upper, lower, ankle = (bones[k+name[-2:]] for k in ('thigh','calf','foot'))
    a, b, c = (bone.head.copy() for bone in (upper, lower, ankle))
    direction = end-a
    length = direction.length
    r, s = (b-a).length, (c-b).length
    if not length or not r or not s or (c-end).length < 1e-7:
        return
    direction.normalize()
    d = min(r+s, max(abs(r-s), length))
    along = (r*r-s*s+d*d)/(2*d)
    # The orthogonal component of the knee in the original pose is a more
    # stable pole than projecting directly onto a moving target near extension.
    axis = (c-a).normalized()
    pole = b-a - (b-a).dot(axis)*axis
    if pole.length < 1e-6:
        pole = Vector((0,-1,0))
    pole -= pole.dot(direction)*direction
    knee = a + along*direction + math.sqrt(max(0.,r*r-along*along))*pole.normalized()
    thigh = (b-a).rotation_difference(knee-a)
    shin = (c-b).rotation_difference(a+d*direction-knee)
    # These changes are measured in armature space. Cancel the change already
    # inherited from the parent before expressing it in the bone's local axes.
    changes = (thigh, thigh.inverted() @ shin, shin.inverted())
    for bone, change in zip((upper, lower, ankle), changes):
        q = bone.matrix.to_quaternion()
        bone.rotation_quaternion = (bone.rotation_quaternion @ q.inverted() @ change @ q).normalized()


def _motion_bake(rig, config, mapping, source, local, hierarchy, above, channels, seconds, progress=None):
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    target = {name: rig.data.bones[name].head_local.copy() for name in mapping}
    points = {name: source[idx].translation for name,idx in mapping.items()}
    align = _motion_basis(target) @ _motion_basis(points).inverted()
    scale = _motion_leg(target)/_motion_leg(points)
    rest = {name: rig.data.bones[name].matrix_local.to_quaternion() for name in mapping}
    basis = {name: q.inverted() @ align for name,q in rest.items()}
    source_inverse = {name: source[i].to_quaternion().inverted() for name,i in mapping.items()}
    bones = rig.pose.bones
    pelvis = bones['pelvis']
    _motion_ok(not pelvis.bone.use_connect, 'hips need a translatable parent')
    # A target basis quaternion is a deviation from the target bone's own rest
    # frame. The source and target may have unrelated local axes and rolls.
    previous, contacts, anchors = {}, [], {}
    for start, end, foot in config.get('contacts', []):
        contacts.append(dict(foot=foot, first=start, last=end, rawDriftMetres=0., driftMetres=0.))
    travel = {name:0. for name in ('pelvis','foot_l','foot_r','hand_l','hand_r','head')}
    start = {}
    peak = {name:0. for name in mapping}
    duration = scene.frame_end
    for frame in range(1, duration+2):
        if progress is not None:
            progress(frame,duration+1)
        world = _motion_globals(local,hierarchy,channels,seconds*(frame-1)/duration)
        delta = {name: world[i].to_quaternion() @ source_inverse[name] for name,i in mapping.items()}
        for name, change in delta.items():
            if above[name]:
                change = delta[above[name]].inverted() @ change
            q = (basis[name] @ change @ basis[name].inverted()).normalized()
            bone = bones[name]
            bone.rotation_mode = 'QUATERNION'
            bone.rotation_quaternion = q
        motion = align @ (world[mapping['pelvis']].translation-points['pelvis']) * scale
        pelvis.location = rest['pelvis'].inverted() @ motion
        bpy.context.view_layer.update()
        active = [j for j,row in enumerate(contacts) if row['first']<=frame<=row['last']]
        corrections = []
        for j in active:
            row = contacts[j]
            foot = bones[row['foot']].head.copy()
            anchors.setdefault(j, foot)
            drift = anchors[j] - foot
            row['rawDriftMetres'] = max(row['rawDriftMetres'],drift.length)
            corrections.append(drift)
        if active and config.get('lock',True):
            # Keep the centre of the planted feet still, then absorb residual
            # double-support error at the knees. Never stretch a leg to fit.
            pelvis.location += rest['pelvis'].inverted() @ (sum(corrections,Vector())/len(active))
            bpy.context.view_layer.update()
            if len(active)>1:
                for j in active:
                    _motion_plant(bones, contacts[j]['foot'], anchors[j])
                bpy.context.view_layer.update()
        for name in mapping:
            bone = bones[name]
            q = bone.rotation_quaternion.copy()
            if name in previous and previous[name].dot(q)<0:
                q.negate()
                bone.rotation_quaternion = q
            previous[name] = q
            peak[name] = max(peak[name], 2*math.acos(min(1,abs(q.w))))
            bone.keyframe_insert('rotation_quaternion', frame=frame)
        pelvis.keyframe_insert('location',frame=frame)
        for j in active:
            row = contacts[j]
            row['driftMetres'] = max(row['driftMetres'],(anchors[j]-bones[row['foot']].head).length)
        for name in travel:
            p = bones[name].head.copy()
            start.setdefault(name,p)
            travel[name] = max(travel[name],(p-start[name]).length)
    scene.frame_set(1)
    return dict(sourceSeconds=seconds, mapped=len(mapping), scale=scale, frames=duration+1,
                contacts=contacts, peakRadians=peak, travelMetres=travel)


def preflight_motion(path,config):
    doc,data = _motion_payload(path,config['sha256'],staged=False)
    mapping = _motion_mapping(doc,config)
    included,_ = _motion_hierarchy(doc['nodes'],mapping)
    _,seconds = _motion_tracks(doc,data,config.get('clip',0),included)
    return dict(mapped=len(mapping),seconds=seconds)


def retarget_body(rig, config, path, progress=None):
    import bpy
    start = time.monotonic()
    retarget_validate(config,bpy.context.scene.frame_end)
    doc, data = _motion_payload(Path(path),config['sha256'])
    mapping = _motion_mapping(doc,config)
    hierarchy, above = _motion_hierarchy(doc['nodes'],mapping,rig)
    channels, seconds = _motion_tracks(doc,data,config.get('clip',0),hierarchy)
    local = {i:_motion_trs(doc['nodes'][i]) for i in hierarchy}
    source = _motion_globals(local,hierarchy,{},0)
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    try:
        prefs.keyframe_new_interpolation_type = 'LINEAR'
        result = _motion_bake(rig,config,mapping,source,local,hierarchy,above,channels,seconds,progress)
    finally:
        prefs.keyframe_new_interpolation_type = old
    result.update(sourceSha256=config['sha256'], clip=config.get('clip',0),
                  joints={name:doc['nodes'][i].get('name',str(i)) for name,i in mapping.items()},
                  elapsedMs=round((time.monotonic()-start)*1000))
    return result
