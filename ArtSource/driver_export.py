"""Keep anatomical parts editable. Share a single swatch texture on the FBX."""
from collections import defaultdict
from math import isfinite

def part_name(ob):
    label = ob.name.split('.')[0]
    suffix = "_L" if ob.data.vertices[0].co.x > 0 else "_R"
    if label.startswith('H_'):
        if label[2:] in ('Crown','Undercut','Layer','Whorl','Tuft','Sweep','Part','Sideburn','Flyaway'):
            return "Hair"
        if label[2:] in ('Fringe','Pencil','Hair streak'): return "Bangs"
        if label[2:] in ('Portrait','Concha','Helix','Tragus','Ear','Ear fold'): return "Head"
        if label[2:] in ('Neck','Clavicle'): return "Neck"
        return "Features"
    if label.startswith('U_'):
        if label[2:] in ('WatchStrap','BandLink','ShockGuard','Bezel','Display','Pusher','LCD','Colon'):
            return "Watch"
        if label[2:] in ('Arm','Elbow','Tendon','Crook','Thumb','Finger','Knuckle','Thumbnail','Metacarpal'):
            return "Arm"+suffix
        return "Jersey"
    if label.startswith(('D_L_','D_R_')) and label[4:] not in (
            'Basin','LegFold','Fold','Hem','InsetSeam','BoundEdge','Outseam','Pocket','PocketLip','Topstitch','Rivet'):
        return 'Sneaker_'+label[2]
    return "Jeans"

def combine_parts():
    groups = defaultdict(list)
    for ob in model.objects:
        # Sleeve and chest overlap at the armpit. Preserve which pattern piece
        # each point belongs to before joining the editable garment.
        if ob.name.startswith(('U_ShortSleeve','U_Cuff','U_Sleeve')):
            group=ob.vertex_groups.new(name='Sleeve')
            group.add(list(range(len(ob.data.vertices))),1.0,'REPLACE')
        groups[part_name(ob)].append(ob)
    for key,objects in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:
            obj.select_set(True)
        active = bpy.context.view_layer.objects.active = objects[0]
        if len(objects)>1:
            bpy.ops.object.join()
        data = active.data
        data.name = active.name = key
        bm=bmesh.new()
        bm.from_mesh(data)
        if key=='Jersey':
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
        bmesh.ops.dissolve_degenerate(bm,dist=.000001,edges=list(bm.edges))
        bm.to_mesh(data)
        bm.free()
        data.update()
        assert not data.validate(verbose=True), key
        assert all(isfinite(c) for p in data.vertices for c in p.co)
        print(key,len(data.vertices),'verts',len(data.loop_triangles),'triangles')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=None
    bpy.context.view_layer.update()

def export_driver():
    # One texel region per paint. UVs sit away from all tile boundaries.
    side=8 if len(paints)<=64 else 16
    size=side*16
    atlas=bpy.data.images.new("SanrokuDriverPalette",width=size,height=size,alpha=False)
    swatches=list(paints.values())
    coords={mat.name:((i%side+.5)/side,(i//side+.5)/side) for i,mat in enumerate(swatches)}
    pixels=[]
    for y in range(size):
        for x in range(size):
            i=y//16*side+x//16
            pixels.extend(swatches[i].diffuse_color if i<len(swatches) else (1,1,1,1))
    atlas.pixels.foreach_set(pixels)
    atlas.filepath_raw=str(assets/'SanrokuDriverPalette.png')
    atlas.file_format='PNG'
    atlas.save()
    mat=bpy.data.materials.new('SanrokuDriver')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    shader=nodes.get("Principled BSDF")
    shader.inputs['Roughness'].default_value=.81
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=atlas
    mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
    copies=[]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in model.objects:
        data=obj.data.copy()
        data.uv_layers.new(name='Swatches')
        if obj.name=='Jersey':
            group=obj.vertex_groups['Sleeve'].index
            panel=data.uv_layers.new(name='ClothPanels')
            for loop in data.loops:
                groups=data.vertices[loop.vertex_index].groups
                panel.data[loop.index].uv=(float(any(g.group==group for g in groups)),0)
        elif obj.name in ('Arm_L','Arm_R'):
            # Preserve authored finger membership across FBX material seams.
            digit=obj.vertex_groups['GripDigit'].index
            bend=obj.vertex_groups['ThumbBend'].index
            panel=data.uv_layers.new(name='Digits')
            markers=[]
            for vertex in data.vertices:
                weights={g.group:g.weight for g in vertex.groups}
                markers.append((weights.get(digit,0),weights.get(bend,0)))
            assert {round(x*5) for x,y in markers}==set(range(6))
            for loop in data.loops:
                panel.data[loop.index].uv=markers[loop.vertex_index]
        uv=data.uv_layers['Swatches']
        data.uv_layers.active=uv
        uv.active_render=True
        colors=[coords[m.name] for m in data.materials]
        for poly in data.polygons:
            xy=colors[poly.material_index]
            for k in poly.loop_indices:
                uv.data[k].uv=xy
            poly.material_index=0
        data.materials.clear()
        data.materials.append(mat)
        # Export copies under the exact names of the working parts.
        original_name=obj.name
        obj.name="Source_"+original_name
        tmp=bpy.data.objects.new(original_name,data)
        study.objects.link(tmp)
        tmp.matrix_world=obj.matrix_world
        tmp.select_set(True)
        copies.append((obj,tmp,original_name))
    bpy.ops.export_scene.fbx(filepath=str(assets/'SanrokuDriver.fbx'), object_types={'MESH'},
                             use_selection=True, bake_anim=False, axis_forward='-Z',axis_up='Y',
                             use_mesh_modifiers=True, add_leaf_bones=False, path_mode='RELATIVE')
    for obj,tmp,name in copies:
        data=tmp.data
        bpy.data.objects.remove(tmp,do_unlink=True)
        bpy.data.meshes.remove(data)
        obj.name=name
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(atlas)
    bpy.ops.object.select_all(action='DESELECT')

combine_parts()
if not draft:
    export_driver()
