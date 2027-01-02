"""Embedded background worker. Only the JSON vocabulary below is input."""
import hashlib
import json
import math
import sys
import time
from pathlib import Path

if __name__ == "__main__" or "bpy" in sys.modules:
    import bpy
    import bmesh
    from mathutils import Vector


def valid(test, why):
    if not test:
        raise ValueError(why)


FINISHES = {'jade':'087578','oxide':'aa3825','porcelain':'d9e1df'}


def frame_count(p):
    """Omitting fps preserves v1 timing. A return key at N+1 is never rendered twice."""
    return round(p['seconds'] * p['fps']) if 'fps' in p and p['seconds'] else 80


def retime(frame):
    return 1 + (frame - 1) * bpy.context.scene.frame_end / 80


def composition(d, number, count):
    def vec(v, n=3):
        return type(v) is list and len(v)==n and all(map(number,v))

    def positive(v):
        return number(v) and v>0

    def label(s):
        return type(s) is str and s.strip() and '\0' not in s

    def track(rows,n):
        return (type(rows) is list and rows and all(vec(r,n) and type(r[0]) is int
                and 1<=r[0]<=count+1 for r in rows) and all(a[0]<b[0] for a,b in zip(rows,rows[1:])))

    palette=d.get('materials',{})
    valid(type(palette) is dict,'materials')
    for name,m in palette.items():
        valid(label(name) and type(m) is dict and {'color'}<=set(m)<=
              {'color','metal','rough','glow','grain'} and color_code(m['color']),'material color')
        for key in ('metal','rough'):
            valid(number(m.get(key,0)) and 0<=m.get(key,0)<=1,key)
        valid(number(m.get('glow',0)) and m.get('glow',0)>=0,'emission')
        if 'grain' in m:
            valid(vec(m['grain'],2) and all(map(positive,m['grain'])),'grain frequency and height')
    shapes={'joint':(), 'extrude':('outline','depth'), 'loft':('rings',),
            'sweep':('path','radius','segments'), 'turn':('profile','segments'),
            'gear':('radius','teeth','depth','tooth'), 'copy':('source',)}
    parts=d.get('parts')
    valid(type(parts) is list and parts,'parts')
    known={}
    for item in parts:
        valid(type(item) is dict and label(item.get('name')) and item['name'] not in known,'part name')
        k=item.get('kind')
        valid(k in shapes and set(item)<=set(shapes[k])|{'kind','name','parent','at','rotate',
              'bevel','material','caps','cut','move','spin','interpolation','smooth','lod'},'part fields')
        valid('parent' not in item or item['parent'] in known,'use parent before child')
        for key in ('at','rotate'):
            valid(key not in item or vec(item[key]),key)
        for key in ('move','spin'):
            valid(key not in item or track(item[key],4),key+' frames')
        valid(item.get('interpolation','BEZIER') in ('BEZIER','LINEAR','CONSTANT'),'interpolation')
        if k=='joint':
            valid(not set(item)&{'bevel','material','caps','cut','smooth','lod'},'joint geometry')
        else:
            valid(type(item.get('smooth',False)) is bool,'smooth')
            valid(number(item.get('bevel',0)) and item.get('bevel',0)>=0,'bevel')
            valid(positive(item.get('lod',1)) and item.get('lod',1)<=1,'decimation ratio')
            for key in ('material','caps'):
                valid(key not in item or item[key] in palette,key)
            if 'cut' in item:
                valid(known.get(item['cut']) not in (None,'joint'),'cutter')
        if k in ('sweep','turn'):
            valid(type(item.get('segments',24)) is int and item.get('segments',24)>=3,'segments')
        if k in ('gear','extrude'):
            valid(positive(item.get('depth')),'depth')
        if k=='extrude':
            outline=item.get('outline')
            valid(type(outline) is list and len(outline)>=3 and all(vec(v,2) for v in outline),'outline')
        if k=='gear':
            valid(type(item.get('teeth')) is int and item['teeth']>=3 and positive(item.get('tooth'))
                  and positive(item.get('radius')) and item['radius']>item['tooth'],'teeth')
        if k=='loft':
            rings=item.get('rings')
            valid(type(rings) is list and len(rings)>=2 and all(type(r) is list and len(r)>=3
                  and len(r)==len(rings[0]) and all(map(vec,r)) for r in rings),'loft sections')
        if k=='sweep':
            path=item.get('path')
            valid(positive(item.get('radius')) and type(path) is list and len(path)>=2
                  and all(map(vec,path)) and all(a!=b for a,b in zip(path,path[1:])),'sweep')
        if k=='turn':
            profile=item.get('profile')
            valid(type(profile) is list and len(profile)>=2 and all(vec(r,2) and positive(r[1])
                  for r in profile) and all(a[0]<b[0] for a,b in zip(profile,profile[1:])),'turn')
        if k=='copy':
            valid(known.get(item.get('source')) not in (None,'joint'),'copy source')
        known[item['name']]=k
    valid(any(v!='joint' for v in known.values()),'empty construction')
    if 'camera' in d:
        valid(track(d['camera'],8) and all(r[1:4]!=r[4:7] and r[-1]>0 for r in d['camera']),'camera path')
    if 'lights' in d:
        valid(type(d['lights']) is list and all(vec(r,8) and positive(r[3]) and positive(r[4]) and
              all(0<=c<=1 for c in r[5:]) for r in d['lights']),'area lights')
    for pair in d.get('clearance',[]):
        valid(type(pair) is list and len(pair)==2 and pair[0]!=pair[1] and
              all(known.get(name) not in (None,'joint') for name in pair),'clearance pair')


def color_code(value):
    return type(value) is str and len(value)==6 and all(c in '0123456789abcdefABCDEF' for c in value)


def cable(path,radius,segments):
    # Parallel transport avoids a twist where the route crosses a world axis.
    points=list(map(Vector,path))
    tangents=[(b-a).normalized() for a,b in zip(points,points[1:])]
    u=tangents[0].orthogonal().normalized()
    prev=tangents[0]
    sections=[]
    for i,p in enumerate(points):
        t=(tangents[max(i-1,0)]+tangents[min(i,len(tangents)-1)]).normalized()
        valid(t.length>0,'sweep doubles back')
        u=prev.rotation_difference(t) @ u
        v=t.cross(u)
        sections.append([p + radius*(math.cos(a)*u + math.sin(a)*v)
                         for a in (math.tau*j/segments for j in range(segments))])
        prev=t
    return sections


def construct(root,d):
    palette={}
    for name,m in d.get('materials',{}).items():
        mat=palette[name]=material(name,m['color'],m.get('metal',0),m.get('rough',.4))
        if 'grain' in m:
            freq,height=m['grain']
            r=m.get('rough',.4)
            surface(mat,freq,(max(0,r-.08),min(1,r+.08)),height)
        if 'glow' in m:
            shader=mat.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Emission Color'].default_value=mat.diffuse_color
            shader.inputs['Emission Strength'].default_value=m['glow']
    objects={}
    for item in d['parts']:
        k,name=item['kind'],item['name']
        parent=objects.get(item.get('parent'),root)
        loc=item.get('at',(0,0,0))
        if k=='joint':
            obj=pivot(name,parent,loc)
        else:
            n=item.get('segments',24)
            if k=='copy':
                mesh=objects[item['source']].data.copy()
                mesh.materials.clear()
                obj=bpy.data.objects.new(name,mesh)
                bpy.context.collection.objects.link(obj)
                finish(obj,name,parent,loc,palette.get(item.get('material'),paint),item.get('bevel',0))
            else:
                if k=='turn':
                    rings=[[(r*math.cos(math.tau*i/n),r*math.sin(math.tau*i/n),z)
                            for i in range(n)] for z,r in item['profile']]
                elif k=='sweep':
                    rings=cable(item['path'],item['radius'],n)
                elif k=='loft':
                    rings=item['rings']
                else:
                    if k=='gear':
                        radius=item['radius']
                        tooth=item['tooth']
                        outline=[]
                        for i in range(item['teeth']):
                            for offset,r in ((0,radius-tooth),(.18,radius+tooth),(.55,radius+tooth),(.73,radius-tooth)):
                                a=math.tau*(i+offset)/item['teeth']
                                outline.append((r*math.cos(a),r*math.sin(a)))
                    else:
                        outline=item['outline']
                    rings=[[(x,y,z) for x,y in outline] for z in (0,item['depth'])]
                obj=loft(name,parent,loc,rings,palette.get(item.get('material'),paint),
                         item.get('bevel',0),item.get('smooth',k in ('sweep','turn')))
            for f in obj.data.polygons:
                f.material_index=0
            if 'caps' in item:
                obj.data.materials.append(palette[item['caps']])
                for i in (0,1):
                    obj.data.polygons[i].material_index=1
            if 'cut' in item:
                cutter=objects[item['cut']]
                cutter.hide_render=True
                cutter.display_type='WIRE'
                mod=obj.modifiers.new('Cut','BOOLEAN')
                mod.operation,mod.object='DIFFERENCE',cutter
            if 'lod' in item:
                obj.modifiers.new('Game reduction','DECIMATE').ratio=item['lod']
            # Cylindrical strips plus planar caps. Leave the islands editable.
            uv=obj.data.uv_layers.active or obj.data.uv_layers.new()
            sides=len(obj.data.polygons[0].vertices)
            rows=len(obj.data.vertices)//sides-1
            for f in obj.data.polygons:
                if f.index<2:
                    for i,loop in enumerate(f.loop_indices):
                        a=math.tau*i/sides
                        uv.data[loop].uv=(.25+.5*f.index+.24*math.cos(a),.75+.24*math.sin(a))
                else:
                    row,col=divmod(f.index-2,sides)
                    for loop,(x,y) in zip(f.loop_indices,((0,0),(1,0),(1,1),(0,1))):
                        uv.data[loop].uv=((col+x)/sides,.49*(row+y)/rows)
        objects[name]=obj
        obj.rotation_euler=tuple(map(math.radians,item.get('rotate',(0,0,0))))
        prefs=bpy.context.preferences.edit
        previous=prefs.keyframe_new_interpolation_type
        try:
            prefs.keyframe_new_interpolation_type=item.get('interpolation','BEZIER')
            for key,prop in [('move','location'),('spin','rotation_euler')]:
                for frame,*xyz in item.get(key,[]):
                    setattr(obj,prop,tuple(map(math.radians,xyz)) if key=='spin' else xyz)
                    obj.keyframe_insert(prop,frame=frame)
        finally:
            prefs.keyframe_new_interpolation_type=previous
    return objects


def contacts(scene,pairs,objects):
    """Evaluated surface intersections, excluding containment or between-frame tunnelling."""
    from mathutils.bvhtree import BVHTree
    result=[]
    for frame in range(1,scene.frame_end+1):
        scene.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        trees={}
        for name in {n for pair in pairs for n in pair}:
            obj=objects[name].evaluated_get(graph)
            mesh=obj.data
            trees[name]=BVHTree.FromPolygons([obj.matrix_world @ v.co for v in mesh.vertices],
                                              [tuple(f.vertices) for f in mesh.polygons])
        for a,b in pairs:
            if trees[a].overlap(trees[b]):
                result.append([frame,a,b])
    scene.frame_set(1)
    return result


def parse(raw):
    def unique(pairs):
        valid(len(pairs) == len(dict(pairs)), 'duplicate')
        return dict(pairs)

    def number(v):
        return type(v) in (int,float) and math.isfinite(v)

    p = json.loads(raw, object_pairs_hook=unique)
    valid(set(p) - {'design','fps','height'} == {'version','backend','assembly','lengths','finish','views',
                                 'engine','width','samples','seconds','exports'}, 'schema')
    valid(type(p['version']) is int and p['version'] == 1 and p['backend']=='BLENDER_NATIVE','version')
    design = p.get('design', {})
    fields = {'arm':(), 'joint':(), 'sentinel':(), 'gantry':('poses','ribs','pendulum'),
              'pilot':('height','look','reach','acting','gesture','wrist','hair','uniform','stance'), 'quay':('poses','ribs','seed','pendulum'),
              'alloy':('profile','blades'),'character':('rig','bones','offsets','targets','figure','point','curl','expressions','speech','retarget'),'compose':('materials','parts','camera','lights','clearance')}
    name = p['assembly']
    valid(name in fields and type(design) is dict,'assembly')
    allowed=set(fields[name])|{'direction','center','scale','compute'}
    if name in ('gantry','pilot','quay','alloy','compose'):
        allowed.add('cage')
    valid(set(design)<=allowed,'design')
    valid(type(design.get('cage',False)) is bool,'cage')
    for key in design.keys() & {'direction','center','reach'}:
        v=design[key]
        valid(type(v) is list and len(v)==3 and all(map(number,v)),key)
        valid(key!='direction' or any(v),key)
    valid(number(design.get('scale',1)) and design.get('scale',1)>0,'scale')
    valid(type(p['lengths']) is list and len(p['lengths']) == 2 and
          all(number(v) and v>0 for v in p['lengths']), 'lengths')
    if name in ('arm','sentinel'):
        valid(min(p['lengths'])>.97,'inlay clearance')
    if name in ('gantry','quay'):
        valid(min(p['lengths'])>.5,'fastener clearance')
    valid(p['finish'] in FINISHES or color_code(p['finish']), 'finish')
    valid(p['engine'] in ('cycles','eevee','oneapi'), 'engine')
    for k in ('width','samples'):
        valid(type(p[k]) is int and p[k]>0,k)
    for key, allowed in [('views',{'front','side','rear','hero'}),('exports',{'glb','obj','fbx'})]:
        v = p[key]
        valid(type(v) is list and len(v)==len(set(v)) and set(v)<=allowed,key)
    valid(number(p['seconds']) and p['seconds']>=0, 'seconds')
    valid(number(p.get('fps',1)) and p.get('fps',1)>0 and frame_count(p)>0,'fps or sequence too short')
    valid(type(p.get('height',1)) is int and p.get('height',1)>0,'output height')
    if name=='character':
        valid(design.get('rig') in ('game_engine','rigify.human'),'MPFB rig')
        valid(all(type(design.get(k,{})) is dict for k in ('bones','offsets')),'bone tracks')
        if 'retarget' in design:
            valid(design['rig']=='game_engine' and not design.get('bones') and not design.get('offsets'),
                  'retarget supplies game rig bone and offset tracks')
            validate_motion=globals().get('retarget_validate')
            if validate_motion is None:
                from art_retarget import retarget_validate as validate_motion
            validate_motion(design['retarget'],frame_count(p))
        expressions=design.get('expressions',{})
        valid(type(expressions) is dict and set(expressions)<=FACE_TRACKS
              and (not expressions or design['rig']=='game_engine'),'game expressions')
        if 'speech' in design:
            valid(design['rig']=='game_engine','game speech')
            convert=globals().get('speech_expressions')
            if convert is None:
                from art_speech import speech_expressions as convert
            speech=convert(design.pop('speech'),p.get('fps',frame_count(p)/(p['seconds'] or 5)),frame_count(p))
            conflict=(set(speech)|{'JawOpen'})&expressions.keys()
            valid(not conflict,'speech and manual tracks both control '+', '.join(sorted(conflict)))
            expressions=design['expressions']={**speech,**expressions}
        for keys in expressions.values():
            valid(type(keys) is list and keys and all(type(k) is list and len(k)==2 and type(k[0]) is int
                  and 1<=k[0]<=frame_count(p)+1 and number(k[1]) and 0<=k[1]<=1 for k in keys)
                  and all(a[0]<b[0] for a,b in zip(keys,keys[1:])), 'expression track')
        figure=design.get('figure',{})
        valid(type(figure) is dict and set(figure)<={'skin','hair','scarf','coat','trousers','hem','wind','gaze','brow'},'figure')
        for k in figure.keys() & {'skin','hair','scarf','coat','trousers'}:
            valid(color_code(figure[k]),'figure color')
        for k in ('wind','brow','hem'):
            valid(number(figure.get(k,0)),k)
        valid(0<figure.get('hem',.74)<.88,'hem above ground and below hip panel')
        gaze=figure.get('gaze',[0,0])
        valid(type(gaze) is list and len(gaze)==2 and all(map(number,gaze)),'gaze')
        targets=design.get('targets',{})
        valid(type(targets) is dict and set(targets)<={'torso','hand_ik.L','hand_ik.R','foot_ik.L','foot_ik.R'}
              and (not targets or design['rig']=='rigify.human'),'Rigify targets')
        valid(not targets.keys() & design.get('offsets',{}).keys(),'target and offset on same control')
        for key,n in [('point',5),('curl',6)]:
            tracks=design.get(key,{})
            valid(type(tracks) is dict and set(tracks)<={'L','R'}
                  and (not tracks or design['rig']=='rigify.human'),key)
            for side,rows in tracks.items():
                valid(type(rows) is list and rows and all(type(row) is list and len(row)==n
                      and type(row[0]) is int and all(map(number,row[1:]))
                      and (key!='point' or any(row[1:4])) for row in rows)
                      and all(a[0]<b[0] for a,b in zip(rows,rows[1:])),key)
                valid(not any((key=='point' and bone=='hand_ik.'+side) or
                      (key=='curl' and bone.startswith(('f_','thumb.')) and bone.endswith('.'+side))
                      for bone in design.get('bones',{})),key+' duplicates rotation')
        for bone,rows in [*design.get('bones',{}).items(),*design.get('offsets',{}).items(),*targets.items()]:
            valid(bone and type(rows) is list and rows and all(type(row) is list and len(row)==4 and
                  type(row[0]) is int and all(map(number,row[1:])) for row in rows)
                  and all(a[0]<b[0] for a,b in zip(rows,rows[1:])), 'bone keyframes')
    if name=='compose':
        composition(design,number,frame_count(p))
    valid(p['views'] and p['views'][0]=='hero','hero first')
    for key in design.keys() & {'ribs','blades','seed'}:
        valid(type(design[key]) is int and (key=='seed' or design[key]>=0),key)
    if 'compute' in design:
        valid(p['engine']=='cycles' and design['compute'] in ('cpu','oneapi'),'Cycles device')
    if 'pendulum' in design:
        v=design['pendulum']
        valid(type(v) is list and len(v)==2 and all(number(x) and x>0 for x in v),
              'positive pendulum length and damping ratio')
    valid(number(design.get('stance',.336)) and design.get('stance',.336)>0,'ankle spacing')
    valid(design.get('hair','cap') in ('cap','braid','crop'),'hair')
    valid(design.get('uniform','pilot') in ('pilot','courier'),'uniform')
    for key in design.keys() & {'acting','gesture','wrist'}:
        # [frame, yaw, nod, lean, smile, blink, brow, grasp] or
        # [frame, x, y, z, IK influence, upper FK, forearm FK]
        rows=design[key]
        valid(type(rows) is list and rows and all(type(r) is list and
              len(r)=={'acting':8,'gesture':7,'wrist':4}[key] and type(r[0]) is int and
              all(map(number,r[1:])) for r in rows),key)
        valid(all(a[0]<b[0] for a,b in zip(rows,rows[1:])),key+' order')
        valid(all(0<=x<=1 for r in rows for x in (r[4:] if key=='acting' else r[4:5])),key+' blend')
    if 'poses' in design:
        poses=design['poses']
        valid(type(poses) is list and poses and all(type(r) is list and len(r)==4 and
              type(r[0]) is int and all(map(number,r[1:])) for r in poses), 'pose')
        valid(all(a[0]<b[0] for a,b in zip(poses,poses[1:])), 'pose order')
    if 'profile' in design:
        section=design['profile']
        valid(type(section) is list and len(section)>=2 and all(type(r) is list and len(r)==2
              and all(map(number,r)) and r[1]>0 for r in section), 'lathe')
        valid(all(a[0]<b[0] for a,b in zip(section,section[1:])), 'lathe order')
    valid(number(design.get('height',1)) and design.get('height',1)>0 and
          number(design.get('look',0)), 'body')
    return p


def sha(file):
    h=hashlib.sha256()
    with file.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def record(path, content):
    t = path.with_suffix('.tmp')
    with t.open('x') as f:
        json.dump(content,f)
    t.replace(path)


def material(name,color,metal,rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    rgb = tuple((i/255)**2.2 for i in bytes.fromhex(color)) + (1,)
    m.diffuse_color = rgb
    shader = m.node_tree.nodes.get('Principled BSDF')
    for prop,value in [('Base Color',rgb),('Roughness',rough),('Metallic',metal)]:
        shader.inputs[prop].default_value = value
    if name == 'Signal':
        shader.inputs['Emission Color'].default_value = rgb
        shader.inputs['Emission Strength'].default_value = 3
    return m


def finish(obj,name,parent,loc,mat=None,bev=0):
    obj.name = name
    obj.parent = parent
    obj.location = loc
    if mat:
        obj.data.materials.append(mat)
    if bev:
        b = obj.modifiers.new('Machined edge','BEVEL')
        b.width, b.segments = bev, 3
        b.harden_normals = True
        obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return obj


def pivot(name,parent,loc):
    obj=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    return finish(obj,name,parent,loc)


def primitive(name,operation,**kwargs):
    # Adding each fastener with a UI operator would update every existing
    # dependency repeatedly, especially expensive while attaching the crew.
    mesh=bpy.data.meshes.new(name)
    bm=bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    operation(bm,calc_uvs=True,**kwargs)
    bm.to_mesh(mesh)
    bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def box(name,parent,loc,dims,mat,bev=.025):
    from mathutils import Matrix
    obj=primitive(name,bmesh.ops.create_cube,size=1,matrix=Matrix.Diagonal((*dims,1)))
    return finish(obj,name,parent,loc,mat,bev)


def disc(parent,loc,r,d,mat,vertical=False,segments=48):
    obj=primitive('Turned',bmesh.ops.create_cone,segments=segments,radius1=r,radius2=r,
                  depth=d,cap_ends=True)
    finish(obj,'Turned '+mat.name,parent,loc,mat,min(.018,d*.18))
    if not vertical:
        obj.rotation_euler.x = math.pi/2
    return obj


def casing(parent,length,width,mat):
    # Octagonal sections with a raised shoulder and a narrow wrist.
    vs,faces = [],[]
    for z,scale in [(.19,.72),(.46,1),(.74,1),(length-.47,.66),(length-.19,.6)]:
        for x,y in [(-.72,-1),(.72,-1),(1,-.65),(1,.65),(.72,1),(-.72,1),(-1,.65),(-1,-.65)]:
            vs.append((x*width*scale,y*.29*scale,z))
    for j in range(0,32,8):
        for i in range(8):
            a,b=j+i,j+(i+1)%8
            faces.append((a,b,b+8,a+8))
    faces += [tuple(reversed(range(8))),tuple(range(32,40))]
    mesh = bpy.data.meshes.new('Tapered shell')
    mesh.from_pydata(vs,[],faces)
    mesh.update()
    o = bpy.data.objects.new('Fairing',mesh)
    bpy.context.collection.objects.link(o)
    return finish(o,'Fairing',parent,(0,0,0),mat,.033)


def bearing(parent,r):
    disc(parent,(0,0,0),r,.72,steel)
    for sign in (-1,1):
        disc(parent,(0,sign*.38,0),r*.88,.08,paint)
        disc(parent,(0,sign*.43,0),r*.71,.045,black)
        disc(parent,(0,sign*.46,0),r*.54,.05,brass)
        disc(parent,(0,sign*.49,0),r*.37,.045,steel,segments=8)
        disc(parent,(0,sign*.515,0),r*.16,.02,light)
        for i in range(6):
            t=i*math.pi/3
            disc(parent,(.79*r*math.sin(t),sign*.43,.79*r*math.cos(t)),.026,.026,steel,segments=6)


def link(parent,length,width):
    bearing(parent,width*1.18)
    casing(parent,length,width,paint)
    for side in (-1,1):
        rail = box('Ceramic inlay',parent,(0,side*.258,length*.49),
                   (width*1.09,.085,length-.97),ivory,.036)
        rail.rotation_euler.x = side*.055
        for i in range(4):
            box('Vent',parent,(0,side*(.334-i*.006),.57+i*.095),
                (width*.77,.025,.04),black,.008)
        for z,r,depth,m in [(.54,.082,.33,steel),(length*.44,.065,length*.52,black),
                            (length*.71,.044,length*.3,brass)]:
            disc(parent,(side*width*.91,0,z),r,depth,m,True)


def arm(base,lengths,mirror=1):
    a,b=lengths
    shoulder = pivot('Shoulder',base,(0,0,0))
    link(shoulder,a,.37)
    elbow = pivot('Elbow',shoulder,(0,0,a))
    link(elbow,b,.31)
    wrist = pivot('Wrist',elbow,(0,0,b))
    bearing(wrist,.26)
    box('Palm',wrist,(0,0,.34),(.72,.39,.27),steel,.052)
    jaws=[]
    for side in (-1,1):
        j = pivot('Gripper',wrist,(side*.25,0,.43))
        jaws.append(j)
        box('Talon',j,(0,0,.28),(.14,.25,.65),brass,.035)
        box('Pad',j,(-side*.055,0,.55),(.18,.27,.2),black)
    for frame,pose in zip([1,21,41,61,81], [(-24,91,47,14),(-10,77,54,0),
                                             (-6,91,60,-9),(-23,110,35,0),(-24,91,47,14)]):
        for obj,angle in zip([shoulder,elbow,wrist,*jaws],
                             [mirror*v for v in pose[:3]]+[-pose[3],pose[3]]):
            obj.rotation_euler.y = math.radians(angle)
            obj.keyframe_insert('rotation_euler',index=1,frame=retime(frame))
    return shoulder


def shield(parent,at,width,height,depth,mat,tip=.12):
    # Fold the leading ridge out from an extruded kite. Local front is -Y.
    boundary=[(-.50,.22),(-.30,-.28),(0,-.55),(.30,-.28),(.50,.22),(0,.5)]
    v=[(x*width,y,z*height) for y in (-depth,0) for x,z in boundary]
    v.append((0,-depth-tip,0))
    faces=[(i,(i+1)%6,12) for i in range(6)]+[tuple(reversed(range(6,12)))]
    faces.extend((i,i+6,(i+1)%6+6,(i+1)%6) for i in range(6))
    mesh=bpy.data.meshes.new('Folded plate')
    mesh.from_pydata(v,[],faces)
    mesh.update()
    o=bpy.data.objects.new('Kite',mesh)
    bpy.context.collection.objects.link(o)
    return finish(o,'Kite',parent,at,mat,.018)


def sentinel(root,lengths):
    pelvis=pivot('Pelvis',root,(0,0,3.02))
    box('Hip block',pelvis,(0,0,0),(1.62,.85,.7),steel,.16)
    disc(pelvis,(0,0,.49),.55,.52,black,True)
    for i in range(3):
        disc(pelvis,(0,0,.32+.14*i),.59,.072,brass,True)
    chest=pivot('Chest',pelvis,(0,0,.76))
    box('Thorax',chest,(0,0,.55),(1.87,1.03,1.02),paint,.19)
    for sign in (-1,1):
        leg=pivot('Ankle',root,(sign*.91,0,0))
        leg.rotation_euler.z=sign*.15
        box('Heel',leg,(0,-.25,.18),(.98,1.62,.35),black,.1)
        box('Toe',leg,(0,-.58,.37),(.99,.99,.34),paint,.1)
        for i in range(3):
            box('Tread',leg,(0,-.67+.21*i,.56+i*.07),(.88,.25,.14),steel,.035)
        disc(leg,(0,0,.69),.35,.8,steel)
        casing(leg,1.83,.45,ivory)
        shield(leg,(0,-.31,1.05),1.04,1.45,.14,paint)
        shield(leg,(0,-.56,1.13),.15,.81,.04,brass,.045)
        knee=pivot('Knee',leg,(0,0,1.66))
        disc(knee,(0,0,0),.36,.8,black)
        shield(knee,(0,-.39,0),.8,.72,.16,ivory)
        thigh=box('Femur',knee,(-sign*.17,0,.72),(.64,.65,1.4),steel,.1)
        thigh.rotation_euler.y=-sign*.22
        shield(pelvis,(sign*.61,-.42,-.17),.9,1.26,.17,paint).rotation_euler.y=-sign*.26
        shield(chest,(sign*.49,-.51,.61),1.1,1.06,.2,ivory).rotation_euler.y=sign*.6
        port=pivot('Socket',chest,(sign*1.46,0,.9))
        port.rotation_euler.y=sign*math.radians(174)
        arm(port,lengths,sign)
        # Preserve silhouette at rest by canting each forearm toward the viewer.
        port.rotation_euler.z=sign*.71
        shoulder=pivot('Mantle',chest,(sign*1.5,0,1.08))
        box('Mantle core',shoulder,(0,0,0),(1.37,1.08,.75),black,.18)
        for j in range(3):
            plate=shield(shoulder,(sign*(.18-.12*j),-.45-.09*j,-.34+.26*j),
                         1.33,1.16,.14,paint if j!=1 else brass)
            plate.rotation_euler.y=sign*.62
        for i in range(3):
            fin=shield(shoulder,(sign*(.14+.33*i),.31,.85-.18*i),.47,2.3-.3*i,.37,ivory)
            fin.rotation_euler.y=sign*(.25+i*.19)
    for r,d,m in [(.47,-.69,black),(.4,-.78,brass),(.31,-.84,steel),(.23,-.91,light)]:
        disc(chest,(0,d,.58),r,.14,m,segments=12)
    head=pivot('Helmet',chest,(0,0,1.65))
    box('Helm',head,(0,0,0),(.81,.83,.92),steel,.17)
    box('Sight',head,(0,-.43,.02),(.72,.08,.115),light,.02)
    shield(head,(0,-.45,-.21),.5,.49,.09,ivory)
    for side in (-1,1):
        shield(head,(side*.38,-.23,.24),.22,1.2,.19,brass).rotation_euler.y=side*.29
    shield(head,(0,-.41,.28),.77,.42,.09,paint)
    bpy.ops.mesh.primitive_torus_add(major_radius=.94,minor_radius=.036,major_segments=64)
    finish(bpy.context.object,'Aureole',head,(0,.59,.08),brass).rotation_euler.x=math.pi/2


def loft(name,parent,at,rings,mat,bevel=0,smooth=False):
    """Close a stack of correspondingly wound sections. Keep the control cage."""
    n=len(rings[0])
    tip=n*(len(rings)-1)
    faces=[tuple(reversed(range(n))),tuple(range(tip,tip+n))]
    for base in range(0,tip,n):
        for i in range(n):
            a,b=base+i,base+(i+1)%n
            faces.append((a,b,b+n,a+n))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([v for ring in rings for v in ring],[],faces)
    mesh.update()
    if smooth:
        for face in mesh.polygons:
            face.use_smooth=face.index>=2
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj,name,parent,at,mat,bevel)


def turned(name,parent,at,profile,mat,n=48,bev=.009):
    return loft(name,parent,at,[[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z)
                for i in range(n)] for z,r in profile],mat,bev)


def plate(name,parent,at,outline,depth,mat,bevel=.018):
    return loft(name,parent,at,[[(x,y,z) for x,z in outline] for y in (depth/2,-depth/2)],mat,bevel)


def pin(parent,pos,r,depth):
    disc(parent,pos,r,depth,black)
    x,y,z=pos
    for side in (-1,1):
        for height,width,h,m,n in [(.01,.94,.05,steel,32),(.049,.8,.06,brass,24),
                                   (.095,.63,.044,black,24),(.13,.45,.05,ivory,8),
                                   (.166,.19,.03,steel,6)]:
            disc(parent,(x,y+side*(depth/2+height),z),r*width,h,m,segments=n)


def surface(mat,scale,roughness,depth):
    """Vary microsurface and roughness together, preserving the base metal colour."""
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    noise=nodes.new('ShaderNodeTexNoise')
    noise.location=(-800,20)
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=5
    remap=nodes.new('ShaderNodeMapRange')
    remap.location=(-470,240)
    remap.inputs['To Min'].default_value=roughness[0]
    remap.inputs['To Max'].default_value=roughness[1]
    bump=nodes.new('ShaderNodeBump')
    bump.location=(-460,-70)
    bump.inputs['Distance'].default_value=depth
    links.new(noise.outputs['Fac'],remap.inputs['Value'])
    links.new(noise.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    links.new(remap.outputs['Result'],shader.inputs['Roughness'])


def boom(parent,length,ribs):
    # Two cheek plates carry the load around the inboard telescopic actuator.
    L=length
    for side in (-1,1):
        plate('Web',parent,(0,side*.22,0),[(-.23,0),(.23,0),(.32,L*.27),
              (.16,L-.12),(.1,L),(-.16,L),(-.35,L*.33)],.125,paint,.025)
        plate('Wear strip',parent,(0,side*.285,0),[(-.21,.27),(-.05,.27),
              (.055,L-.22),(-.10,L-.22),(-.28,.33*L)],.027,ivory,.009)
        for index in range(ribs):
            t=(index+.5)/ribs
            rib=box('Louvre',parent,(.14-.06*t,side*.29,L*(.29+.28*t)),
                    (.16-.06*t,.024,L*.14/ribs),black,.006)
            rib.rotation_euler.y=-.36
        for z in (.25,L-.25):
            disc(parent,(-.055,.305*side,z),.039,.041,steel,segments=6)
    for at in (.3,.79):
        disc(parent,(0,0,L*at),.085,.39,steel)


def load_swing(xs,seconds,length,damping):
    """Small-angle pendulum on a laterally accelerating pivot, periodic solution.
    +Y rotation moves the hanging end towards -X. Solve in the frequency
    domain to avoid time-step instability and a jump at the replay seam.
    """
    n=len(xs)
    natural=math.sqrt(9.81/length)
    try:
        import numpy as np
    except ImportError:
        pass  # Keep the standalone pure-Python reference usable.
    else:
        w=math.tau * np.fft.rfftfreq(n,d=seconds/n)
        response=-w*w/length/(natural**2-w*w+2j*damping*natural*w)
        return np.fft.irfft(np.fft.rfft(xs)*response,n=n).tolist()
    import cmath
    result=[0.]*n
    for k in range(1,n//2+1):
        phase=[cmath.exp(1j*math.tau*k*i/n) for i in range(n)]
        x=sum(a*z.conjugate() for a,z in zip(xs,phase))/n
        w=math.tau*k/seconds
        theta=(-w*w*x/length)/(natural**2-w*w+2j*damping*natural*w)
        for i,z in enumerate(phase):
            result[i]+=(theta*z).real*(1 if 2*k==n else 2)
    return result


def gantry(root,lengths,design,seconds):
    a,b=lengths
    turned('Foot',root,(0,0,0),[(0,1.15),(.12,1.15),(.2,1),(.4,.87),(.49,.87)],steel)
    for z,r,h,m in [(.21,1,.042,brass),(.49,.9,.13,black),(.62,.85,.17,paint)]:
        disc(root,(0,0,z),r,h,m,True)
    for i in range(16):
        t=math.tau*i/16
        disc(root,(1.05*math.cos(t),1.05*math.sin(t),.15),.051,.09,black,True,6)
    for side in (-1,1):
        plate('Cheek',root,(0,side*.32,.67),[(-.68,0),(.6,0),(.24,.63),
              (-.24,.63),(-.68,.3)],.18,paint,.04)
    shoulder=pivot('Hoist',root,(0,0,1.22))
    elbow=pivot('Dipper',shoulder,(0,0,a))
    head=pivot('Pendant',elbow,(0,0,b))
    pin(shoulder,(0,0,0),.35,.88)
    pin(elbow,(0,0,0),.30,.72)
    pin(head,(0,0,0),.22,.6)
    for obj,L in ((shoulder,a),(elbow,b)):
        boom(obj,L,design.get('ribs',6))
    plate('Counterweight',shoulder,(-.27,0,.50),[(-.68,-.24),(.1,-.24),
          (.18,.35),(-.50,.42),(-.68,.23)],.77,steel,.048)
    for i in range(3):
        plate('Caution',shoulder,(-.86+.18*i,0,.5),[(0,-.18),(.09,-.18),(.23,.23),(.14,.23)],
              .79,brass,.007)
    # Spotter pod on one face only, away from the counterweight.
    disc(elbow,(-.29,-.22,.49),.115,.35,black,True)
    disc(elbow,(-.29,-.22,.61),.12,.07,light,True)
    turned('Lamp',head,(0,0,-.88),[(0,.28),(.16,.34),(.35,.28),(.4,.12),(.87,.12)],steel)
    for z,r,d,m in [(-.85,.33,.12,brass),(-.78,.34,.045,black),
                    (-.66,.32,.08,paint),(-.48,.15,.05,brass),(-.28,.15,.10,black)]:
        disc(head,(0,0,z),r,d,m,True)
    disc(head,(0,0,-.94),.29,.12,light,True)
    # Both ends of each cylinder are pinned. Bake the ram length and angle so
    # engines without Blender constraints can reproduce the changing stroke.
    pistons=[]
    for side in (-1,1):
        origin=Vector((.63,side*.48,.65))
        mount=Vector((.16,side*.48,a*.54))
        plate('Trunnion',root,(.61,side*.44,.48),[(-.22,0),(.14,0),(.12,.19),
              (.04,.26),(-.06,.24)],.17,steel)
        pin(root,origin,.12,.18)
        pin(shoulder,mount,.108,.21)
        disc(shoulder,(.16,side*.36,a*.54),.08,.2,steel)
        barrel=pivot('Hydraulic',root,origin)
        ram=turned('Piston',barrel,(0,0,0),[(0,.056),(1,.056)],ivory,24,0)
        turned('Bore',barrel,(0,0,0),[(0,.10),(.17,.112),(.23,.094),(.65,.094)],brass)
        for z in (.13,.59):
            disc(barrel,(0,0,z),.113,.072,black,True)
        pistons.append((barrel,ram,origin,mount))
    poses=design.get('poses',[(1,-26,131,0),(10,-31,126,-5),(30,5,108,9),
                              (38,8,111,-6),(48,6,111,2),(57,6,111,0),
                              (71,-27,132,-8),(77,-26,131,3),(81,-26,131,0)])
    for frame,angle,bend,swing in poses:
        if 'poses' not in design:
            frame=retime(frame)
        for obj,value in ((shoulder,angle),(elbow,bend),(head,swing-angle-bend)):
            obj.rotation_euler.y=math.radians(value)
            obj.keyframe_insert('rotation_euler',index=1,frame=frame)
    scene=bpy.context.scene
    if 'pendulum' in design:
        samples=[]
        for frame in range(1,scene.frame_end+2):
            scene.frame_set(frame)
            samples.append((head.matrix_world.translation.x,head.rotation_euler.y,
                            shoulder.rotation_euler.y,elbow.rotation_euler.y))
        valid(all(math.isclose(u,v,abs_tol=1e-5) for u,v in zip(samples[0],samples[-1])),
              'pendulum needs matching first and return pose')
        response=load_swing([x[0] for x in samples[:-1]],seconds,*design['pendulum'])
        for frame,delta in enumerate(response+[response[0]],1):
            head.rotation_euler.y=samples[frame-1][1]+delta
            head.keyframe_insert('rotation_euler',index=1,frame=frame)
    for frame in range(1,scene.frame_end+2):
        scene.frame_set(frame)
        for barrel,ram,origin,mount in pistons:
            delta=shoulder.matrix_local @ mount-origin
            barrel.rotation_euler.y=math.atan2(delta.x,delta.z)
            barrel.keyframe_insert('rotation_euler',index=1,frame=frame)
            ram.scale.z=delta.length
            ram.keyframe_insert('scale',index=2,frame=frame)
    scene.frame_set(1)


def alloy(root,design):
    surface(steel,115,(.13,.5),.0018)
    surface(brass,56,(.17,.36),.003)
    surface(paint,38,(.16,.33),.0025)
    shader=paint.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Metallic'].default_value=0
    shader.inputs['Coat Weight'].default_value=.55
    # A replaceable bell-shaped cast shroud, stepped hub and pitched vanes.
    profile=design.get('profile',[(0,1.1),(.1,1.1),(.18,.91),(.66,.84),(.74,.98),(.83,.98)])
    turned('Shroud',root,(0,0,0),profile,paint,96,.022)
    z,r=profile[-1]
    for dz,radius,depth,m in [(.01,1,.045,brass),(.055,.93,.07,steel),
                              (.115,.89,.05,black),(.20,.42,.23,steel),
                              (.32,.36,.06,brass),(.37,.23,.08,black),(.43,.15,.08,steel)]:
        disc(root,(0,0,z+dz*r),radius*r,depth*r,m,True,96)
    count=design.get('blades',24)
    for i in range(count):
        t=math.tau*i/count
        blade=plate('Vane',root,(0,0,z),[(.37,.14),(.85,.14),(.78,.22),(.39,.31)],
                    .065,brass,.012)
        blade.rotation_euler=(.42,0,t)
        blade.scale=(r,r,r)
    for i in range(8):
        t=math.tau*i/8
        disc(root,(.29*r*math.cos(t),.29*r*math.sin(t),z+.36*r),.035*r,.05*r,ivory,True,6)


def pilot(root,design):
    """A clothed study in metres. Use one weighted skin and separate FK / hand target."""
    skin=material('Terra','ac6345',0,.51)
    ink=material('Indigo','18182d',0,.61)
    lining=material('Saffron','fcad39',0,.5)
    wool=material('Marine','263c51',0,.75)
    hide=material('Leather','472c2a',0,.39)
    hair=material('Chestnut','542931',0,.49)
    for m in (ivory,paint):
        m.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=0
    meshes=[]
    bones={}
    def bind(obj,bone):
        g=obj.vertex_groups.new(name=bone)
        g.add(range(len(obj.data.vertices)),1,'REPLACE')
        meshes.append(obj)
        return obj

    acting=design.get('acting')
    hairdo=design.get('hair','cap')
    # Temporary groups survive mesh joining and identify exact facial islands.
    def mark(obj,region):
        obj.vertex_groups.new(name='Face.'+region).add(range(len(obj.data.vertices)),1,'REPLACE')
        return obj

    def ellipse(bone,name,at,radii,m,tilt=0):
        obj=primitive(name,bmesh.ops.create_uvsphere,u_segments=20,v_segments=12,radius=1)
        finish(obj,name,None,at,m)
        obj.scale=radii
        obj.rotation_euler.y=tilt
        for f in obj.data.polygons:
            f.use_smooth=True
        return bind(obj,bone)

    def garment(bone,name,sections,m):
        rings=[[(x+rx*math.cos(i*math.tau/24),y+ry*math.sin(i*math.tau/24),z)
                for i in range(24)] for x,y,z,rx,ry in sections]
        return bind(loft(name,None,(0,0,0),rings,m,smooth=True),bone)

    def sleeve(first,second,a,b,c,width,m):
        # Construct a single bent tube with blended weights across the joint.
        a,b,c=map(Vector,(a,b,c))
        rings=[]
        weights=[]
        normal=(b-a).cross(c-b).normalized()
        for t,r,w in [(0,.6,0),(.13,1,0),(.41,.96,0),(.77,.84,0),(.92,.79,.18),
                      (1,.76,.5),(1.1,.74,.85),(1.29,.79,1),(1.74,.65,1),(2,.49,1)]:
            p=a.lerp(b,t) if t<=1 else b.lerp(c,t-1)
            tangent=(b-a).normalized().lerp((c-b).normalized(),w).normalized()
            axis=tangent.cross(normal)
            rings.append([p+width*r*(normal*math.cos(i*math.tau/16)+axis*math.sin(i*math.tau/16))
                          for i in range(16)])
            weights.append(w)
        obj=loft('Tailored seam',None,(0,0,0),rings,m,smooth=True)
        groups=[obj.vertex_groups.new(name=key) for key in (first,second)]
        for k,w in enumerate(weights):
            for g,v in zip(groups,(1-w,w)):
                if v:
                    g.add(range(k*16,(k+1)*16),v,'REPLACE')
        meshes.append(obj)

    bones['hips']=((0,0,.83),(0,0,1.01),None)
    bones['spine']=((0,0,1.01),(0,0,1.44),'hips')
    bones['head']=((0,0,1.44),(0,0,1.76),'spine')
    body=garment('spine','Jacket',[(0,0,z,x,y) for z,x,y in
                 [(.88,.166,.13),(.90,.175,.138),(1.09,.136,.12),(1.17,.133,.105),
                  (1.31,.176,.122),(1.38,.184,.107),(1.425,.148,.095),(1.445,.073,.081)]],paint)
    ellipse('hips','Trousers',(0,0,.886),(.16,.12,.126),wool)
    for z,r,m in [(1,.162,hide),(1.044,.155,hide),(1.066,.15,brass)]:
        garment('spine','Belt',[(0,0,z,r,.133),(0,0,z+.026,r,.133)],m)
    bind(box('Clasp',None,(0,-.134,1.04),(.082,.014,.066),brass,.005),'spine')
    for k in range(4):
        bind(disc(None,(-.025,-.119,1.13+.065*k),.011,.018,brass,segments=12),'spine')
    for side in (-1,1):
        suffix='.L' if side>0 else '.R'
        hip=(side*.09,0,.89)
        spread=design.get('stance',.336)*.5
        knee=(side*(.125+.5*(spread-.168)),-.076*side-.06,.493)
        ankle=(side*spread,-.084*side,.095)
        shoulder=(side*.181,0,1.369)
        elbow=(side*.272,-.005 if side>0 else .062,1.077)
        wrist=(side*.303,-.156,.866)
        thigh,shin,arm,fore,hand,foot=[s+suffix for s in ('thigh','shin','arm','forearm','hand','foot')]
        bones[thigh]=(hip,knee,'hips')
        bones[shin]=(knee,ankle,thigh)
        bones[foot]=(ankle,(ankle[0],ankle[1]-.15,.035),shin)
        bones[arm]=(shoulder,elbow,'spine')
        bones[fore]=(elbow,wrist,arm)
        bones[hand]=(wrist,(wrist[0],wrist[1]-.045,.76),fore)
        sleeve(thigh,shin,hip,knee,ankle,.091,wool)
        sleeve(arm,fore,shoulder,elbow,wrist,.076,paint)
        ellipse(arm,'Shoulder seam',(side*.191,0,1.356),(.084,.091,.079),ivory)
        x,y,z=ankle
        for offset,depth,m in [(0,.03,black),(.03,.067,hide)]:
            garment(foot,'Boot',[(x+side*.017,y-.053,offset,.065,.129),
                                  (x+side*.017,y-.053,offset+depth*.55,.068,.13),
                                  (x+side*.017,y-.042,offset+depth,.063,.11)],m)
        def calf(z,r):
            # Fit along the shin center line so the trouser mesh stays inside.
            u=(z-ankle[2])/(knee[2]-ankle[2])
            return (x+u*(knee[0]-x),y+u*(knee[1]-y),z,r,r+.004)
        garment(shin,'Gaiter',[calf(.067,.063),calf(.153,.065),calf(.328,.081)],hide)
        garment(shin,'Cuff',[calf(.29,.084),calf(.318,.084)],brass)
        v=Vector(wrist)
        u=(Vector(elbow)-v).normalized()
        cuff=turned('Cuff',None,v,[(0,.048),(.041,.052),(.066,.05)],hide,24,.004)
        cuff.rotation_euler=u.to_track_quat('Z','Y').to_euler()
        bind(cuff,fore)
        if acting:
            ellipse(hand,'Glove cuff',v,(.039,.04,.038),hide)
            ellipse(hand,'Palm',v+Vector((0,-.016,-.041)),(.024,.043,.055),hide)
            for i,length in enumerate((.059,.077,.082,.071)):
                knuckle=v+Vector((0,.013-.019*i,-.076))
                digit='digit'+str(i)+suffix
                bones[digit]=(knuckle,knuckle+Vector((0,0,-length)),hand)
                ellipse(digit,'Finger',knuckle+Vector((0,0,-length*.46)),(.012,.009,length*.58),hide)
                ellipse(digit,'Reinforcement',knuckle+Vector((.008*side,0,-.012)),(.006,.008,.012),brass)
            ellipse(hand,'Thumb',v+Vector((-side*.016,-.047,-.046)),(.014,.016,.039),hide,.34*side)
        else:
            ellipse(hand,'Glove',v+Vector((0,-.016,-.047)),(.04,.05,.081),hide)
            ellipse(hand,'Thumb',v+Vector((-side*.024,-.049,-.032)),(.02,.031,.04),hide)
    bind(box('Tool pouch',None,(-.153,-.09,.974),(.091,.094,.136),hide,.017),'hips')
    bind(box('Flap',None,(-.153,-.135,.997),(.09,.026,.054),brass,.009),'hips')
    if design.get('uniform')=='courier':
        # Diagonal dispatch strap and a stepped cross-body envelope.
        for dx,width,mat in ((0,.052,hide),(.018,.005,lining)):
            band=plate('Bandolier',None,(dx,-.131,1.07),[(-.126,0),(-.126+width,0),
                       (.138+width,.313),(.138,.313)],.011,mat,0)
            band.rotation_euler.x=-.07
            if dx:
                band.location.y-=.007
            bind(band,'spine')
        for y,w,h,z,m in [(-.153,.184,.152,.979,hide),(-.177,.194,.073,1.022,lining),
                          (-.191,.044,.055,.996,brass)]:
            bind(box('Dispatch case',None,(-.116,y,z),(w,.033,h),m,0),'hips')
    ellipse('head','Neck',(0,.006,1.482),(.062,.072,.111),skin)
    for i in range(3):
        ellipse('spine','Scarf',(0,-.019,1.43+i*.024),(.135-i*.011,.131-i*.006,.043),lining,(-1)**i*.16)
    ellipse('spine','Knot',(-.107,-.08,1.447),(.044,.05,.042),lining)
    bind(plate('Silk',None,(-.093,-.129,1.439),[(-.048,-.26),(.03,-.183),
               (.017,.014),(-.02,.014)],.018,lining,.005),'spine')
    garment('head','Face',[(0,y,z,rx,ry) for y,z,rx,ry in
             [(-.049,1.509,.033,.038),(-.025,1.526,.065,.073),(-.006,1.577,.087,.101),
              (-.009,1.623,.094,.102),(0,1.68,.092,.112),(.012,1.745,.076,.08),
              (.012,1.756,.04,.04)]],skin)
    ellipse('head','Nose',(0,-.107,1.593),(.013,.018,.023),skin)
    if acting:
        mark(ellipse('head','Lip',(0,-.103,1.555),(.026,.006,.004),hide),'mouth')
        mark(ellipse('head','Cupid bow',(0,-.104,1.558),(.023,.006,.0025),hair),'mouth')
    else:
        ellipse('head','Lip',(0,-.103,1.556),(.026,.004,.003),hide,-.08)
    ellipse('head','Hair',(0,.039,1.668),(.107,.101,.117),hair)
    if hairdo=='cap':
        ellipse('head','Bun',(-.04,.127,1.694),(.068,.077,.069),hair)
    elif hairdo=='braid':
        # Alternate overlapping locks toward the tip, following the shoulder.
        for i in range(10):
            t=i/9
            r=.044*(1-.53*t)
            ellipse('head','Plait',(-.06-.125*t,.111-.114*t,1.696-.259*t),
                    (r,r,r*1.31),hair,(-1)**i*.65)
        ellipse('head','Tie',(-.18,.004,1.451),(.029,.029,.017),lining,.43)
    for side in (-1,1):
        ellipse('head','Side part',(side*.082,-.026,1.681),(.024,.074,.063),hair,.17*side)
        ellipse('head','Ear',(side*.089,-.001,1.605),(.017,.023,.028),skin)
        if acting:
            ellipse('head','Stud',(side*.098,-.018,1.589),(.008,.009,.009),brass)
            for name,x,y,z,r,m in [('Sclera',.037,-.101,1.618,(.02,.008,.011),ivory),
                                   ('Iris',.036,-.107,1.618,(.009,.004,.010),ink),
                                   ('Glint',.033,-.111,1.622,(.0026,.002,.0026),ivory)]:
                mark(ellipse('head',name,(side*x,y,z),r,m),'eyes')
            mark(ellipse('head','Lash',(side*.037,-.108,1.627),(.022,.004,.002),ink,-.05*side),'lid')
            mark(ellipse('head','Brow',(side*.039,-.102,1.645),(.025,.006,.005),hair,-side*.16),'brow')
        else:
            ellipse('head','Eye',(side*.039,-.101,1.619),(.011,.007,.015),ink)
            ellipse('head','Glint',(side*.039-.004,-.107,1.624),(.003,.002,.003),ivory)
            ellipse('head','Brow',(side*.039,-.103,1.646),(.026,.006,.006),hair,-side*.18)
        if hairdo=='cap':
            for y,r,m in [(-.096,.043,hide),(-.112,.039,brass),(-.124,.033,steel)]:
                bind(disc(None,(side*.047,y,1.716),r,.021,m),'head')
    if hairdo=='cap':
        ellipse('head','Cap',(0,.003,1.73),(.109,.118,.07),paint)
        ellipse('head','Swept fringe',(-.026,-.089,1.69),(.089,.03,.027),hair,-.32)
    else:
        ellipse('head','Crown',(0,.012,1.723),(.106,.114,.075),hair)
        for i in range(6):
            ellipse('head','Lock',(-.049+.012*i,-.076-.005*i,1.696+.008*i),
                    (.064,.027,.024),hair,-.49+.055*i)
        for i in range(2):
            ellipse('head','Slide',(.071,-.08,1.681+i*.014),(.021,.01,.004),lining,.41)

    bpy.ops.object.armature_add(enter_editmode=True)
    rig=bpy.context.object
    rig.name='Pilot'
    rig.parent=root
    edit=rig.data.edit_bones
    edit.remove(edit[0])
    for name,(start,end,parent) in bones.items():
        bone=edit.new(name)
        bone.head,bone.tail=start,end
        if parent:
            bone.parent=edit[parent]
            bone.use_connect=(bone.head-bone.parent.tail).length<1e-6
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    for mesh in meshes:
        mesh.select_set(True)
    bpy.context.view_layer.objects.active=body
    bpy.ops.object.join()
    body.name='Flight suit'
    body.parent=rig
    body.modifiers.new('Skin','ARMATURE').object=rig
    head=rig.pose.bones['head']
    head.rotation_mode='XYZ'
    target=pivot('Wrist target',root,design.get('reach',(.397,-.32,1.24)))
    ik=rig.pose.bones['forearm.L'].constraints.new('IK')
    ik.target=target
    ik.chain_count=2
    ik.use_stretch=False
    if acting:
        # Basis coordinates are local to the joined suit. Leave the skull and
        # underlying weights intact when forming each expression.
        body.shape_key_add(name='Basis')
        smile,blink,brow=[body.shape_key_add(name=k) for k in ('Smile','Blink','Brow raise')]
        zones={g.index:g.name[5:] for g in body.vertex_groups if g.name.startswith('Face.')}
        for v in body.data.vertices:
            for g in v.groups:
                zone=zones.get(g.group)
                if zone=='mouth':
                    u=v.co.x/.026
                    smile.data[v.index].co+=Vector((u*.006,u*u*.007,u*u*.012))
                elif zone=='eyes':
                    pt=blink.data[v.index].co
                    pt.z=1.617+(pt.z-1.617)*.035
                    pt.y+=.023
                elif zone=='lid':
                    blink.data[v.index].co.z-=.010
                elif zone=='brow':
                    brow.data[v.index].co.z+=.012*(1.3-abs(v.co.x)*8)
        for k in sorted(zones,reverse=True):
            body.vertex_groups.remove(body.vertex_groups[k])
        spine=rig.pose.bones['spine']
        spine.rotation_mode='XYZ'
        free=rig.pose.bones['hand.R']
        free.rotation_mode='XYZ'
        free.rotation_euler.y=math.radians(55)
        for frame,yaw,nod,lean,up,shut,lift,grip in acting:
            for key,value in ((smile,up),(blink,shut),(brow,lift)):
                key.value=value
                key.keyframe_insert('value',frame=frame)
            head.rotation_euler=(math.radians(nod),math.radians(design.get('look',0)+yaw),0)
            head.keyframe_insert('rotation_euler',frame=frame)
            spine.rotation_euler.x=math.radians(lean)
            spine.keyframe_insert('rotation_euler',frame=frame)
            for i in range(4):
                digit=rig.pose.bones['digit'+str(i)+'.L']
                digit.rotation_mode='XYZ'
                digit.rotation_euler.z=grip*(1.24-.07*i)
                digit.keyframe_insert('rotation_euler',frame=frame)
    else:
        # A delayed glance leads the wrist, with an editable still at frame one.
        for frame,angle in ((1,0),(16,-12),(39,10),(54,6),(81,0)):
            head.rotation_euler.y=math.radians(design.get('look',16)+angle)
            head.keyframe_insert('rotation_euler',frame=retime(frame))
    for frame,x,y,z in design.get('wrist',[]):
        hand=rig.pose.bones['hand.L']
        hand.rotation_mode='XYZ'
        hand.rotation_euler=tuple(map(math.radians,(x,y,z)))
        hand.keyframe_insert('rotation_euler',frame=frame)
    if 'gesture' in design:
        for frame,x,y,z,blend,upper,fore in design['gesture']:
            target.location=(x,y,z)
            target.keyframe_insert('location',frame=frame)
            ik.influence=blend
            ik.keyframe_insert('influence',frame=frame)
            for key,angle in (('arm.L',upper),('forearm.L',fore)):
                bone=rig.pose.bones[key]
                bone.rotation_mode='XYZ'
                bone.rotation_euler.x=math.radians(angle)
                bone.keyframe_insert('rotation_euler',frame=frame)
    else:
        home=target.location.copy()
        for frame,dz in ((1,0),(23,-.084),(48,.113),(60,.078),(81,0)):
            target.location.z=home.z+dz
            target.keyframe_insert('location',frame=retime(frame))
    root.scale=(design.get('height',1.8)/1.8,)*3


def quay(root,design):
    """Frame the articulation against an open shipping channel at sunset."""
    import random
    rng=random.Random(design.get('seed',17))
    yard=material('Pier','344159',.21,.57)
    seawall=material('Breakwater','1d2d41',.12,.62)
    water=material('Channel','457899',0,.15)
    water.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value=1.333
    surface(water,80,(.04,.15),.021)
    graph=water.node_tree
    generated=graph.nodes.new('ShaderNodeTexCoord')
    stretch=graph.nodes.new('ShaderNodeVectorMath')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(1,7,1)
    generated.location=(-1340,40)
    stretch.location=(-1080,40)
    graph.links.new(generated.outputs['Generated'],stretch.inputs[0])
    graph.links.new(stretch.outputs[0],graph.nodes['Noise Texture'].inputs['Vector'])
    surface(yard,55,(.18,.59),.004)
    def glow(name,color,strength):
        m=material(name,color,0,.5)
        bsdf=m.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Emission Color'].default_value=m.diffuse_color
        bsdf.inputs['Emission Strength'].default_value=strength
        return m

    amber=glow('Harbour lamp','ff802f',4)
    sky=glow('Afterglow','151935',1)
    graph=sky.node_tree
    tc=graph.nodes.new('ShaderNodeTexCoord')
    separate=graph.nodes.new('ShaderNodeSeparateXYZ')
    ramp=graph.nodes.new('ShaderNodeValToRGB')
    tc.location=(-900,300)
    separate.location=(-670,300)
    ramp.location=(-400,300)
    colors=ramp.color_ramp.elements
    colors[0].color=(1,.2,.06,1)
    colors[1].color=(.018,.04,.13,1)
    for z,color in ((.125,(1,.46,.21,1)),(.21,(.71,.19,.12,1)),
                    (.38,(.19,.09,.19,1)),(.67,(.05,.08,.16,1))):
        colors.new(z).color=color
    graph.links.new(tc.outputs['Generated'],separate.inputs[0])
    graph.links.new(separate.outputs['Z'],ramp.inputs[0])
    graph.links.new(ramp.outputs[0],graph.nodes['Principled BSDF'].inputs['Emission Color'])
    box('Sky',root,(0,42,13),(116,.1,32),sky,0)
    disc(root,(10.93,40,6.47),2.89,.1,glow('Setting sun','ffd279',6),segments=96)
    box('Channel',root,(0,2,-.93),(120,98,.12),water,0)
    for i,(y,color) in enumerate(((31,'b56469'),(24,'85566a'),(16,'3e3956'))):
        ridge=glow('Escarpment',color,.7)
        # Keep the far bank lower in the navigable gap.
        trace=[(x,-.37+rng.uniform(.1,.7)+abs(x-8)*rng.uniform(.072,.21))
               for x in range(32,-33,-2)]
        plate('Ridge',root,(0,y,0),[(-32,-2),(32,-2),*trace],1,ridge,0)
        for side in (-1,1):
            x=(-6 if side<0 else 10)+side*rng.uniform(2,4)
            h=rng.uniform(2,6)
            turned('Stack',root,(x,y,0),[(-1,.61),(h*.4,.46),(h*.43,.25),(h,.19)],ridge,10,0)
            disc(root,(x,y,h),.12,.14,amber,True,8)
    box('Quay',root,(-5,0,-.72),(13,5,1.24),seawall,.05)
    for i in range(10):
        box('Expansion joint',root,(.84-i*1.3,0,-.06),(1.288,5,.12),yard,.009)
    for i in range(10):
        box('Line',root,(1.325,-2.3+i*.5,.009),(.145,.31,.015),brass,.004)
    for i in range(6):
        x=1-i*1.65
        box('Bumper',root,(x,-2.51,-.52),(.27,.24,.95),black,.05)
        box('Strip',root,(x,-2.641,-.22),(.17,.02,.062),amber,.005)
    for x in (2.85,4.8,6.89):
        for y in (3.4,4.7):
            turned('Pile',root,(x,y,0),[(-1,.18),(.19,.18),(.22,.22),(.34,.21)],seawall,12)
            disc(root,(x,y,.31),.215,.035,amber,True,12)
    box('Jetty',root,(4.87,4.037,-.05),(4.52,1.5,.17),yard,.03)
    for x,y,h in ((-3.86,-.32,5.97),(7.18,4.65,3.46)):
        turned('Telegraph',root,(x,y,0),[(0,.135),(.31,.136),(.35,.09),(h,.067)],black,12)
        box('Yardarm',root,(x,y,h-.26),(.17,1.34,.094),black,.024)
        disc(root,(x,y,h),.079,.143,amber,True,12)
    for side in (-1,1):
        rings=[]
        for j in range(33):
            t=j/32
            z=5.77-t*2.51-(2.85+.47*side)*t*(1-t)
            rings.append([(-3.86+11.04*t, -.32+t*4.97+.49*side+dy,z+dz)
                          for dy,dz in ((-.011,-.011),(.011,-.011),(.011,.011),(-.011,.011))])
        loft('Catenary',root,(0,0,0),rings,black)
    crew=pivot('Operator',root,(-2.15,-.65,0))
    crew.rotation_euler.z=1.05
    pilot(crew,{'look':18})
    crew.scale=(1,1,1)


def sunset(scene):
    scene.world=bpy.data.worlds.new('Dusk')
    scene.world.color=(.018,.038,.105)
    for pos,aim,energy,size,rgb in [((5,4,5),(1,0,1),1450,4,(1,.32,.074)),
                                    ((-3,-3,5),(-1,0,1),510,5,(.31,.58,1)),
                                    ((1,-4,1),(0,0,1),112,4,(.35,.86,1))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        l=bpy.context.object
        l.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        l.data.energy,l.data.size,l.data.color=energy,size,rgb
    bpy.ops.object.camera_add()
    scene.camera=bpy.context.object
    scene.camera.data.lens=44


def character(root,d,job=None,progress=None):
    """Use a local MPFB installation and optional bundled Rigify. Never save preferences."""
    import addon_utils
    import tomllib
    valid(not bpy.app.online_access,'MPFB requires Blender offline mode')
    rigify=d['rig']=='rigify.human'
    if rigify:
        valid(addon_utils.enable('rigify',default_set=True,persistent=False),'bundled Rigify')
    candidates=[]
    for repo in bpy.context.preferences.extensions.repos:
        if repo.module not in ('blender_org','user_default'):
            continue
        folder=Path(repo.directory)/'mpfb'
        manifest=folder/'blender_manifest.toml'
        if manifest.is_file():
            info=tomllib.loads(manifest.read_text(encoding='utf-8'))
            valid(info['id']=='mpfb' and info['version'] in ('2.0.18','2.0.19'),'review installed MPFB')
            candidates.append(('bl_ext.'+repo.module+'.mpfb',folder,info['version']))
    valid(len(candidates)==1,'expected one reviewed MPFB extension')
    name,folder,version=candidates[0]
    module=addon_utils.enable(name,default_set=True,persistent=False)
    valid(module and Path(module.__file__).resolve()==(folder/'__init__.py').resolve(),'MPFB module')
    human=sys.modules[name+'.services.humanservice'].HumanService
    base=human.create_human()
    rig=human.add_builtin_rig(base,d['rig'])
    if rigify:
        service=sys.modules[name+'.services.rigservice'].RigService
        rig=service.generate_rigify_rig(rig,meta_rig_action='hide')
    valid(any(m.type=='ARMATURE' and m.object==rig for m in base.modifiers),'MPFB binding')
    rig.parent=root
    root['actor']=json.dumps(dict(mpfb=version,entry=sha(folder/'__init__.py'),rig=d['rig'],
                                  bones=len(rig.data.bones),vertices=len(base.data.vertices)))
    # Preserve MPFB's helper topology and non-destructive mask.
    base['studio_body']=True
    base.data.materials.clear()
    base.data.materials.append(black)
    base.data.materials.append(ivory)
    for f in base.data.polygons:
        f.material_index=int(f.center.z>1.43)
        f.use_smooth=True

    def bind(obj,bone):
        valid(bone in rig.data.bones,'missing attachment '+bone)
        obj.parent=rig
        obj.vertex_groups.new(name=bone).add(range(len(obj.data.vertices)),1,'REPLACE')
        obj.modifiers.new('Skin','ARMATURE').object=rig
        return obj

    def shell(label,bone,mat,stations,x=0):
        sections=[[(x+rx*math.cos(t*math.tau/32),y+ry*math.sin(t*math.tau/32),z)
                   for t in range(32)] for z,rx,ry,y in stations]
        return bind(loft(label,None,(0,0,0),sections,mat,.004,True),bone)

    def dome(label,bone,mat,center,radii):
        obj=primitive(label,bmesh.ops.create_uvsphere,u_segments=32,v_segments=16,radius=1)
        finish(obj,label,None,(0,0,0),mat)
        for v in obj.data.vertices:
            v.co=Vector([c+r*t for c,r,t in zip(center,radii,v.co)])
        for f in obj.data.polygons:
            f.use_smooth=True
        return bind(obj,bone)

    hips,torso,head=('DEF-spine','DEF-spine.003','DEF-spine.006') if rigify else ('pelvis','spine_03','head')
    if 'figure' in d:
        # Work on the actual MPFB topology. Preserve the full skin weights and
        # mask, separating cloth from skin by rest-space anatomical landmarks.
        f=d['figure']
        skin=material('Complexion',f.get('skin','ab6847'),0,.54)
        hair=material('Hair',f.get('hair','2c1822'),0,.54)
        wool=material('Wool',f.get('coat','1b565c'),0,.68)
        cloth=material('Twill',f.get('trousers','202837'),0,.72)
        scarf=material('Scarf',f.get('scarf','bf3523'),0,.56)
        sclera=material('Sclera','c6bcb0',0,.38)
        iris=material('Iris','3e3128',0,.24)
        pupil=material('Pupil','151417',0,.24)
        base.data.materials.clear()
        for mat in (cloth,wool,skin):
            base.data.materials.append(mat)
        for face in base.data.polygons:
            x,y,z=face.center
            # Use a plane across the forearm, rather than a global X cutoff,
            # to keep thumb and palm on the same side of the cuff.
            hand=abs(x)>.348 and (abs(x)-.42)*.51-(y+.14)*.68-(z-1.05)*.52>0
            face.material_index=(2 if (z>1.395 and abs(x)<.09) or hand else
                                 1 if z>.97 else 0)

        # Suppress the shirt under the rigidly attached front panel. Keep
        # the source vertices, weights and helper mask intact for editing.
        hidden=base.vertex_groups.new(name='Inside jacket')
        hidden.add([v.index for v in base.data.vertices if
                    abs(v.co.x)<.126 and .943<v.co.z<1.209],1,'REPLACE')
        lining=base.modifiers.new('Jacket lining','MASK')
        lining.vertex_group=hidden.name
        lining.invert_vertex_group=True

        def strand(label,bone,mat,path,radii):
            # Vary the cross section along a transported frame. Hair tips,
            # seams and brows can taper without introducing zero-area faces.
            valid(len(path)==len(radii),'strand radii')
            rings=cable(path,1,12)
            for ring,point,radius in zip(rings,path,radii):
                c=Vector(point)
                for j,v in enumerate(ring):
                    ring[j]=c+(v-c)*radius
            return bind(loft(label,None,(0,0,0),rings,mat,0,True),bone)

        # Shape the coat around the waist, not around the world origin.
        hem=f.get('hem',.74)
        if 'hem' in f:
            shell('Skirt panels',hips,wool,[(hem,.257,.222,-.025),(.88,.21,.142,0),(.995,.149,.116,0)])
        shell('Waist belt',hips,black,[(.929,.186,.151,0),(.989,.174,.15,0),(1.011,.158,.137,0)])
        shell('Jacket',torso,wool,[(.966,.147,.126,0),(1.075,.152,.125,-.004),(1.158,.173,.151,-.009),(1.192,.183,.162,-.011),
              (1.223,.19,.166,-.015),(1.255,.19,.162,-.014),(1.31,.183,.138,-.012),(1.38,.079,.079,-.012)])
        shell('Neckerchief',torso,scarf,[(1.297,.121,.123,-.018),(1.342,.14,.132,-.017),
              (1.398,.087,.093,-.017),(1.417,.08,.082,-.024)])
        dome('Knot',torso,scarf,(-.098,-.081,1.34),(.047,.041,.034))
        wind=f.get('wind',0)
        if wind:
            # A thin ribbon with changing windward edge and a second echo.
            for length,drop in ((1,0),(.71,.06)):
                rings=[]
                for i in range(49):
                    u=i/48
                    t=math.tau*u
                    center=Vector((wind*length*u,.038+.32*u+.026*math.sin(t),
                                   1.356+.04*math.sin(1.54*t)-(.055+drop)*u))
                    roll=.83*math.sin(1.3*t)
                    width=(.041-.021*u+.009*math.sin(1.9*t))*(1-.65*u**8)
                    v=Vector((0,math.sin(roll),math.cos(roll)))*width
                    w=Vector((0,-math.cos(roll),math.sin(roll)))*math.copysign(.005,wind)
                    rings.append([center+v*math.cos(a)+w*math.sin(a)
                                  for a in (j*math.tau/12 for j in range(12))])
                bind(loft('Streamer',None,(0,0,0),rings,scarf,0,True),torso)
        for z,y in [(1.055,-.123),(1.123,-.143),(1.193,-.169),(1.258,-.17)]:
            dome('Frog',torso,brass,(-.048,y,z),(.009,.009,.009))
        strand('Placket',torso,paint,[(-.024,-.122,.983),(-.024,-.128,1.075),(-.024,-.158,1.158),
               (-.024,-.173,1.192),(-.024,-.181,1.223),(-.024,-.176,1.255),(-.024,-.149,1.305)],[.004]*7)
        dome('Belt clasp',hips,brass,(-.034,-.147,.969),(.031,.012,.022))
        # Skull cap tilts up over the brow and follows the occiput behind.
        rings=[]
        for z,rx,ry,slope in [(1.516,.086,.109,.068),(1.582,.093,.121,.023),
                              (1.648,.076,.094,.008),(1.674,.047,.061,0),(1.684,.015,.021,0)]:
            rings.append([(rx*math.cos(t),-.045+ry*math.sin(t),z-slope*math.sin(t))
                          for t in (math.tau*i/40 for i in range(40))])
        bind(loft('Hairline',None,(0,0,0),rings,hair,0,True),head)
        dome('Chignon',head,hair,(-.018,.053,1.658),(.068,.066,.066))
        for side in (-1,1):
            suffix='.L' if side==1 else '.R'
            foot='DEF-foot'+suffix if rigify else ('foot_l' if side==1 else 'foot_r')
            shin='DEF-shin'+suffix if rigify else ('calf_l' if side==1 else 'calf_r')
            arm='DEF-forearm'+suffix+'.001' if rigify else ('lowerarm_l' if side==1 else 'lowerarm_r')
            start=Vector((side*.331,-.020,1.14))
            axis=Vector((side*.453,-.183,1.016))-start
            for label,mat,a,b,r in [('Sleeve cuff',paint,.665,.925,.038),('Piping',brass,.86,.89,.039)]:
                rings=cable([start+t*axis for t in (a,b)],r,24)
                bind(loft(label,None,(0,0,0),rings,mat,.001,True),arm)
            shell('Ankle boot',foot,black,[(.0005,.055,.136,-.084),(.034,.057,.141,-.084),
                  (.074,.057,.117,-.071),(.119,.05,.068,-.022)],side*.181)
            shell('Spat',shin,black,[(.068,.046,.054,-.021),(.094,.054,.071,-.021),(.194,.065,.067,-.018),
                  (.238,.066,.071,-.016),(.25,.061,.066,-.016)],side*.17)
            shell('Spat binding',shin,brass,[(.228,.067,.073,-.016),(.237,.068,.073,-.016)],side*.17)
            strand('Temple',head,hair,[(side*.028,-.12,1.613),(side*.062,-.123,1.582),
                   (side*.076,-.092,1.548),(side*.072,-.102,1.505)],[.002,.019,.013,.0015])
            strand('Brow',head,hair,[(side*.014,-.15,1.566+f.get('brow',0)),
                   (side*.034,-.149,1.57),(side*.054,-.137,1.564)],[.002,.0035,.0007])
            # Place the globe behind the MPFB eyelid rims. The previous
            # attachment sat below the anatomical opening.
            center=Vector((side*.0296,-.1201,1.5517))
            dome('Eye',head,sclera,center,(.0136,.013,.0122))
            strand('Lash',head,hair,[(side*.018,-.1328,1.5519),(side*.023,-.135,1.5549),
                   (side*.029,-.1356,1.556),(side*.036,-.1339,1.5558),
                   (side*.042,-.1283,1.5525)],[.00035,.00048,.00061,.00079,.0003])
            yaw,pitch=map(math.radians,f.get('gaze',[0,0]))
            sight=Vector((math.sin(yaw)*math.cos(pitch),-math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
            eye=center+.0126*sight
            dome('Iris',head,iris,eye,(.0051,.001,.0052))
            dome('Pupil',head,pupil,eye+.0008*sight,(.0026,.00055,.0027))
            dome('Glint',head,ivory,eye+.00132*sight+Vector((-.0013,0,.0016)),(.00073,)*3)
    else:
        shell('Coat',hips,paint,[(.688,.24,.159,0),(.725,.245,.164,0),(.88,.203,.14,0),(.991,.16,.133,0)])
        shell('Sash',hips,brass,[(.916,.198,.158,0),(.988,.18,.157,0)])
        shell('Plastron',torso,paint,[(.958,.156,.139,0),(1.1,.169,.141,-.015),
              (1.227,.205,.163,-.026),(1.322,.205,.149,-.02),(1.39,.101,.112,-.02)])
        shell('Welt',hips,brass,[(.693,.245,.165,0),(.708,.246,.166,0)])
        dome('Buckle',hips,black,(0,-.156,.953),(.061,.013,.051))
        dome('Seal',hips,brass,(0,-.163,.953),(.046,.013,.038))
        for z in (1.04,1.093):
            dome('Stud',torso,brass,(0,-.152,z),(.014,.018,.014))
        shell('Gorget',torso,brass,[(1.37,.123,.132,-.02),(1.41,.106,.114,-.02)])
        dome('Clasp',torso,brass,(0,-.184,1.24),(.062,.019,.063))
        dome('Lens',torso,light,(0,-.199,1.24),(.04,.01,.04))
        dome('Crest',head,paint,(0,.025,1.66),(.064,.073,.114))
        dome('Cowl',head,black,(0,-.025,1.588),(.113,.118,.117))
        shell('Coronet',head,brass,[(1.576,.118,.129,-.025),(1.603,.117,.127,-.025)])
        for side in (-1,1):
            suffix='.L' if side==1 else '.R'
            arm='DEF-upper_arm'+suffix if rigify else ('upperarm_l' if side==1 else 'upperarm_r')
            shin='DEF-shin'+suffix if rigify else ('calf_l' if side==1 else 'calf_r')
            foot='DEF-foot'+suffix if rigify else ('foot_l' if side==1 else 'foot_r')
            dome('Boot',foot,black,(side*.18,-.083,.061),(.071,.157,.062))
            dome('Knee',shin,brass,(side*.142,-.094,.474),(.056,.035,.072))
            shell('Greave',shin,paint,[(.091,.062,.073,-.025),(.306,.086,.092,-.012),
                  (.392,.075,.084,-.012)],side*.164)
            shell('Trim',shin,brass,[(.375,.08,.089,-.012),(.401,.078,.086,-.012)],side*.164)
            dome('Mantle',arm,ivory,(side*.197,0,1.31),(.117,.135,.09))
            dome('Border',arm,brass,(side*.197,0,1.293),(.12,.14,.055))
            dome('Eye',head,black,(side*.03,-.137,1.55),(.017,.012,.011))
            dome('Iris',head,light,(side*.03,-.148,1.55),(.005,.005,.006))
            dome('Receiver',head,brass,(side*.098,-.036,1.534),(.022,.043,.052))
    if 'figure' in d or d.get('expressions'):
        # MPFB already has an oral surface reaching behind the lips. Colour
        # the interior by edge flow, not a rectangular patch on the chin.
        rings=lip_loops(base.data)
        offset=len(base.data.materials)
        base.data.materials.append(material('Vermilion','884039',0,.5))
        base.data.materials.append(material('Oral lining','451921',0,.73))
        for face in base.data.polygons:
            if all(i in rings for i in face.vertices):
                depth=min(rings[i][0] for i in face.vertices)
                if depth>=1:
                    face.material_index=offset+int(depth>=6)
        enamel=material('Dental enamel','eee5ce',0,.48)
        gum=material('Tongue','b8585c',0,.5)
        for upper in (True,False):
            for sign in (-1,1):
                for t,(x,rx) in enumerate(((.0037,.00386),(.0105,.00322),(.0162,.00279))):
                    z=1.4878 if upper else 1.4755
                    tooth=dome('Upper tooth' if upper else 'Lower tooth',head,enamel,
                               (sign*x,-.1401+.00125*t*t,z), (rx,.0021,.005))
                    for v in tooth.data.vertices:
                        # Squared incisors with softened incisal corners.
                        u=(v.co.x-sign*x)/rx
                        v.co.x=sign*x+rx*math.copysign(abs(u)**.54,u)
        dome('Tongue',head,gum,(0,-.1248,1.472),(.016,.013,.0067))
    if d.get('expressions'):
        game_topology(rig)
        expression_tracks(base,d['expressions'],lips=rings)
        for part in rig.children:
            role=part.name.split('.')[0]
            if role in ('Lash','Eye','Iris','Pupil','Glint','Brow','Lower tooth','Tongue'):
                expression_tracks(part,d['expressions'],role)
    if 'retarget' in d:
        transfer=globals().get('retarget_body')
        if transfer is None:
            from art_retarget import retarget_body as transfer
        result=transfer(rig,d['retarget'],job/'motion.glb',progress)
        root['actor']=json.dumps(dict(json.loads(root['actor']),retarget=result))
    for name,rows in d.get('offsets',{}).items():
        valid(name in rig.pose.bones,'unknown bone '+name)
        bone=rig.pose.bones[name]
        for frame,*offset in rows:
            bone.location=offset
            bone.keyframe_insert('location',frame=frame)
    for name,rows in d.get('bones',{}).items():
        valid(name in rig.pose.bones,'unknown bone '+name)
        bone=rig.pose.bones[name]
        bone.rotation_mode='XYZ'
        for frame,*angles in rows:
            bone.rotation_euler=tuple(map(math.radians,angles))
            bone.keyframe_insert('rotation_euler',frame=frame)
    for name,rows in d.get('targets',{}).items():
        control=rig.pose.bones[name]
        for frame,*target in rows:
            # Rigify's default IK parents are in assembly space. Use the
            # rest basis, preserving any independently keyed wrist rotation.
            control.location=Vector(target)-control.bone.head_local
            if control.bone.use_local_location:
                control.location=control.bone.matrix_local.to_3x3().inverted() @ control.location
            control.keyframe_insert('location',frame=frame)
    for side,rows in d.get('point',{}).items():
        from mathutils import Quaternion
        wrist=rig.pose.bones['hand_ik.'+side]
        wrist.rotation_mode='QUATERNION'
        rest=wrist.bone.matrix_local.to_quaternion()
        previous=None
        for frame,x,y,z,roll in rows:
            direction=Vector((x,y,z)).normalized()
            swing=(rest @ Vector((0,1,0))).rotation_difference(direction)
            q=rest.inverted() @ Quaternion(direction,math.radians(roll)) @ swing @ rest
            if previous and previous.dot(q)<0:
                q.negate()
            previous=q
            wrist.rotation_quaternion=q
            wrist.keyframe_insert('rotation_quaternion',frame=frame)
    for side,rows in d.get('curl',{}).items():
        for frame,*degrees in rows:
            for finger,angle in zip(('thumb','f_index','f_middle','f_ring','f_pinky'),degrees):
                for joint,weight in enumerate((.36,.42,.22),1):
                    bone=rig.pose.bones[f'{finger}.{joint:02d}.{side}']
                    bone.rotation_mode='XYZ'
                    bone.rotation_euler=(math.radians(angle*weight),0,0)
                    bone.keyframe_insert('rotation_euler',frame=frame)
    if d.get('targets'):
        # Record what Rigify actually produced, including stretch. These are
        # measurements, not a pose score or a guarantee of physical balance.
        scene=bpy.context.scene
        requests={}
        for control,rows in d['targets'].items():
            for frame,*xyz in rows:
                requests.setdefault(frame,{})[control]=Vector(xyz)
        readings=[]
        for frame,targets in sorted(requests.items()):
            scene.frame_set(frame)
            error={}
            for control,target in targets.items():
                bone='DEF-'+control.replace('_ik','') if control!='torso' else control
                error[control]=(rig.pose.bones[bone].head-target).length
            lengths={}
            for limb in ('upper_arm','forearm','thigh','shin'):
                for side in ('L','R'):
                    key=limb+'.'+side
                    segments=[rig.pose.bones['DEF-'+key+suffix] for suffix in ('','.001')]
                    lengths[key]=sum(b.length for b in segments)/sum(b.bone.length for b in segments)
            readings.append(dict(frame=frame,errorMetres=error,lengthRatio=lengths))
        scene.frame_set(1)
        root['actor']=json.dumps(dict(json.loads(root['actor']),ik=readings))
    return [root,rig,base]+[o for o in rig.children if o!=base and o.type=='MESH']


def build(p,job=None,progress=None):
    global steel,paint,black,brass,ivory,light
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    count=frame_count(p)
    scene.frame_end=count
    valid(scene.frame_end==count,'sequence exceeds Blender timeline')
    duration=p['seconds'] or (5 if p['assembly'] in ('gantry','pilot','quay','character') else 1)
    fps=p.get('fps',count/duration)
    scene.render.fps=max(1,round(fps))
    scene.render.fps_base=scene.render.fps/fps
    valid(math.isclose(scene.render.fps/scene.render.fps_base,fps,rel_tol=1e-6),'unsupported frame rate')
    steel = material('Gunmetal','526378',.83,.29)
    black = material('Gaskets','141d2a',.32,.42)
    brass = material('Anodized','ee8530',.62,.26)
    paint = material('Enamel',FINISHES.get(p['finish'],p['finish']),.4,.25)
    ivory = material('Ceramic','ede5cd',.15,.32)
    light = material('Signal','6bfff3',.05,.17)
    root = pivot('Assembly',None,(0,0,0))
    design=p.get('design',{})
    members=None
    if p['assembly']=='character':
        members=character(root,design,job,progress)
    elif p['assembly']=='compose':
        objects=construct(root,design)
        if design.get('clearance'):
            root['contacts']=json.dumps(contacts(scene,design['clearance'],objects))
    elif p['assembly'] in ('gantry','quay'):
        gantry(root,p['lengths'],design,p['seconds'] or 5)
        if p['assembly']=='quay':
            quay(root,design)
    elif p['assembly']=='alloy':
        alloy(root,design)
    elif p['assembly']=='pilot':
        pilot(root,design)
    elif p['assembly']=='sentinel':
        sentinel(root,p['lengths'])
    elif p['assembly'] == 'joint':
        bearing(root,.68)
        casing(root,2.1,.45,paint)
    else:
        for z,r,d,m in [(.1,1,.2,black),(.25,.94,.14,steel),(.36,.79,.12,brass),(.53,.75,.22,paint)]:
            disc(root,(0,0,z),r,d,m,True)
        for i in range(12):
            t=i*math.pi/6
            disc(root,(.87*math.sin(t),.87*math.cos(t),.33),.038,.045,black,True,6)
        stand = box('Yoke',root,(0,0,.88),(.84,.63,.94),ivory,.11)
        cutter = disc(root,(0,0,.87),.145,1,black)
        cutter.hide_render=True
        cutter.display_type='WIRE'
        cut = stand.modifiers.new('Bearing clearance','BOOLEAN')
        cut.operation, cut.object = 'DIFFERENCE',cutter
        arm(pivot('Turret',root,(0,0,1.34)),p['lengths'])
    group=bpy.data.collections.new('Mechanism')
    bpy.context.scene.collection.children.link(group)
    for obj in (members or list(bpy.context.scene.objects)):
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        group.objects.link(obj)
    bpy.context.scene.frame_set(1)
    return root


def inspect():
    bad=[]
    meshes=0
    members=bpy.data.collections['Mechanism'].objects
    for o in members:
        if o.type!='MESH' or o.hide_render:
            continue
        meshes+=1
        if o.get('studio_body'):
            if not o.data.materials or not o.data.vertices or not any(m.type=='MASK' for m in o.modifiers):
                bad.append(o.name)
            continue
        bm=bmesh.new()
        bm.from_mesh(o.data)
        if (not o.data.materials or any(not e.is_manifold for e in bm.edges)
                or bm.calc_volume(signed=True)<=0):
            bad.append(o.name)
        bm.free()
    return dict(meshes=meshes,issues=bad,objects=len(members))


def camera_setup(scene,center,extent,assembly,lights=None):
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.color=(.14,.18,.25)
    if lights is None:
        lights=[(-4,-4,6,1250,4,1,.84,.7),(4,-2,2,800,4,.62,.83,1),(0,3,5,1800,4,.7,.9,1)]
    for x,y,z,power,size,*tint in lights:
        offset=Vector((x,y,z))
        bpy.ops.object.light_add(type='AREA',location=center+offset)
        l=bpy.context.object
        l.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
        l.data.energy,l.data.size,l.data.color=power,size,tint
    bpy.ops.object.camera_add()
    scene.camera=bpy.context.object
    scene.camera.data.type='ORTHO'
    scene.camera.data.ortho_scale=extent
    box('Stage',None,(0,0,-.9 if assembly=='joint' else -.15),(200,200,.3),
        material('Midnight','243345',.05,.55),0)


def setup_render(p, scene):
    eevee='BLENDER_EEVEE_NEXT' if bpy.app.version < (5,0,0) else 'BLENDER_EEVEE'
    scene.render.engine = eevee if p['engine']=='eevee' else 'CYCLES'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=p['width']
    scene.render.resolution_y=p.get('height',round(p['width']*.75))
    scene.render.image_settings.file_format='PNG'
    valid((scene.render.resolution_x,scene.render.resolution_y)==
          (p['width'],p.get('height',round(p['width']*.75))),'Blender resolution')
    scene.cycles.samples=p['samples']
    import _cycles
    scene.cycles.use_denoising=getattr(_cycles,'with_openimagedenoise',True)
    if p['engine']=='eevee':
        return dict(mode='eevee')
    scene.cycles.device='CPU'
    strict=p['engine']=='oneapi'
    if strict or p.get('design',{}).get('compute')=='oneapi':
        # Preferences are scoped to this isolated worker. Never save them.
        prefs=bpy.context.preferences.addons['cycles'].preferences
        try:
            prefs.compute_device_type='ONEAPI'
            prefs.refresh_devices()
            devices=[d for d in prefs.devices if d.type=='ONEAPI']
        except (TypeError,ValueError,RuntimeError):
            devices=[]
        if not devices:
            valid(not strict,'no oneAPI device')
            return dict(mode='cpu',fallback='oneAPI unavailable')
        for d in prefs.devices:
            d.use=d.type=='ONEAPI'
        scene.cycles.device='GPU'
        return dict(mode='oneapi',devices=[d.name for d in devices])
    return dict(mode='cpu')


# Travel in millimetres at full weight. Positive spread pulls the corners
# apart. Project the lips forwards independently of mandibular rotation.
#                  jaw drop, spread, protrusion, upper lift, lower tuck
ARTICULATION={
    'MouthClosed':(-1.05,0,.4,-.78,0),
    'MouthOpen':(14,.3,0,1.35,0),
    'MouthWide':(4,5.8,-.5,2.1,0),
    'MouthRound':(11,-7,5.5,.4,0),
    'MouthPucker':(2.2,-8.6,8,-.3,0),
    'LipBite':(1.2,1.5,0,2,3.3),
    'TongueUp':(7,1,0,1.5,0),
    'JawOpen':(13,0,0,.4,0),
}
GAZE={'LookLeft':(1,0),'LookRight':(-1,0),'LookUp':(0,1),'LookDown':(0,-1)}
BLINK={'Blink','BlinkLeft','BlinkRight'}
FACE_TRACKS=ARTICULATION.keys()|GAZE.keys()|BLINK|{'Smile','BrowRaise'}


def lip_loops(mesh):
    """Follow opposite quad edges on the reviewed HM08 layout from the
    lower midline around the commissures and back across the upper lip."""
    neighbors={}
    opposite={}
    for poly in mesh.polygons:
        vertices=list(poly.vertices)
        for i,b in enumerate(vertices):
            a=vertices[i-1]
            neighbors.setdefault(b,set()).add(a)
            opposite.setdefault((a,b),set()).update(vertices)
            opposite.setdefault((b,a),set()).update(vertices)
    lips={}
    # Sources are paired HM08 landmark indices, not contiguous face ranges.
    for depth,(a,b) in enumerate(((492,7241),(496,7245),(495,7244),(513,7260),
                                  (494,7243),(493,7242),(523,7264),(540,7279),
                                  (557,7294),(574,7309),(591,7324))):
        loop=[a]
        while b not in loop:
            loop.append(b)
            onward=neighbors[b]-opposite[(a,b)]
            valid(len(onward)==1,'MPFB mouth edge flow')
            a,b=b,onward.pop()
        valid(len(loop)==38 and b==loop[0],'MPFB mouth topology')
        for step,index in enumerate(loop):
            # Fade towards either corner. Sign separates upper and lower
            # even where the two surfaces approach within a fraction of a mm.
            lips[index]=(depth,math.cos(math.tau*step/len(loop)))
    return lips


def face_delta(name,point,role,lip):
    x,y,z=point*1000
    side=1 if x>0 else -1
    def field(cx,cz,rx,rz):
        return math.exp(-((abs(x)-cx)/rx)**2-((z-cz)/rz)**2)*min(1,max(0,(-y-70)/45))
    eye_zone=role in ('Eye','Iris','Pupil','Glint')
    if name in BLINK:
        if (name=='BlinkLeft' and x<0) or (name=='BlinkRight' and x>0):
            return
        if eye_zone:
            return (0,4,0)
        # Upper lid travels farther than lower. Roll the edge over the globe.
        w=field(29,1552,13,11)
        if role=='Lash':
            return (0,-.35*w,-6.2*w)
        if role=='Body' and 1540<z<1568 and 12<abs(x)<47:
            lift=-min(6.9,(z-1549.1)) if z>1551 else min(1.9,1549.7-z)
            return (0,-1.6*w,lift*min(1,1.4*w))
    elif name in GAZE:
        dx,dz=GAZE[name]
        if role in ('Iris','Pupil','Glint'):
            return (4.3*dx,.55 if dx else .19,2.4*dz)
        if role in ('Body','Lash'):
            w=field(29,1554,14,8)
            return (.24*dx*w,0,1.15*dz*w)
    elif name=='BrowRaise' and role in ('Body','Brow'):
        return (0,0,6.4*field(27,1568,40,12))
    elif name=='Smile' and role=='Body':
        w=field(23,1486,17,19)
        return (side*4.2*min(1,abs(x)/10)*w,1.9*w,5.5*w+1.4*field(36,1520,18,19))
    elif name in ARTICULATION:
        drop,spread,project,lift,tuck=ARTICULATION[name]
        if role=='Lower tooth':
            return (0,drop*.17,-drop*.95)
        if role=='Tongue':
            if name=='TongueUp':
                return (0,-3.9,6.7)
            return (0,drop*.08,-drop*.43)
        if role!='Body' or z>1518 or abs(x)>75:
            return
        if lip:
            depth,arc=lip
            lower=max(0,arc)**1.5
            upper=max(0,-arc)
            contact=.25+.75*abs(arc)
            width=1-.45*max(0,depth-6)/4
            return (spread*x/22*width,contact*(-project*width+tuck*lower+drop*.14*lower),
                    -drop*(.12+.88*lower)+upper*lift+.12*drop*upper+tuck*lower*.18)
        # Spread stress into the cheeks and carry the chin with the jaw.
        chin=field(0,1456,46,39)*max(0,min(1,(1487-z)/15))
        around=field(0,1486,29,14)
        return (spread*x/22*around,drop*.18*chin-project*around,-drop*chin+lift*around*.4)


def expression_tracks(obj,tracks,role='Body',lips=None):
    """Key relative deltas from the actual neutral MPFB mix, independent
    of the helper masks and the shape keys which set body proportions."""
    if not tracks:
        return
    if not obj.data.shape_keys:
        obj.shape_key_add(name='Basis')
    if role=='Body':
        neutral=obj.shape_key_add(name='Neutral sample',from_mix=True)
        points=[(i,v.co.copy()) for i,v in enumerate(neutral.data) if
                v.co.y<-.065 and 1.411<v.co.z<1.615 and abs(v.co.x)<.095]
        obj.shape_key_remove(neutral)
    else:
        points=[(v.index,v.co.copy()) for v in obj.data.vertices]
    lips=lips or {}
    for name,rows in tracks.items():
        offsets=[]
        for i,point in points:
            delta=face_delta(name,point,role,lips.get(i))
            if delta and any(delta):
                offsets.append((i,delta))
        if not offsets:
            continue
        key=obj.shape_key_add(name=name,from_mix=False)
        for i,delta in offsets:
            key.data[i].co+=Vector(delta)*.001
        key_expression(key,rows,name)


def key_expression(key,rows,name):
    # Speech poses crossfade as a partition of unity. Ease each track
    # independently and the combined jaw can overshoot between cue samples.
    settings=bpy.context.preferences.edit
    previous=settings.keyframe_new_interpolation_type
    try:
        if name in ARTICULATION:
            settings.keyframe_new_interpolation_type='LINEAR'
        for frame,value in rows:
            key.value=value
            key.keyframe_insert('value',frame=frame)
    finally:
        settings.keyframe_new_interpolation_type=previous


def game_topology(rig):
    """Check the MPFB game chains, excluding controls from other rig types."""
    paths=['Root pelvis spine_01 spine_02 spine_03 neck_01 head']
    for side in 'lr':
        paths.extend(chain.replace('@',side) for chain in (
            'spine_03 clavicle_@ upperarm_@ lowerarm_@ hand_@',
            'pelvis thigh_@ calf_@ foot_@ ball_@',
            *(f'hand_@ {finger}_01_@ {finger}_02_@ {finger}_03_@'
              for finger in ('thumb','index','middle','ring','pinky'))))
    parents={bone.name:bone.parent.name if bone.parent else None for bone in rig.data.bones}
    for path in paths:
        chain=path.split()
        for a,b in zip(chain,chain[1:]):
            valid(parents.get(b)==a,'game rig chain '+a+' to '+b)
    return parents


def export_expressions(scene,path,options,report,tracks):
    """Evaluate the neutral, masked MPFB mesh once on a disposable copy."""
    original=next(o for o in bpy.data.collections['Mechanism'].objects if o.get('studio_body'))
    parents=game_topology(original.parent)
    temp=original.copy()
    source=original.data.copy()
    temp.data=source
    scene.collection.objects.link(temp)
    original.select_set(False)
    containers=list(original.users_collection)
    suspended=[]
    clean=None
    frame=scene.frame_current
    try:
        # An explicit source index follows each surviving point through
        # MPFB's helper mask and any clothing mask. Never sample posed skin.
        index=source.attributes.new('studio_index','INT','POINT')
        index.data.foreach_set('value',list(range(len(source.vertices))))
        source.shape_keys.animation_data_clear()
        for name in tracks:
            source.shape_keys.key_blocks[name].value=0
        for mod in temp.modifiers:
            mod.show_viewport=mod.type=='MASK' and mod.show_render
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        clean=bpy.data.meshes.new_from_object(temp.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        mapping=clean.attributes[index.name]
        ids=[v.value for v in mapping.data]
        valid(0<len(ids)<len(source.vertices) and len(set(ids))==len(ids),'masked character topology')
        clean.attributes.remove(mapping)
        # Retire the evaluated mask carrier. The export object must never
        # inherit dependency graph caches for a different vertex count.
        bpy.data.objects.remove(temp,do_unlink=True)
        temp=bpy.data.objects.new('GameBody',clean)
        scene.collection.objects.link(temp)
        temp.parent=original.parent
        temp.matrix_local=original.matrix_local.copy()
        temp.modifiers.new('Game skin','ARMATURE').object=original.parent
        valid(len(temp.vertex_groups)==len(original.vertex_groups),'game body weights')
        valid(not clean.shape_keys,'expected evaluated basis')
        neutral=temp.shape_key_add(name='Basis')
        for name,rows in tracks.items():
            key=temp.shape_key_add(name=name,from_mix=False)
            src=source.shape_keys.key_blocks[name]
            basis=source.shape_keys.reference_key
            for i,j in enumerate(ids):
                key.data[i].co=neutral.data[i].co+(src.data[j].co-basis.data[j].co)
            key_expression(key,rows,name)
        # Hidden objects still participate in the depsgraph. Detach the
        # animated, masked master entirely while glTF samples frame_set.
        for collection in containers:
            collection.objects.unlink(original)
        # GLB reads rest geometry, skin weights, armature transforms and
        # shape curves. Avoid concurrently evaluating a second deformed
        # preview of every mesh while the exporter samples the timeline.
        for obj in scene.objects:
            if obj.type=='MESH':
                for mod in obj.modifiers:
                    if mod.show_viewport:
                        suspended.append(mod)
                        mod.show_viewport=False
        bpy.context.view_layer.update()
        temp.select_set(True)
        scene.frame_set(scene.frame_start)
        export_glb(scene,path,dict(options,export_apply=False,export_morph=True),report)
        report['actor']['gameMorphs']=check_game_glb(glb_document(path),tracks,parents,len(ids))
    finally:
        for mod in suspended:
            mod.show_viewport=True
        bpy.data.objects.remove(temp,do_unlink=True)
        for mesh in (source,clean):
            if mesh is not None and mesh.users==0:
                bpy.data.meshes.remove(mesh)
        for collection in containers:
            if original.name not in collection.objects:
                collection.objects.link(original)
        bpy.context.view_layer.update()
        original.select_set(True)
        scene.frame_set(frame)


def check_game_glb(doc,tracks,parents,vertices):
    nodes=doc['nodes']
    family={child:i for i,node in enumerate(nodes) for child in node.get('children',())}
    targets=set()
    body=None
    displacements=set()
    weighted=set()
    for animation in doc.get('animations',[]):
        for channel in animation['channels']:
            if channel['target']['path']=='weights':
                weighted.add(channel['target']['node'])
    for i,node in enumerate(nodes):
        if 'mesh' not in node:
            continue
        mesh=doc['meshes'][node['mesh']]
        names=mesh.get('extras',{}).get('targetNames',[])
        if not names:
            valid(not any(p.get('targets') for p in mesh['primitives']),'unnamed character targets')
            continue
        valid(len(set(names))==len(names) and set(names)<=tracks.keys() and 'skin' in node,'unexpected character targets')
        targets.update(names)
        for prim in mesh['primitives']:
            attrs=prim['attributes']
            valid('JOINTS_0' in attrs and 'WEIGHTS_0' in attrs and len(prim['targets'])==len(names),'skinned morph')
            for name,target in zip(names,prim['targets']):
                positions=doc['accessors'][target['POSITION']]
                valid(positions['count']==doc['accessors'][attrs['POSITION']]['count'],'morph vertex count')
                if node['name']=='GameBody' and any(positions['min']+positions['max']):
                    displacements.add(name)
        if node['name']=='GameBody' and set(names)==tracks.keys():
            body=i
    valid(body is not None and targets==tracks.keys() and displacements==targets,'missing character targets')
    moving=any(len({v for _,v in rows})>1 for rows in tracks.values())
    valid(not moving or body in weighted,'missing character animation')
    joints=doc['skins'][nodes[body]['skin']]['joints']
    joint_ids=set(joints)
    actual={nodes[i]['name']:nodes[family[i]]['name'] if family.get(i) in joint_ids else None for i in joints}
    valid(len(joints)==len(parents) and actual==parents,'game GLB joint hierarchy')
    return dict(targets=sorted(targets),joints=len(joints),bodyVertices=vertices,animated=body in weighted)


def glb_document(path):
    import struct
    with path.open('rb') as stream:
        header=stream.read(20)
        magic,version,size,length,kind=struct.unpack('<4sIII4s',header)
        valid((magic,version,size,kind)==(b'glTF',2,path.stat().st_size,b'JSON') and length<=size-20,
              'invalid binary glTF metadata')
        return json.loads(stream.read(length))


def clip_seconds(path):
    doc=glb_document(path)
    times=[doc['accessors'][s['input']] for clip in doc.get('animations',[]) for s in clip['samplers']]
    if times:
        return max(t['max'][0] for t in times)-min(t['min'][0] for t in times)
    return None


def export_glb(scene,path,options,report):
    def write():
        bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',**options)
        return clip_seconds(path)
    actual=write()
    if actual is None:
        return
    base=scene.render.fps_base
    span=scene.frame_end-scene.frame_start
    expected=span*base/scene.render.fps
    # Some bundled exporters multiply fps by fps_base, contrary to Blender.
    # Compensate only after observing that exact timing signature on our own GLB.
    if (options.get('export_animation_mode')=='SCENE' and
            not math.isclose(actual,expected,rel_tol=1e-6) and
            math.isclose(actual,span/(base*scene.render.fps),rel_tol=1e-6)):
        try:
            scene.render.fps_base=1/base
            actual=write()
            valid(actual is not None and math.isclose(actual,expected,rel_tol=1e-6),'GLB time base')
            report['glbTimebaseAdjusted']=True
        finally:
            scene.render.fps_base=base
    report['glbSeconds']=actual


def main(root):
    p=parse((root/'plan.json').read_bytes())
    start=time.monotonic()
    report=dict(job=root.name,version=1,backend=p['backend'],method='procedural-mesh',
                blender=bpy.app.version_string,engine=p['engine'],plan=sha(root/'plan.json'),views={})
    def checkpoint(phase):
        report.update(status=phase,elapsedMs=int(1000*(time.monotonic()-start)))
        record(root/'progress.json',report)
        while (root/'pause').exists() and not (root/'cancel').exists():
            time.sleep(.15)
        if (root/'cancel').exists():
            raise InterruptedError()
    checkpoint('CONSTRUCT')
    def motion_step(frame,total):
        report.update(motionFrame=frame,motionTotal=total)
        checkpoint('RETARGET')
    model=build(p,root,motion_step)
    if 'actor' in model:
        report['actor']=json.loads(model['actor'])
    if 'contacts' in model:
        report['contacts']=json.loads(model['contacts'])
    scene=bpy.context.scene
    report.update(inspect())
    valid(not report['issues'],'mesh')
    center,extent={'arm':((.8,0,2.15),8.1),'joint':((0,0,.65),4.5),
                   'gantry':((1,0,2),6.7),'quay':((1,0,2),10.4),
                   'alloy':((0,0,.61),3.7),'pilot':((0,0,.92),3),
                   'sentinel':((0,0,3.15),10.5),'compose':((0,0,1),4),'character':((0,0,.9),2.75)}[p['assembly']]
    if p['assembly']=='pilot':
        h=p.get('design',{}).get('height',1.8)
        center,extent=(0,0,h*.5),h*1.53
    design=p.get('design',{})
    if 'profile' in design:
        bottom=design['profile'][0][0]
        z,r=design['profile'][-1]
        top=z+.47*r
        center=(0,0,(bottom+top)/2)
        extent=max((top-bottom)*1.7,max(radius for _,radius in design['profile'])*3.36)
    center=Vector(design.get('center',center))
    extent=design.get('scale',extent)
    if p['assembly']=='quay':
        sunset(scene)
    else:
        camera_setup(scene,center,extent,p['assembly'],design.get('lights'))
    report['compute']=setup_render(p,scene)
    count=scene.frame_end
    report.update(fps=scene.render.fps/scene.render.fps_base,total=count if p['seconds'] else 0)
    cam=scene.camera
    for face in p['views']:
        checkpoint('RENDER')
        v=Vector(dict(hero=(4,-10,3),front=(0,-1,0),side=(1,0,0),rear=(0,1,0))[face])
        if face=='hero' and p['assembly']=='pilot':
            v=Vector((2,-9,1.75))
        if face=='hero' and p['assembly']=='alloy':
            v=Vector((2,-4,3.35))
        if p['assembly']=='quay':
            cam.data.type='PERSP' if face=='hero' else 'ORTHO'
            cam.data.ortho_scale=extent
            if face=='hero':
                v=Vector((.7,-12,1.52))
                cam.data.lens=44*10.4/extent
        if face=='hero' and 'direction' in design:
            v=Vector(design['direction'])
        cam.location=center+v.normalized()*15
        cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        if 'camera' in design:
            if face=='hero':
                cam.data.type='PERSP'
                for frame,x,y,z,tx,ty,tz,lens in design['camera']:
                    cam.location=(x,y,z)
                    cam.rotation_euler=(Vector((tx,ty,tz))-cam.location).to_track_quat('-Z','Y').to_euler()
                    cam.data.lens=lens
                    cam.keyframe_insert('location',frame=frame)
                    cam.keyframe_insert('rotation_euler',frame=frame)
                    cam.data.keyframe_insert('lens',frame=frame)
                scene.frame_set(1)
            else:
                # Preserve the animated camera only in the saved hero source.
                cam.animation_data_clear()
                cam.data.animation_data_clear()
                cam.data.type='ORTHO'
        path=root/('final.png' if face=='hero' else face+'.png')
        scene.render.filepath=str(path)
        if face=='hero':
            bpy.ops.wm.save_as_mainfile(filepath=str(root/'editable.blend'))
        t=time.monotonic()
        bpy.ops.render.render(write_still=True)
        report['views'][face]=dict(seconds=round(time.monotonic()-t,3),sha256=sha(path))
        report['preview']=path.name
    checkpoint('REOPEN')
    bpy.ops.wm.open_mainfile(filepath=str(root/'editable.blend'),use_scripts=False)
    scene=bpy.context.scene
    valid(len(bpy.data.collections['Mechanism'].objects)==report['objects'],'reopen')
    report['blend']=sha(root/'editable.blend')
    report['png']=sha(root/'final.png')
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.collections['Mechanism'].objects:
        if not o.hide_render:
            o.select_set(True)
    report['exports']={}
    for fmt in p['exports']:
        path=root/('mechanism.'+fmt)
        if fmt=='glb':
            # MPFB's helper mask is applied to the export copy. Its original
            # target vertices no longer match, so don't emit orphan weight tracks.
            options={'export_morph':False} if p['assembly']=='character' else {}
            if p['assembly'] in ('gantry','pilot','quay','alloy','compose','character','arm'):
                # One timeline across all actuators, including the return pose.
                options.update(export_animation_mode='SCENE',export_anim_scene_split_object=False,
                               export_apply=not (design.get('cage',False) or design.get('acting')),
                               export_anim_slide_to_zero=True)
                scene.frame_end=count+1
            if design.get('expressions'):
                export_expressions(scene,path,options,report,design['expressions'])
            else:
                export_glb(scene,path,options,report)
            scene.frame_end=count
        elif fmt=='obj':
            bpy.ops.wm.obj_export(filepath=str(path),export_selected_objects=True)
        else:
            bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True)
        valid(path.stat().st_size>0,'export')
        report['exports'][fmt]=sha(path)
    if p['seconds']:
        frames=root/'frames'
        frames.mkdir()
        hashes=[]
        for n in range(1,count+1):
            scene.frame_set(n)
            report['frame']=n
            checkpoint('ANIMATE')
            scene.render.filepath=str(frames/('%04d.png'%n))
            bpy.ops.render.render(write_still=True)
            hashes.append(sha(Path(scene.render.filepath)))
        report['frames']=hashes
    checkpoint('FINALIZE')
    report['status']='EXPORTED'
    record(root/'done.json',report)


if __name__=='__main__':
    folder=Path(sys.argv[-1])
    try:
        main(folder)
    except InterruptedError:
        record(folder/'done.json',dict(status='CANCELLED',job=folder.name))
    except Exception as error:
        record(folder/'done.json',dict(status='RECONCILE',job=folder.name,error=type(error).__name__))
        raise
