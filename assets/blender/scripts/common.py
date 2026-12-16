"""Shared helpers for the 3D asset builds (run inside Blender).

Style rules (match engine/kit.py's 2D look): kit palette converted sRGB -> linear, soft low-spec materials,
dark INK outline via an inverted hull (Solidify, flipped normals, backface-culled INK material), low-poly meshes
built with bmesh (no operators, so it runs from the MCP addon or `blender -b -P`).
"""
import math
import bmesh
import bpy
from mathutils import Vector

INK = (58, 46, 74)


def lin(c):
    """kit sRGB 0-255 tuple -> linear RGBA for shader inputs."""
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat(name, rgb, rough=0.6, spec=0.2, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = bsdf(m)
    b.inputs["Base Color"].default_value = lin(rgb)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k in ("Specular IOR Level", "Specular"):
        if k in b.inputs:
            b.inputs[k].default_value = spec
            break
    if emit:
        for k in ("Emission Color", "Emission"):
            if k in b.inputs:
                b.inputs[k].default_value = lin(rgb)
                break
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = lin(rgb)  # viewport solid colour
    return m


def ink_mat():
    m = bpy.data.materials.get("INK_Outline")
    if m:
        return m
    m = mat("INK_Outline", INK, rough=1.0, spec=0.0)
    m.use_backface_culling = True
    if hasattr(m, "use_backface_culling_shadow"):
        m.use_backface_culling_shadow = True
    return m


def brick_mat(name, c1, c2, mortar, scale, mortar_size=0.03, rough=0.35):
    """Procedural tiles (no geometry cost)."""
    m = mat(name, c1, rough=rough, spec=0.3)
    nt = m.node_tree
    br = nt.nodes.new("ShaderNodeTexBrick"); tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    br.offset = 0.0; br.squash = 1.0
    br.inputs["Color1"].default_value = lin(c1); br.inputs["Color2"].default_value = lin(c2)
    br.inputs["Mortar"].default_value = lin(mortar); br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = mortar_size
    br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.5
    nt.links.new(br.outputs["Color"], bsdf(m).inputs["Base Color"])
    return m


# ---------------- mesh builders (bmesh, real size, no object scale) ----------------
def _obj(name, bm, coll, mats, loc, rot, smooth, outline, parent):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    if parent:
        ob.parent = parent
    ob.location = loc; ob.rotation_euler = rot
    if outline:
        me.materials.append(ink_mat())
        sol = ob.modifiers.new("Outline", "SOLIDIFY")
        sol.thickness = outline; sol.offset = 1.0; sol.use_flip_normals = True
        sol.use_rim = False; sol.material_offset = len(mats)
    return ob


def ellipsoid(name, coll, r, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=20, rings=10, outline=0.0, parent=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
    return _obj(name, bm, coll, [m], loc, rot, smooth, outline, parent)


def box(name, coll, size, m, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, bevel_seg=2, outline=0.0, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = _obj(name, bm, coll, [m], loc, rot, False, outline, parent)
    if bevel:
        bv = ob.modifiers.new("Bevel", "BEVEL"); bv.width = bevel; bv.segments = bevel_seg
        bv.limit_method = "NONE"; bv.harden_normals = False
        ob.modifiers.move(len(ob.modifiers) - 1, 0)  # bevel before outline
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def cylinder(name, coll, r, depth, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=16, r2=None, outline=0.0, parent=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    return _obj(name, bm, coll, [m], loc, rot, smooth, outline, parent)


def torus(name, coll, R, r, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=32, rseg=8, outline=0.0, parent=None):
    bm = bmesh.new(); rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        rings.append(ring)
    for i in range(seg):
        for j in range(rseg):
            a, b = rings[i], rings[(i + 1) % seg]
            bm.faces.new((a[j], b[j], b[(j + 1) % rseg], a[(j + 1) % rseg]))
    return _obj(name, bm, coll, [m], loc, rot, True, outline, parent)


def limb(name, coll, a, b, r, m, seg=12, outline=0.0, parent=None):
    """Capsule-ish cylinder from point a to b (world or parent space)."""
    a, b = Vector(a), Vector(b); d = b - a
    ob = cylinder(name, coll, r, d.length, m, loc=(a + b) / 2, seg=seg, outline=outline, parent=parent)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return ob


def curve_line(name, coll, pts, m, depth=0.006, parent=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = depth; cu.bevel_resolution = 1; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1)
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); cu.materials.append(m)
    if parent:
        ob.parent = parent
    return ob


def empty(name, coll, loc=(0, 0, 0), parent=None, size=0.1):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; coll.objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    return e


# ---------------- scene plumbing ----------------
def fresh_scene(name):
    """(Re)create an empty scene. Deletes the old scene of that name with its objects and collections,
    then purges the orphaned meshes/materials/lights so rebuilt names stay clean (no .001)."""
    old = bpy.data.scenes.get(name)
    if old:
        others = [s for s in bpy.data.scenes if s != old]
        keep = {o.name for s in others for o in s.collection.all_objects}
        for ob in list(old.collection.all_objects):
            if ob.name not in keep:
                bpy.data.objects.remove(ob, do_unlink=True)
        keep_c = {c.name for s in others for c in s.collection.children_recursive}
        for c in list(old.collection.children_recursive):
            if c.name not in keep_c:
                bpy.data.collections.remove(c)
        bpy.data.scenes.remove(old)
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
    sc = bpy.data.scenes.new(name)
    r = sc.render
    try:
        r.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.fps = 24; r.image_settings.file_format = "PNG"
    ee = sc.eevee
    for k, v in (("taa_render_samples", 32), ("use_shadows", True), ("use_gtao", True), ("use_raytracing", False)):
        if hasattr(ee, k):
            try:
                setattr(ee, k, v)
            except Exception:
                pass
    try:
        sc.view_settings.view_transform = "Standard"  # keeps the kit palette true to the 2D colours
    except TypeError:
        pass
    return sc


def new_coll(sc, name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c)
    return c


def world(sc, name, sky_rgb, light_strength, cam_strength=1.0):
    """Camera sees sky_rgb at full strength; lighting uses light_strength."""
    w = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); lp = nt.nodes.new("ShaderNodeLightPath")
    b1 = nt.nodes.new("ShaderNodeBackground"); b2 = nt.nodes.new("ShaderNodeBackground"); mix = nt.nodes.new("ShaderNodeMixShader")
    for b, s in ((b1, light_strength), (b2, cam_strength)):
        b.inputs["Color"].default_value = lin(sky_rgb); b.inputs["Strength"].default_value = s
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(b1.outputs[0], mix.inputs[1]); nt.links.new(b2.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    sc.world = w
    return w


def area_light(coll, name, loc, target, power, size, rgb=(255, 255, 255)):
    d = bpy.data.lights.new(name, "AREA"); d.energy = power; d.shape = "DISK"; d.size = size; d.color = lin(rgb)[:3]
    o = bpy.data.objects.new(name, d); coll.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def sun_light(coll, name, rot_deg, strength, angle_deg, rgb=(255, 244, 220)):
    d = bpy.data.lights.new(name, "SUN"); d.energy = strength; d.angle = math.radians(angle_deg); d.color = lin(rgb)[:3]
    o = bpy.data.objects.new(name, d); coll.objects.link(o)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return o


def camera(sc, coll, name, loc, target, lens=35):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cam = bpy.data.objects.new(name, cd); coll.objects.link(cam); cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    return cam


def write_scene(sc, path):
    """Write just this scene (and everything it uses) to its own .blend."""
    bpy.data.libraries.write(path, {sc}, path_remap="RELATIVE_ALL", compress=True)


def render(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)


def tri_count(objs):
    n = 0
    for o in objs:
        if o.type == "MESH":
            n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    return n
