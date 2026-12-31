from pathlib import Path
import bpy, math, random, sys, json
import numpy as np
from mathutils import Vector, Euler
from math import sin, cos, pi

root = Path(__file__).resolve().parents[1]
art = root / 'Foothill/Assets/Art'
preview = root / 'Preview'
preview.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
random.seed(8)

def cutout():
    source = root/'ArtSource/Elm.png'
    if not source.exists():
        (art/'Elm.png').rename(source)
    tree = bpy.data.images.load(str(source))
    pixels = np.empty(len(tree.pixels), np.float32)
    tree.pixels.foreach_get(pixels)
    rgba = pixels.reshape(-1,4)
    red, green, blue = rgba[:,:3].T
    rgba[:,3] = np.clip(1.1 - 4 * (blue - green), 0, 1)
    red[:] = np.minimum(red, green * 1.32)
    blue[:] = np.minimum(blue, green * .85)
    tree = bpy.data.images.new('Leaf matte',width=tree.size[0],height=tree.size[1],alpha=True)
    tree.pixels.foreach_set(pixels)
    tree.filepath_raw = str(art/'Zelkova.png')
    tree.file_format = 'PNG'
    tree.save()
    bpy.data.images.remove(tree)

cutout()

def linear(code):
    return [((v/255 + .055)/1.055)**2.4 for v in bytes.fromhex(code)] + [1.]

palette = dict(Ink='343234', Steel='746f68',Plaster='eee3c9',Tile='d3bfa4',Brick='b69c82',Snow='fff6de',
               Green='428962', Amber='efb147',Red='bb4333',Blue='365270',Metal='b1aca1', Coal='26262b',
               Cement='b7ad9d',Glass='637477',Roof='565155',Leaf='657344',Curb='ded2bd', Clay='ac6643',
               Asphalt='ffffff',Window='ffffff',Drinks='ffffff',Ridge='ffffff',Zelkova='ffffff')
palette.update(Road='797876',Fence='495448',Green='448e65',Red='bc4936',Amber='e3a744',
               Denim='455262',Putty='c8bfaa',Ochre='bb8248',Ivory='fff7de',Bottle='546c54',
               Stone='999585',Rubber='484443',Notice='829e93',Tar='68635c',Dust='a09888',
               Stucco='ded6be',Frame='504c47',Shale='646563',Timber='715744',Pale='ccc6ae')
textures = {'Window':.67, 'Drinks':.86, 'Ridge':1., 'Zelkova':0., 'Asphalt':0.}
def material(key):
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    mat.diffuse_color = linear(palette[key])
    nodes = mat.node_tree.nodes
    nodes.clear()
    add, link = nodes.new, mat.node_tree.links.new
    surface = add('ShaderNodeBsdfDiffuse')
    surface.inputs[0].default_value = mat.diffuse_color
    if key in textures:
        tex = add('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(art/(key+'.png')))
        tex.location = (-600,0)
        source=tex.outputs[0]
        if key in ('Asphalt','Zelkova','Window'):
            tint=add('ShaderNodeMixRGB')
            amount,color={'Asphalt':(.46,'a49e92'),'Zelkova':(.18,'335e43'),'Window':(.32,'96a699')}[key]
            tint.inputs[0].default_value=amount
            tint.inputs[2].default_value=linear(color)
            link(source,tint.inputs[1])
            source=tint.outputs[0]
        if textures[key]:
            surface = add('ShaderNodeEmission')
            surface.inputs[1].default_value = textures[key]
        link(source,surface.inputs[0])
        if key=='Zelkova':
            mix = add('ShaderNodeMixShader')
            link(tex.outputs[1],mix.inputs[0])
            link(add('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
            link(surface.outputs[0],mix.inputs[2])
            surface = mix
    output = add('ShaderNodeOutputMaterial')
    output.location=(400,0)
    link(surface.outputs[0],output.inputs[0])
    return mat

materials={name:material(name) for name in palette}
batches={}
def group(name,origin=(0,0,0),angle=0):
    global batch
    batch = (origin,angle,[],[],[],[])
    batches[name]=batch

def face(points,mat,uv=None):
    _,_,verts,faces,colors,uvs = batch
    faces.append(list(range(len(verts),len(verts)+len(points))))
    verts.extend(points)
    colors.append(mat)
    uvs.extend(uv or [(0,0)]*len(points))

def box(x,y,z,w,d,h,mat,rot=(0,0,0)):
    points=[(i*w/2,j*d/2,k*h/2) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    transform=Euler(rot).to_matrix()
    points=[transform @ Vector(p)+Vector((x,y,z)) for p in points]
    for side in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]:
        face([points[i] for i in side],mat)

def sheet(x,y,z,w,h,key,a=0,b=1):
    face([(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],key,
         [(a,0),(b,0),(b,1),(a,1)])

def tube(points,r,mat,n=8):
    for start,end in zip(points,points[1:]):
        axis=(Vector(end)-Vector(start)).normalized()
        cross=axis.orthogonal().normalized()*r
        side=axis.cross(cross)
        rim=[cos(i*2*pi/n)*cross+sin(i*2*pi/n)*side for i in range(n)]
        for i in range(n):
            face([Vector(p)+rim[j] for p,j in [(start,i-1),(start,i),(end,i),(end,i-1)]],mat)
        face([Vector(end)+v for v in rim],mat)

def lettering(label,x,y,z,size,mat,font='msgothic.ttc'):
    curve=bpy.data.curves.new(label,'FONT')
    curve.body=label
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.font=bpy.data.fonts.load('C:/Windows/Fonts/'+font,check_existing=True)
    curve.size=size
    curve.extrude=.002
    curve.materials.append(materials[mat])
    obj=bpy.data.objects.new(label,curve)
    scene.collection.objects.link(obj)
    origin,angle=batch[:2]
    obj.location=Vector(origin)+Euler((0,0,angle)).to_matrix()@Vector((x,y,z))
    obj.rotation_euler=(pi/2,0,angle)
    return obj

group('01_Market',(-3.2,5,0),.93)
box(0,3.6,2,11.6,7.2,4,'Plaster')
box(0,3.6,4.03,11.8,7.4,.14,'Steel')
box(0,-.67,.068,11.9,1.7,.136,'Curb')
box(0,-1.5,.13,11.9,.08,.03,'Metal')
for col in range(-9,10):
    box(col*.6,-.72,.138,.009,1.48,.003,'Steel')
for side in (-5.52,5.52):
    box(side,-.14,1.68,.56,.3,3.24,'Tile')
    for line in range(1,26):
        box(side,-.296,line*.12,.56,.008,.007,'Brick')
    for offset in [-.14,0,.14]:
        box(side+offset,-.296,1.55,.008,.008,3,'Brick')
for index in range(4):
    x=-3.9+index*2.6
    sheet(x,-.047,1.55,2.6,2.84,'Window',index%2,1-index%2)
    for col in [x-1.3,x,x+1.3]:
        box(col,-.082,1.55,.052,.085,2.83,'Ink')
for z,hue,height in [(.18,'Steel',.072),(.24,'Metal',.05),(1.01,'Green',.075),(1.09,'Amber',.04),(2.39,'Ink',.091),(2.96,'Steel',.1)]:
    box(0,-.098,z,10.44,.025,height,hue)
for x in [1.18,1.42]:
    box(x,-.15,1.28,.03,.11,.55,'Steel')
box(1.3,-.14,2.38,2.65,.15,.21,'Steel')
box(1.3,-.16,.151,2.55,1,.025,'Roof')
box(0,-.29,3.5,11.8,.82,1.12,'Ink')
box(0,-.718,3.5,11.63,.076,.99,'Snow')
for z,hue,height in [(3.83,'Amber',.105),(3.53,'Green',.36),(3.2,'Red',.14)]:
    box(0,-.764,z,11.58,.016,height,hue)
for x in [-4.45,-3.04,-1.63,-.22,2.88,4.29]:
    box(x,-.78,3.5,.026,.025,1,'Metal')
box(1.33,-.79,3.5,3.06,.05,.974,'Snow')
lettering('山 麓 マ ー ト',1.33,-.83,3.604,.354,'Ink','msyhbd.ttc')
lettering('S A N R O K U    M A R T    /    2 4 h',1.33,-.83,3.27,.125,'Red')
for x in [-3,1.3,4]:
    box(x,-.43,2.926,1.66,.17,.064,'Snow')
for k,x in enumerate([-4.03,-2.96]):
    box(x,-.66,1.076,1.04,.765,1.84,['Red','Blue'][k])
    sheet(x,-1.046,1.076,1.035,1.835,'Drinks',k*.5,(k+1)*.5)
    box(x,-.69,.16,1,.71,.06,'Ink')
for x in [-2.12,4.08,4.52]:
    box(x,-.66,.58,.405,.46,.88,'Metal')
    box(x,-.66,1,.43,.48,.105,'Curb')
    box(x,-.895,.89,.29,.02,.105,'Ink')
for x in [-4.8,-2.4,0,2.4,4.8]:
    box(x,-4.18,.009,.1,4.88,.016,'Snow')
    if x<4:
        box(x+1.2,-2.03,.067,1.46,.21,.134,'Cement')
        for offset in [-.52,.52]:
            box(x+1.2+offset,-2.03,.139,.11,.1,.008,'Amber')

station_path = root / 'ArtSource/station.py'
exec(compile(station_path.read_text(encoding='utf-8'), str(station_path), 'exec'), globals())

def slope(depth):
    distance=max(0,depth-9)
    return (3.25*(cos(distance*.125)-1),.103*(distance-5*(1-math.exp(-distance/5))))

group('03_Lane')
for depth in range(-35,86):
    for start,end,surface in [(-40,4.95,'Asphalt'),(4.95,12,'Road'),(12,50,'Asphalt')]:
        corners=[(start,depth),(end,depth),(end,depth+1),(start,depth+1)]
        face([(across,along,0) for across,along in corners],surface,[(across/4,along/4) for across,along in corners])
    for pos in [5.3,11.6,8.45]:
        box(pos,depth+.5,.008,.12,1,.014,'Amber' if pos==8.45 else 'Snow')
for index in range(-18,54):
    for pos in [4.72,12.16]:
        box(pos,index,.025,.55,.984,.05,'Cement')
    if index%5==0:
        box(4.72,index,.056,.39,.62,.01,'Ink')
        for slat in range(12):
            box(4.72,index-.278+slat*.05,.066,.39,.02,.015,'Steel')
    if index>=8:
        box(4.37,index,.088,.19,.977,.177,'Curb')
    box(12.5,index,.084,.15,.989,.168,'Curb')
for side,start,end in [(3.66,9,30),(12.78,-10,8)]:
    for pos in range(start,end,2):
        tube([(side,pos,0),(side,pos,.73)],.064,'Metal')
    for depth in range(start,end):
        box(side,depth+.5,.57,.08,1,.29,'Metal')
        for height in [.48,.66]:
            box(side,depth+.5,height,.135,1,.046,'Curb')

group('07_Fence')
for post in range(5):
    tube([(-2+post*1.5,10,0),(-2+post*1.5,10,1.61)],.037,'Fence')
for height in [.16,1.58]:
    tube([(-2,10,height),(4,10,height)],.031,'Fence')
for direction in [-1,1]:
    for wire in range(78):
        start=-3.42+wire*.096
        left=max(start,-2)
        right=min(4,start+1.42)
        if right>left:
            tube([(across,10,.87+direction*(across-start-.71)) for across in [left,right]],.005,'Fence',3)

for number,(house_x,house_y,angle) in enumerate([(18,5,-1.42),(18,16,-1.43),(17.5,27,-1.56),(18,40,-1.48),(-1,24,1.12),(-1,38,1.28),(18,54,-1.52)]):
    shift,lift=slope(house_y)
    group('House_%02d'%number,(house_x+shift,house_y,lift),angle)
    box(0,0,-.36,7,6,.73,'Cement')
    box(0,0,2.75,7,6,5.5,['Stucco','Plaster','Putty','Tile'][number%4])
    for side in [-1,1]:
        for height in [1.52,4.05]:
            for sign in [-1,1]:
                box(side*1.8,3.02*sign,height,2.2,.12,1.45,'Roof')
                for offset in [-.51,.51]:
                    box(side*1.8+offset,3.09*sign,height,.96,.08,1.32,'Glass')
                box(side*1.8,3.23*sign,height+.8,2.45,.56,.12,'Steel')
                box(3.5*sign,side*1.3,height,.13,1.7,1.33,'Glass')
                box(3.63*sign,side*1.3,height+.7,.44,2,.11,'Steel')
        box(0,side*1.74,6,8,3.79,.17,'Roof',(side*-.334,0,0))
        for offset in range(-19,20):
            tube([(offset*.2,0,6.72),(offset*.2,side*3.52,5.52)],.042,'Steel',5)
        face([(side*3.49,-3,5.46),(side*3.49,3,5.46),(side*3.49,0,6.59)],'Tile')
        box(side*3.43,-3.03,2.71,.095,.096,5.42,'Steel')
    box(0,-3.23,2.69,7.41,.94,.15,'Roof')
    box(0,-4.03,.66,7.52,.22,1.32,'Cement')
    box(0,-4.03,1.35,7.59,.29,.08,'Steel')
    # Window rails, eave supports, gutters, service entrance and masonry courses.
    for side in (-1,1):
        box(3.26*side,-3.14,2.72,.09,.08,5.44,'Metal')
        box(0,3.49*side,5.46,7.99,.15,.16,'Frame')
        for z in (1.52,4.05):
            box(side*1.8,-3.14,z,.054,.05,1.38,'Frame')
            box(side*1.8,-3.14,z-.65,2.21,.07,.055,'Frame')
            box(side*1.8,-3.14,z+.32,2.21,.07,.038,'Frame')
            for dx in (-1.11,1.11):
                box(side*1.8+dx,-3.14,z,.075,.07,1.4,'Timber')
        for z in (.3,.76,1.24):
            box(side*3.26,-3.14,z,.128,.12,.04,'Steel')
    for j in range(1,6):
        box(0,-4.144,.219*j,7.5,.01,.012,'Stone')
    for x in (-3.64,-1.43,1.43,3.64):
        box(x,-4.06,.72,.25,.32,1.44,'Putty')
        box(x,-4.06,1.46,.3,.37,.07,'Steel')
    box(0,-3.145,1.13,1.16,.15,2.26,'Frame')
    box(0,-3.236,1.05,1.013,.04,2.06,'Timber')
    for x in (-.34,-.17,0,.17,.34):
        box(x,-3.266,1.5,.121,.03,1.08,'Glass')
    box(0,-3.53,.11,1.7,.8,.22,'Curb')
    box(0,-3.57,2.56,2.06,.09,.14,'Metal')

group('04_Grid')
for side in [4.11,12.95]:
    for pos in ([-17,8,28,48] if side<5 else [-5,15,35,55]):
        span = 25 if pos == -17 else 20
        tube([(side,pos,0),(side,pos,10.18)],.115,'Steel',12)
        for height in [.65,1.24,6.95,8.7,9.6]:
            tube([(side,pos,height),(side,pos,height+.08)],.128,'Ink')
        for height in [7.65,9.52]:
            box(side,pos,height,2.16,.095,.082,'Steel')
            for offset in [-.93,-.54,.48,.94]:
                tube([(side+offset,pos,height),(side+offset,pos,height+.21)],.049,'Metal')
                if pos<41:
                    sag=.56+.21*cos(offset*11+height)
                    tube([(side+offset,pos+step,height+.21-sag*sin(pi*step/span)) for step in range(span+1)],.011,'Coal',4)
        tube([(side+.31,pos,6.87),(side+.31,pos,7.51)],.198,'Metal')
        tube([(side,pos,5.6),(side+.84,pos,6.54),(side+1.22,pos,6.54)],.036,'Steel')
        box(side+1.28,pos,6.51,.55,.24,.1,'Metal')
        for offset in [-.055,.055]:
            box(side+offset,pos-.109,.95,.053,.025,.59,'Amber')
group('05_Copse')
for pos in range(21):
    left=pos%2==0
    depth=16+pos*2
    width=random.uniform(4,8)
    sheet(random.uniform(-15,0) if left else random.uniform(17,28),depth,width*.485,width,width,'Zelkova',pos%3==1, pos%3!=1)
for pos,depth,width in [(.3,12,5.7),(-7,11,7.8),(14,10,4),(1.6,18,4.4),(16,23,4),(-13,5,10),(-9,61,13),(13,72,12)]:
    sheet(pos,depth,width*.49,width,width,'Zelkova')
for index in range(11):
    width=random.uniform(1.5,3.4)
    sheet(-4+index*.73,11+random.random(),.04,width,width,'Zelkova')
details = root/'ArtSource/street.py'
exec(compile(details.read_text(encoding='utf-8'), str(details), 'exec'),globals())
for name,(origin,angle,verts,faces,colors,uvs) in batches.items():
    if name in ('03_Lane','04_Grid','05_Copse','Road_Edges'):
        verts=[(across+slope(along)[0],along,height+slope(along)[1]) for across,along,height in verts]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    keys=list(dict.fromkeys(colors))
    for key in keys:
        mesh.materials.append(materials[key])
    for poly,key in zip(mesh.polygons,colors):
        poly.material_index=keys.index(key)
    layer=mesh.uv_layers.new()
    layer.data.foreach_set('uv',np.array(uvs,dtype=np.float32).ravel())
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.location=origin
    obj.rotation_euler.z=angle
    if name=='06_Range':
        obj.visible_shadow=False

for obj in list(scene.objects):
    if obj.type=='FONT':
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        bpy.ops.object.convert(target='MESH')
        obj.select_set(False)
bpy.ops.export_scene.fbx(filepath=str(art/'Sanroku.fbx'),object_types={'MESH'},bake_anim=False,
                         axis_forward='-Z',axis_up='Y',path_mode='STRIP',use_mesh_modifiers=True)
(art/'Palette.json').write_text(json.dumps(dict(colors=[dict(key=k,hex=v) for k,v in palette.items()])))
scene.render.engine='CYCLES'
draft='--draft' in sys.argv
scene.cycles.samples=3 if draft else 7
scene.cycles.max_bounces=2
scene.cycles.transparent_max_bounces=24
scene.cycles.use_denoising=True
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('Afternoon')
scene.world.use_nodes=True
sky=scene.world.node_tree.nodes['Background'].inputs[0]
sky.default_value=(.29,.353,.47,1)
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.data.energy=3.15
sun.data.color=(1,.9,.714)
sun.data.angle=.045
sun.rotation_euler=Vector((-.87,.69,-.83)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
camera=scene.camera=bpy.context.object
def frame(eye,focus,lens):
    camera.location=eye
    camera.rotation_euler=(Vector(focus)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=lens
frame((3.17,-13.68,2.24),(-.24,6.4,1.51),27)
scene.render.resolution_x=1600
scene.render.resolution_y=900
scene.render.resolution_percentage=50 if draft else 80
scene.render.use_freestyle=not draft
ink_layer=bpy.context.view_layer.freestyle_settings.linesets[0]
ink_layer.select_by_collection=True
no_ink=bpy.data.collections.new('Painted layers')
scene.collection.children.link(no_ink)
for name in ['05_Copse','06_Range','07_Fence','Copse_Gardens','Forecourt_Repairs']:
    no_ink.objects.link(scene.objects[name])
ink_layer.collection=no_ink
ink_layer.collection_negation='EXCLUSIVE'
ink_layer.linestyle=bpy.data.linestyles.new('Pen')
ink_layer.linestyle.color=(.034,.024,.019)
ink_layer.linestyle.alpha=.69
ink_layer.linestyle.thickness=1.13
ink_layer.select_crease=True
scene.render.line_thickness=.91
scene.render.filepath=str(preview/('Draft.png' if draft else 'Pass.png'))
bpy.ops.file.pack_all()
if not draft:
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'ArtSource/Sanroku.blend'))
if '--export-only' not in sys.argv:
    bpy.ops.render.render(write_still=True)
if not draft and '--export-only' not in sys.argv:
    sun.rotation_euler=Vector((-.66,-.63,-.31)).to_track_quat('-Z','Y').to_euler()
    sun.data.color=(1,.59,.29)
    sun.data.energy=4.1
    sky.default_value=(.22,.244,.403,1)
    materials['Ridge'].node_tree.nodes.get('Emission').inputs[1].default_value=.56
    scene.render.filepath=str(preview/'West.png')
    bpy.ops.render.render(write_still=True)
