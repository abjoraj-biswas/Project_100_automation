"""Build the horror assets ONCE (they are read-only during runs) and render the preview sheet.

    blender -b --factory-startup --python-expr "import sys; sys.path.insert(0,'assets/blender/scripts'); \
        import build_horror_all; build_horror_all.main()"

Writes assets/blender/horror_host.blend (Sam), assets/blender/sets/<set>.blend for the six horror sets, and
assets/blender/previews/horror_<set>.png (one frame per set with Sam, EEVEE 8 samples, 1920x1080) +
assets/blender/previews/horror_host.png; seconds per frame go to assets/blender/previews/horror_timing.json.
"""
import importlib, json, math, os, time
import bpy
import common as C, shapes, build_horror_hosts as HH, build_horror_sets as HS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "blender")
SAMPLES = 8


def _samples(sc, n=SAMPLES):
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = n


def main(only=None):
    for m in (C, shapes, HH, HS):
        importlib.reload(m)
    timing = {}
    sc, coll, root = HH.build_scene()
    C.write_scene(sc, os.path.join(OUT, "horror_host.blend"))
    _samples(sc)
    t0 = time.time(); C.render(sc, os.path.join(OUT, "previews", "horror_host.png")); timing["horror_host"] = round(time.time() - t0, 2)
    for name, fn in HS.HORROR_SETS.items():
        if only and name not in only:
            continue
        ssc, spot = fn()
        C.write_scene(ssc, os.path.join(OUT, "sets", f"{name}.blend"))
        e = bpy.data.objects.new("_preview_host", None); e.instance_type = "COLLECTION"; e.instance_collection = coll
        e.location = spot["loc"]; e.rotation_euler = (0, 0, math.radians(spot.get("rot", 0))); ssc.collection.objects.link(e)
        # the torch light rides inside the instanced collection; raise the right arm for the preview (torch forward)
        _samples(ssc)
        t0 = time.time()
        C.render(ssc, os.path.join(OUT, "previews", f"horror_{name}.png"))
        timing[name] = round(time.time() - t0, 2)
        bpy.data.objects.remove(e, do_unlink=True)
        print(f"HORROR_SET {name}: {timing[name]} s/frame, {C.tri_count(ssc.collection.all_objects)} tris", flush=True)
    json.dump(dict(samples=SAMPLES, resolution=[1920, 1080], seconds_per_frame=timing),
              open(os.path.join(OUT, "previews", "horror_timing.json"), "w"), indent=1)
    print("HORROR_BUILD_OK", json.dumps(timing), flush=True)
