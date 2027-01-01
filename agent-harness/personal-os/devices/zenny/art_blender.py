"""Embedded background worker. Only the JSON vocabulary below is input."""
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


def valid(test, why):
    if not test:
        raise ValueError(why)


def parse(raw):
    def unique(pairs):
        valid(len(pairs) == len(dict(pairs)), 'duplicate')
        return dict(pairs)
    p = json.loads(raw, object_pairs_hook=unique)
    valid(set(p) == {'version','backend','assembly','lengths','finish','views','engine',
                     'width','samples','seconds','exports'}, 'schema')
    valid(type(p['version']) is int and p['version'] == 1 and p['backend']=='BLENDER_NATIVE','version')
    valid(p['assembly'] in ('arm','joint','sentinel'), 'assembly')
    valid(len(p['lengths']) == 2 and all(type(v) in (float,int) and 1.6<=v<=3.2 for v in p['lengths']), 'links')
    valid(p['finish'] in ('jade','oxide','porcelain'), 'finish')
    valid(p['engine'] in ('cycles','eevee','oneapi'), 'engine')
    for k,lo,hi in [('width',320,1920),('seconds',0,10),('samples',1,64)]:
        valid(type(p[k]) is int and lo<=p[k]<=hi,k)
    for key, allowed in [('views',{'front','side','rear','hero'}),('exports',{'glb','obj','fbx'})]:
        v = p[key]
        valid(type(v) is list and len(v)==len(set(v)) and set(v)<=allowed,key)
    valid(p['seconds'] in (0,5,8,10) and (not p['seconds'] or p['assembly']=='arm'),'animation')
    valid(p['views'] and p['views'][0]=='hero','hero first')
    return p


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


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
    bpy.ops.object.empty_add(type='PLAIN_AXES')
    return finish(bpy.context.object,name,parent,loc)


def box(name,parent,loc,dims,mat,bev=.025):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(obj,name,parent,loc,mat,bev)


def disc(parent,loc,r,d,mat,vertical=False,segments=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments,radius=r,depth=d)
    obj = finish(bpy.context.object,'Turned '+mat.name,parent,loc,mat,min(.018,d*.18))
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
            obj.keyframe_insert('rotation_euler',index=1,frame=frame)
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


def build(p):
    global steel,paint,black,brass,ivory,light
    bpy.ops.wm.read_factory_settings(use_empty=True)
    steel = material('Gunmetal','526378',.83,.29)
    black = material('Gaskets','141d2a',.32,.42)
    brass = material('Anodized','ee8530',.62,.26)
    paint = material('Enamel',{'jade':'087578','oxide':'aa3825','porcelain':'d9e1df'}[p['finish']],.4,.25)
    ivory = material('Ceramic','ede5cd',.15,.32)
    light = material('Signal','6bfff3',.05,.17)
    root = pivot('Assembly',None,(0,0,0))
    if p['assembly'] == 'sentinel':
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
    for obj in list(bpy.context.scene.objects):
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        group.objects.link(obj)
    bpy.context.scene.frame_set(1)
    return root


def inspect():
    bad=[]
    meshes=0
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.hide_render:
            continue
        meshes+=1
        bm=bmesh.new()
        bm.from_mesh(o.data)
        if (not o.data.materials or any(not e.is_manifold for e in bm.edges)
                or bm.calc_volume(signed=True)<=0):
            bad.append(o.name)
        bm.free()
    return dict(meshes=meshes,issues=bad,objects=len(bpy.context.scene.objects))


def camera_setup(scene,center,extent):
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.color=(.14,.18,.25)
    for offset,power,tint in [((-4,-4,6),1250,(1,.84,.7)),((4,-2,2),800,(.62,.83,1)),
                              ((0,3,5),1800,(.7,.9,1))]:
        bpy.ops.object.light_add(type='AREA',location=center+Vector(offset))
        l=bpy.context.object
        l.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
        l.data.energy,l.data.size,l.data.color=power,4,tint
    bpy.ops.object.camera_add()
    scene.camera=bpy.context.object
    scene.camera.data.type='ORTHO'
    scene.camera.data.ortho_scale=extent
    box('Stage',None,(0,0,-.15 if center.z>1.5 else -.9),(200,200,.3),
        material('Midnight','243345',.05,.55),0)


def setup_render(p, scene):
    scene.render.engine = 'BLENDER_EEVEE' if p['engine']=='eevee' else 'CYCLES'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=p['width']
    scene.render.resolution_y=round(p['width']*.75)
    scene.render.image_settings.file_format='PNG'
    scene.cycles.samples=p['samples']
    scene.cycles.use_denoising=True
    if p['engine']=='oneapi':
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='ONEAPI'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=='ONEAPI'
        valid(any(d.use for d in prefs.devices),'no GPU')
        scene.cycles.device='GPU'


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
    build(p)
    scene=bpy.context.scene
    report.update(inspect())
    valid(not report['issues'],'mesh')
    center,extent={'arm':((.8,0,2.15),8.1),'joint':((0,0,.65),4.5),
                   'sentinel':((0,0,3.15),10.5)}[p['assembly']]
    center=Vector(center)
    camera_setup(scene,center,extent)
    setup_render(p,scene)
    scene.frame_end=80
    scene.render.fps=round(80/max(1,p['seconds']))
    cam=scene.camera
    for face in p['views']:
        checkpoint('RENDER')
        v=Vector(dict(hero=(4,-10,3),front=(0,-1,0),side=(1,0,0),rear=(0,1,0))[face])
        cam.location=center+v.normalized()*15
        cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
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
            bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB')
        elif fmt=='obj':
            bpy.ops.wm.obj_export(filepath=str(path),export_selected_objects=True)
        else:
            bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True)
        valid(path.stat().st_size>0,'export')
        report['exports'][fmt]=sha(path)
    if p['seconds']:
        report['frames']=[]
        frames=root/'frames'
        frames.mkdir()
        for n in range(1,81):
            scene.frame_set(n)
            report['frame']=n
            checkpoint('ANIMATE')
            scene.render.filepath=str(frames/('%04d.png'%n))
            bpy.ops.render.render(write_still=True)
            report['frames'].append(sha(Path(scene.render.filepath)))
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
