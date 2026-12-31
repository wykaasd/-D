"""Generate the original Sanroku driver. Z up, looking down -Y, metres.
Run with Blender 4.5 in background. --head / --draft only write to .tools.
"""
from pathlib import Path
import sys
import bpy
import bmesh
from math import pi, cos, sin, sqrt, exp, radians, atan2
from mathutils import Vector

src = Path(__file__).resolve().parent
root = src.parent
preview = root / "Preview"
assets = root / "Foothill" / "Assets" / "Art"
tmp = root / ".tools"
head_only = '--head' in sys.argv
draft = '--draft' in sys.argv or head_only
for directory in ((tmp,) if draft else (preview,assets)):
    directory.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
palette = dict(Skin="e4b183", SkinShade="b57b58", SkinLight="f6d0a2", Ink="211e25",
               Tee="363c47", TeeLite="535968", TeeShade="232732", Stitch="867a68",
               Denim="4b6179", DenimShade="324359", DenimLite="627b96",
               Cream="ecdfcc", Pine="225353", Hair="322926", HairDeep="211d20",
               HairWarm="42342d", HairGlow="685040", EyeLine="241a1a", Sclera="ffecd3",
               Iris="604338", IrisDark="271d1f", EyeLight="fffaed", Lip="864d40")
paints = {}
model = bpy.data.collections.new("Sanroku · Driver")
scene.collection.children.link(model)
study = bpy.data.collections.new("Look development")
scene.collection.children.link(study)

def srgb(code):
    return tuple(((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c/3294.6
                 for c in bytes.fromhex(code.lstrip("#"))) + (1.,)

def paint_mat(key):
    if key not in paints:
        col = palette.get(key, key).lstrip("#")
        mat = bpy.data.materials.new((key if not key.startswith('#') else 'Pigment')+'_'+col)
        mat.diffuse_color = srgb(col)
        mat.roughness = .78
        paints[key] = mat
    return paints[key]

def mesh(name, verts, faces, paint, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    if isinstance(paint, str):
        data.materials.append(paint_mat(paint))
    else:
        slots = {}
        assert len(paint) == len(data.polygons), name
        for face, key in zip(data.polygons,paint):
            if key not in slots:
                slots[key] = len(slots)
                data.materials.append(paint_mat(key))
            face.material_index = slots[key]
    if smooth:
        data.polygons.foreach_set('use_smooth', [True] * len(data.polygons))
    data.update()
    ob = bpy.data.objects.new(name,data)
    model.objects.link(ob)
    return ob

def surface(name, rows, paint, close=True, caps=False, reverse=False, smooth=True):
    n,m = len(rows[0]),len(rows)
    faces = []
    for j in range(m-1):
        for i in range(n if close else n-1):
            a,b = j*n+i,j*n+(i+1)%n
            faces.append([a,b,b+n,a+n])
    if caps:
        faces += [list(reversed(range(n))),list(range((m-1)*n,m*n))]
    if reverse:
        faces = [f[::-1] for f in faces]
    return mesh(name, [v for row in rows for v in row], faces, paint, smooth)

def tube(name,points,radius,paint,sides=6,closed=False):
    pts = [Vector(p) for p in points]
    rings = []
    radii = [radius] * len(pts) if isinstance(radius,(float,int)) else radius
    for i,p in enumerate(pts):
        start = pts[i-1] if closed or i else p
        end = pts[(i+1)%len(pts)] if closed or i<len(pts)-1 else p
        t = (end-start).normalized()
        u = t.orthogonal().normalized() if not i else (u-t*t.dot(u)).normalized()
        v = t.cross(u)
        rings.append([p+(u*cos(2*pi*j/sides)+v*sin(2*pi*j/sides))*max(.000012,radii[i]) for j in range(sides)])
    if closed:
        # Re-use the original seam vertices on a closed pipe.
        ob = surface(name,rings+[rings[0]],paint)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.000001)
        bm.to_mesh(ob.data)
        bm.free()
        return ob
    return surface(name,rings,paint,caps=True)

def ball(name,center,radii,paint,segments=16,rings=10):
    c = Vector(center)
    rx,ry,rz = radii
    verts = [c-Vector((0,0,rz))]
    faces = []
    for j in range(1,rings):
        a = j*pi/rings-pi/2
        for i in range(segments):
            b = i*2*pi/segments
            verts.append(c+Vector((rx*cos(a)*sin(b),-ry*cos(a)*cos(b),rz*sin(a))))
            l,r = 1+(j-1)*segments+i,1+(j-1)*segments+(i+1)%segments
            if j==1: faces.append((0,r,l))
            else: faces.append((l-segments,r-segments,r,l))
    end = len(verts)
    verts.append(c+Vector((0,0,rz)))
    for i in range(segments):
        faces.append((end-segments+i,end-segments+(i+1)%segments,end))
    return mesh(name,verts,faces,paint)

def run_part(file):
    path = src / file
    exec(compile(path.read_text(encoding="utf-8-sig"),str(path),'exec'),dict(globals()))

def neckline(angle):
    """Shared edge of the high crew neck and lower trapezius."""
    c = cos(angle)
    return 1.479-.054*max(c,0)**1.42+.003*max(-c,0)

run_part("driver_head.py")
if not head_only:
    run_part("driver_upper.py")
    run_part("driver_denim.py")
run_part("driver_export.py")
run_part("driver_studio.py")
