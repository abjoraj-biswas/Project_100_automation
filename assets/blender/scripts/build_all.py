"""Build every 3D asset, save each to its own .blend and render a preview.

In Blender (MCP execute or Text Editor):
    import sys; sys.path.insert(0, "<project>/assets/blender/scripts"); import build_all; build_all.main()
Headless:
    blender -b --python-expr "import sys; sys.path.insert(0,'assets/blender/scripts'); import build_all; build_all.main()"
"""
import math, os, importlib
import bpy
import common as C, shapes, build_bibi, build_sets, build_hosts

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "blender")


def bibi():
    sc, coll, root = build_bibi.build_scene()
    C.write_scene(sc, os.path.join(OUT, "bibi.blend"))
    # preview: front in the middle, three-quarter on the left, back three-quarter on the right (instances only)
    extra = []
    for x, rz in ((-0.95, -35), (0.95, 155)):
        e = bpy.data.objects.new(f"_preview_{x}", None); e.instance_type = "COLLECTION"; e.instance_collection = coll
        e.location = (x, 0.15, 0); e.rotation_euler = (0, 0, math.radians(rz)); sc.collection.objects.link(e); extra.append(e)
    C.render(sc, os.path.join(OUT, "previews", "bibi.png"))
    for e in extra: bpy.data.objects.remove(e, do_unlink=True)
    return sc, coll


def sets(bibi_coll):
    for name, fn in (("bathroom", build_sets.bathroom), ("garden", build_sets.garden)):
        sc, spot = fn()
        C.write_scene(sc, os.path.join(OUT, "sets", f"{name}.blend"))
        e = bpy.data.objects.new("_preview_bibi", None); e.instance_type = "COLLECTION"; e.instance_collection = bibi_coll
        e.location = spot["loc"]; e.rotation_euler = (0, 0, math.radians(spot.get("rot", 0))); sc.collection.objects.link(e)
        C.render(sc, os.path.join(OUT, "previews", f"{name}.png"))
        bpy.data.objects.remove(e, do_unlink=True)


def host_preview(sc, coll, path, spread=0.85):
    """Front in the middle, three-quarter left, back three-quarter right (collection instances only)."""
    extra = []
    for x, rz in ((-spread, -35), (spread, 155)):
        e = bpy.data.objects.new(f"_preview_{x}", None); e.instance_type = "COLLECTION"; e.instance_collection = coll
        e.location = (x, 0.15, 0); e.rotation_euler = (0, 0, math.radians(rz)); sc.collection.objects.link(e); extra.append(e)
    C.render(sc, path)
    for e in extra: bpy.data.objects.remove(e, do_unlink=True)


def hosts(keys=None):
    """Build the channel hosts (Hoot, Pip, Luna, Tilly) -> assets/blender/<key>.blend + previews/<key>.png.
    Never touches bibi.blend or the existing sets."""
    out = {}
    for key in keys or build_hosts.HOSTS:
        sc, coll, root = build_hosts.build_scene(key)
        C.write_scene(sc, os.path.join(OUT, f"{key}.blend"))
        host_preview(sc, coll, os.path.join(OUT, "previews", f"{key}.png"))
        out[key] = (sc, coll)
    return out


def new_sets(names=None):
    """Build classroom / bedroom / pond / beach -> sets/<name>.blend + previews/<name>.png (with that channel's host).
    Never touches bathroom.blend or garden.blend."""
    for name in names or build_sets.NEW_SETS:
        fn, host = build_sets.NEW_SETS[name]
        hsc, hcoll, _ = build_hosts.build_scene(host)          # host only for the preview (not saved here)
        sc, spot = fn()
        C.write_scene(sc, os.path.join(OUT, "sets", f"{name}.blend"))
        e = bpy.data.objects.new("_preview_host", None); e.instance_type = "COLLECTION"; e.instance_collection = hcoll
        e.location = spot["loc"]; e.rotation_euler = (0, 0, math.radians(spot.get("rot", 0))); sc.collection.objects.link(e)
        C.render(sc, os.path.join(OUT, "previews", f"{name}.png"))
        bpy.data.objects.remove(e, do_unlink=True)


def story_sets(names=None):
    """STORY_ADVENTURE sets (kitchen, park) -> sets/<name>.blend + previews/<name>.png, previewed with Bibi from
    bibi.blend (appended read-only). Writes only these new files; never touches bibi.blend or any other set."""
    with bpy.data.libraries.load(os.path.join(OUT, "bibi.blend"), link=False) as (src, dst):
        dst.collections = ["Bibi"]
    bcoll = dst.collections[0]
    for name in names or build_sets.STORY_SETS:
        fn, _ = build_sets.STORY_SETS[name]
        sc, spot = fn()
        C.write_scene(sc, os.path.join(OUT, "sets", f"{name}.blend"))
        e = bpy.data.objects.new("_preview_host", None); e.instance_type = "COLLECTION"; e.instance_collection = bcoll
        e.location = spot["loc"]; e.rotation_euler = (0, 0, math.radians(spot.get("rot", 0))); sc.collection.objects.link(e)
        C.render(sc, os.path.join(OUT, "previews", f"{name}.png"))
        bpy.data.objects.remove(e, do_unlink=True)


def main(only=None):
    """only: None (everything), "bibi", "sets" (bathroom+garden), "hosts" (hoot/pip/luna/tilly), "newsets",
    "storysets" (kitchen + park only)."""
    for m in (C, shapes, build_bibi, build_sets, build_hosts): importlib.reload(m)
    if only == "hosts":
        return hosts()
    if only == "newsets":
        return new_sets()
    if only == "storysets":
        return story_sets()
    sc, coll = bibi() if only in (None, "bibi") else (bpy.data.scenes["Bibi"], bpy.data.collections["Bibi"])
    if only in (None, "sets"):
        sets(coll)
