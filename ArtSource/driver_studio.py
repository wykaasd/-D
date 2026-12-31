"""Exporter and camera studies. Only the editable character meshes go to FBX."""
def setup_camera():
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 3 if draft else 12
    scene.cycles.max_bounces = 0
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.render.film_transparent = False
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    world = scene.world = bpy.data.worlds.new("Warm paper")
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=srgb("f5efdf")
    cam = bpy.data.objects.new("Study",bpy.data.cameras.new("Portrait camera"))
    study.objects.link(cam)
    scene.camera = cam
    cam.data.type='ORTHO'
    cam.data.clip_start=.02
    cam.data.clip_end=100
    scene.render.use_freestyle = '--no-ink' not in sys.argv
    if scene.render.use_freestyle:
        fs = bpy.context.view_layer.freestyle_settings
        ls = fs.linesets[0] if fs.linesets else fs.linesets.new("Fine contour")
        ls.select_crease=False
        ls.select_silhouette=True
        ls.select_border=True
        ls.select_contour=True
        if not ls.linestyle:
            ls.linestyle=bpy.data.linestyles.new('India ink')
        ls.linestyle.color=srgb("251f26")[:3]
        ls.linestyle.alpha=.91
        ls.linestyle.thickness=.88 if draft else 1.28
        ls.linestyle.caps='ROUND'
    return cam

def pigment(key,mat):
    # A softly stepped light ramp with warmer terminators for skin.
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    def node(kind,x,y):
        n = nt.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    g = node("NewGeometry",-750,0)
    dot = node("VectorMath",-510,0)
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value=Vector((-.55,-.68,.58)).normalized()
    nt.links.new(g.outputs['Normal'],dot.inputs[0])
    ramp = node("ValToRGB",-250,0)
    elements = ramp.color_ramp.elements
    elements.remove(elements[1])
    color = mat.diffuse_color
    skin = key.startswith('Skin')
    dark = key in ['Ink','Lip','EyeLine','EyeLight','Iris','IrisDark','Sclera']
    bands = [(0,.45),(.22,.53),(.27,.91),(.72,1.0),(.77,1.19),(1,1.22)]
    if skin: bands=[(0,.57),(.13,.64),(.16,.96),(.77,1.02),(.84,1.06),(1,1.07)]
    if key.startswith('Hair'): bands=[(0,.52),(.17,.66),(.20,.99),(.70,1.05),(.74,1.42),(1,1.56)]
    for index,(pos,value) in enumerate(bands):
        el = elements[0] if index==0 else elements.new(pos)
        if dark: value=1.
        tint=(1.08,.84,.77) if skin and value<.8 else (1.,1.,1.)
        el.color = tuple(color[i]*value*tint[i] for i in range(3))+(1.,)
    nt.links.new(dot.outputs['Value'],ramp.inputs['Fac'])
    out=node('OutputMaterial',880,0)
    em=node('Emission',635,0)
    nt.links.new(ramp.outputs['Color'],em.inputs['Color'])
    if not dark:
        # A fine material grain anchored to the model, even as the view rotates.
        coord=node('TexCoord',-750,-340)
        noise=node('TexNoise',-520,-340)
        noise.inputs['Scale'].default_value=640 if not skin else 875
        noise.inputs['Detail'].default_value=2
        nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
        grain=node('Math',-260,-330)
        grain.operation='MULTIPLY_ADD'
        amount=.22 if skin else .48
        grain.inputs[1].default_value=amount
        grain.inputs[2].default_value=1-amount*.5
        nt.links.new(noise.outputs['Fac'],grain.inputs[0])
        nt.links.new(grain.outputs[0],em.inputs['Strength'])
    if key in ('Skin','Tee','Denim','Cream'):
        ao=node('AmbientOcclusion',100,-60)
        ao.samples=4
        ao.inputs['Distance'].default_value=.026 if skin else .041
        nt.links.new(ramp.outputs['Color'],ao.inputs['Color'])
        combine=node('MixRGB',375,0)
        combine.inputs[0].default_value=.36
        nt.links.new(ramp.outputs['Color'],combine.inputs[1])
        nt.links.new(ao.outputs['Color'],combine.inputs[2])
        nt.links.new(combine.outputs[0],em.inputs['Color'])
    nt.links.new(em.outputs[0],out.inputs['Surface'])

def camera_at(target,offset,width,height,span):
    cam.location=Vector(target)+Vector(offset)
    cam.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span
    scene.render.resolution_x = width
    scene.render.resolution_y = height

def render(path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print('Rendered',path,flush=True)

def copy_model(x,angle,scale=1.,height=0.):
    from mathutils import Matrix
    mat = Matrix.Translation((x,0,height)) @ Matrix.Rotation(radians(angle),4,'Z') @ Matrix.Scale(scale,4)
    for ob in model.objects:
        clone=bpy.data.objects.new("Study_"+ob.name,ob.data)
        study.objects.link(clone)
        clone.matrix_world=mat@ob.matrix_world

def prepare_viewport():
    from mathutils import Quaternion
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':
                continue
            view=area.spaces.active
            view.shading.color_type='MATERIAL'
            view.shading.light='STUDIO'
            view.overlay.show_overlays=False
            view.clip_start=.005
            view.region_3d.view_location=(0,0,.886)
            view.region_3d.view_distance=2.86
            view.region_3d.view_perspective='ORTHO'
            view.region_3d.view_rotation=Quaternion((0,0,1),.29) @ Quaternion((1,0,0),1.51)

def grounding(x):
    data=bpy.data.meshes.new('Contact')
    data.from_pydata([(-.361,0,-.039),(.361,0,-.039),(.361,0,.039),(-.361,0,.039)],[],[(0,1,2,3)])
    obj=bpy.data.objects.new('Contact',data)
    study.objects.link(obj)
    obj.location=(x,.26,-.013)
    mat=bpy.data.materials.new('Footing')
    mat.use_nodes=True
    nt=mat.node_tree
    nt.nodes.clear()
    tc=nt.nodes.new('ShaderNodeTexCoord')
    d=nt.nodes.new('ShaderNodeVectorMath')
    d.operation='DISTANCE'
    nt.links.new(tc.outputs['Generated'],d.inputs[0])
    d.inputs[1].default_value=(.5,0,.5)
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=srgb('c2b69f')
    ramp.color_ramp.elements[1].position=.47
    ramp.color_ramp.elements[1].color=srgb('f5efdf')
    ramp.color_ramp.interpolation='EASE'
    nt.links.new(d.outputs['Value'],ramp.inputs[0])
    em=nt.nodes.new('ShaderNodeEmission')
    nt.links.new(ramp.outputs[0],em.inputs[0])
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0],out.inputs['Surface'])
    data.materials.append(mat)

bpy.context.view_layer.update()
print("Driver",len(model.objects),"meshes;",sum(len(o.data.loop_triangles) for o in model.objects),"triangles",flush=True)
for key,mat in paints.items():
    pigment(key,mat)
cam=setup_camera()
if head_only:
    copy_model(-.294,-33)
    copy_model(.294,88)
    camera_at((0,0,1.604),(0,-8,0),1640,640,.87)
    render(tmp/"driver-portraits.png")
else:
    camera_at((0,0,.89),(-2.2,-9,.41),980,1600,1.94)
    if not draft:
        prepare_viewport()
        bpy.ops.wm.save_as_mainfile(filepath=str(src/'SanrokuDriver.blend'))
    if '--model-only' not in sys.argv:
        if not draft or '--portrait' in sys.argv:
            camera_at((-.008,0,1.558),(4.9,-8,.17),880 if draft else 1540,1040 if draft else 1820,.492)
            render((tmp if draft else preview)/"Driver-Refined-Portrait.png")
        copy_model(-.65,0)
        copy_model(.65,164)
        from mathutils import Matrix
        for ob in model.objects:
            ob.matrix_world=Matrix.Rotation(radians(-67),4,'Z') @ ob.matrix_world
        for x in [-.65,0,.65]:
            grounding(x)
        if scene.render.use_freestyle:
            ls=bpy.context.view_layer.freestyle_settings.linesets[0]
            ls.select_by_collection=True
            excluded=bpy.data.collections.new("Paper")
            scene.collection.children.link(excluded)
            for obj in study.objects:
                if obj.name.startswith('Contact'): excluded.objects.link(obj)
            ls.collection=excluded
            ls.collection_negation='EXCLUSIVE'
        camera_at((0,0,.89),(0,-8,.30),1500 if draft else 2250,1400 if draft else 2100,2.088)
        render((tmp if draft else preview)/"Driver-Refined.png")
