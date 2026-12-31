from pathlib import Path
from math import pi, sin, cos, radians, sqrt
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
import bpy
import bmesh
import sys

root = Path(__file__).resolve().parents[1]
draft = '--draft' in sys.argv or '--body' in sys.argv
previews = root/('.tools' if draft else 'Preview')
previews.mkdir(exist_ok=True)
assets = root/'Foothill/Assets/Resources'
assets.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
colors = dict(Pearl='f5f4e9', Trim='22252c', Rubber='17191e', Inset='090b0f', Glass='25384d',
              Tint='42586d', Hatch='42586d', Glint='98acbb', Chrome='afb5b8', Gunmetal='424753', Lip='686e76',
              Brake='af1421', Stop='f34031', Turn='f18a25', Lens='fcf5cf', Plate='ebeada',
              Fog='ffd254', Seam='383938', Shade='c9d0cf', Print='193935')
paints = {}
for key, code in colors.items():
    paint = bpy.data.materials.new(key+'_'+code)
    paint.use_nodes = True
    shader = paint.node_tree.nodes.get('Principled BSDF')
    color = tuple(((component/255+.055)/1.055)**2.4 for component in bytes.fromhex(code))+(1.,)
    paint.diffuse_color = color
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = .32 if key in ('Pearl','Chrome','Glass','Tint','Hatch') else .62
    if key in ('Glass','Tint','Hatch'):
        shader.inputs['Specular IOR Level'].default_value=.26
        shader.inputs['Alpha'].default_value=.31 if key=='Glass' else .53
        shader.inputs['Roughness'].default_value=.16
    if key in ('Chrome','Gunmetal','Lip'):
        shader.inputs['Metallic'].default_value = .58
    if key in ('Lens','Fog','Stop','Turn'):
        shader.inputs['Emission Color'].default_value = color
        shader.inputs['Emission Strength'].default_value = .34
    paints[key] = paint

def add_paints(**tones):
    for key, code in tones.items():
        if key in paints:
            if colors[key] != code: raise ValueError('Duplicated paint '+key)
            continue
        if '_' in key: raise ValueError('Unity material keys cannot contain underscores')
        colors[key] = code
        paint = paints['Trim'].copy()
        paint.name = key+'_'+code
        rgb = tuple(((v/255+.055)/1.055)**2.4 for v in bytes.fromhex(code))+(1.,)
        paint.diffuse_color=rgb
        paint.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=rgb
        paints[key] = paint

def part(name, pivot=(0,0,0)):
    global vertices, faces, shades, origin, label
    vertices, faces, shades = [], [], []
    origin, label = Vector(pivot), name

def panel(points, paint):
    faces.append(tuple(range(len(vertices),len(vertices)+len(points))))
    vertices.extend(Vector(point)-origin for point in points)
    shades.append(paint)

def strip(first, second, paint, loop=False):
    for index in range(len(first) if loop else len(first)-1):
        after = (index+1)%len(first)
        panel([first[index],first[after],second[after],second[index]],paint)

def solid(first,second,paint):
    strip(first,second,paint,True)
    panel(first,paint)
    panel(second[::-1],paint)

def cabin_occlusion(mesh):
    # Keep moving assemblies independent. Bake only the short-range shadow
    # between parts of the same assembly, using split normals at hard edges.
    tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],
                              [p.vertices[:] for p in mesh.polygons])
    attribute=mesh.color_attributes.new(name='Cavity',type='FLOAT_COLOR',domain='CORNER')
    count=16
    rays=[]
    for i in range(count):
        t=(i+.5)/count
        a=i*2.39996323
        rays.append((cos(a)*sqrt(t),sin(a)*sqrt(t),sqrt(1-t)))
    cache={}
    normals=mesh.corner_normals
    for loop in mesh.loops:
        idx=loop.vertex_index
        normal=normals[loop.index].vector.copy()
        key=(idx,normal.to_tuple(4))
        if key not in cache:
            axis=normal.orthogonal().normalized()
            across=normal.cross(axis)
            base=mesh.vertices[idx].co+normal*.00038
            obscured=0
            if normal.length_squared>.5:
                for x,y,z in rays:
                    distance=tree.ray_cast(base,axis*x+across*y+normal*z,.068)[3]
                    if distance is not None:
                        obscured+=(1-distance/.068)**2
            cache[key]=1-.77*obscured/count
        value=cache[key]
        attribute.data[loop.index].color=(value,value,value,1)

def finish():
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(vertices,[],faces)
    keys=list(dict.fromkeys(shades))
    for key in keys:
        mesh.materials.append(paints[key])
    for poly,key in zip(mesh.polygons,shades):
        poly.material_index=keys.index(key)
    editable=bmesh.new()
    editable.from_mesh(mesh)
    bmesh.ops.remove_doubles(editable,verts=list(editable.verts),dist=.00006)
    bmesh.ops.dissolve_degenerate(editable,edges=list(editable.edges),dist=.000008)
    bmesh.ops.recalc_face_normals(editable,faces=list(editable.faces))
    editable.normal_update()
    for edge in editable.edges:
        if edge.is_manifold:
            edge.smooth=edge.calc_face_angle(0)<radians(29)
    for poly in editable.faces:
        poly.smooth=True
    editable.to_mesh(mesh)
    editable.free()
    mesh.validate(verbose=True)
    # Three mirrored crops of one rear camera. Keep U in driver-space so
    # objects on the right of the vehicle appear on the right of each mirror.
    if any(k in ('CabMirror','SideMirror','Hatch') for k in keys):
        uv=mesh.uv_layers.new(name='Automotive').data
        for poly in mesh.polygons:
            key=keys[poly.material_index]
            if key not in ('CabMirror','SideMirror','Hatch'): continue
            for index in poly.loop_indices:
                x,y,z=mesh.vertices[mesh.loops[index].vertex_index].co+origin
                if key=='Hatch':
                    uv[index].uv=(.5+x*.66,(y+1.965)/1.08)
                elif key=='CabMirror':
                    uv[index].uv=(.5-(x-.002)*.50/.230,.515+(z-1.186)*.365/.060)
                else:
                    s=1 if x>0 else -1
                    uv[index].uv=(.5-s*.31-(x-s*.884)*.306/.163,.456+(z-.933)*.575/.102)
    mesh.update()
    if any(k.startswith('Cab') for k in keys):
        cabin_occlusion(mesh)
    obj=bpy.data.objects.new(label,mesh)
    scene.collection.objects.link(obj)
    obj.location=origin
    return obj

def block(center,size,paint,cut=.003,rotate=(0,0,0)):
    half,depth,height=[value*.5 for value in size]
    cut=min(cut,half*.8,height*.8)
    outline=[(-half+cut,-height),(half-cut,-height),(half,-height+cut),(half,height-cut),
             (half-cut,height),(-half+cut,height),(-half,height-cut),(-half,-height+cut)]
    matrix=Euler(rotate).to_matrix()
    solid(*[[Vector(center)+matrix@Vector((across,offset,up)) for across,up in outline]
           for offset in [-depth,depth]],paint)

def line(points,radius,paint,steps=6):
    for first,last in zip(points,points[1:]):
        axis=(Vector(last)-Vector(first)).normalized()
        normal=axis.orthogonal().normalized()*radius
        tangent=axis.cross(normal)
        ring=[normal*cos(2*pi*index/steps)+tangent*sin(2*pi*index/steps) for index in range(steps)]
        solid(*[[Vector(center)+offset for offset in ring] for center in (first,last)],paint)

def badge(text,across,depth,up,size,paint):
    font=bpy.data.curves.new('Lettering','FONT')
    font.body=text
    font.size=size
    font.align_x='CENTER'
    font.align_y='CENTER'
    font.materials.append(paints[paint])
    obj=bpy.data.objects.new('Badge',font)
    scene.collection.objects.link(obj)
    obj.location=(across,depth,up)
    obj.rotation_euler=(pi/2,0,pi if depth>0 else 0)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    obj.select_set(False)

def interp(points,value):
    for (start,left),(end,right) in zip(points,points[1:]):
        if value <= end:
            return left+(right-left)*(value-start)/(end-start)
    return points[-1][1]

def build_section(module):
    path = root / 'ArtSource' / ('ae86_' + module + '.py')
    exec(compile(path.read_text(encoding='utf-8'),str(path),'exec'), globals())

build_section('body')
if '--body' not in sys.argv:
    for section in ('ends','cabin','wheels'):
        build_section(section)
if not draft:
    must_have = {'DoorL','DoorR','PopUpL','PopUpR','BumperFront','BumperRear',
                 'Spoiler','SteeringWheel','CabSpeedNeedle','CabTachNeedle'}
    must_have.update(kind+end+side for kind in ('Rim','Caliper') for end in ('Front','Rear') for side in 'LR')
    missing = must_have-set(scene.objects.keys())
    if missing: raise RuntimeError('Missing parts: '+str(missing))
    print('AE86 export:',len(scene.objects),'objects,',
          sum(len(o.data.loop_triangles) for o in scene.objects if o.type=='MESH'),'triangles')
    bpy.ops.export_scene.fbx(filepath=str(assets/'AE86.fbx'),object_types={'MESH'},bake_anim=False,
                             axis_forward='-Z',axis_up='Y',path_mode='STRIP',use_mesh_modifiers=True,colors_type='LINEAR')
bpy.ops.mesh.primitive_plane_add(size=180)
ground=bpy.context.object
ground.data.materials.append(paints['Lip'])
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.535,.62,.78,1.)
for location,energy,length in [((3,4,5),475,4),((-3,-1,4),580,3),((1,-4,3),275,2)]:
    bpy.ops.object.light_add(type='AREA',location=location)
    lamp=bpy.context.object
    lamp.data.energy=energy
    lamp.data.size=length
    lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.cycles.max_bounces=3
scene.cycles.transparent_max_bounces=10
scene.cycles.use_denoising=True
scene.render.resolution_x=1408
scene.render.resolution_y=792
scene.render.resolution_percentage=65 if '--draft' in sys.argv else 100
bpy.ops.object.camera_add()
camera=scene.camera=bpy.context.object
camera.data.lens=54
for tag,eye in [('Front',(4.75,6.15,2.25)),('Rear',(-5.45,-5.75,2.03)),('Cabin',(1.48,-.85,1.33))]:
    camera.location=eye
    camera.rotation_euler=(Vector((0,0,.63))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(previews/('AE86-'+tag+'.png'))
    if tag=='Front' and not draft:
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'ArtSource/AE86.blend'))
        if '--export-only' in sys.argv: break
    for side in 'LR':
        scene.objects['PopUp'+side].rotation_euler.x = radians(28 if tag=='Front' else 0)
    if tag=='Cabin':
        scene.objects['DoorR'].rotation_euler.z = radians(67)
        camera.rotation_euler=(Vector((.05,.14,.615))-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.lens=31
    bpy.ops.render.render(write_still=True)
