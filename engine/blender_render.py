"""Render one scene with Blender (headless). Called by engine/build.py; can be run by hand:

  /Applications/Blender.app/Contents/MacOS/Blender -b assets/blender/sets/<set>.blend \
      -P engine/blender_render.py -- --scene <scene.json> --out <dir>

scene.json = {"id": 3, "duration": 7.4, "fps": 24, "width": 1280, "height": 720,
              "frames": [25, 97]            # optional: render only these frames (previews)
              "samples": 8                  # optional: EEVEE render samples (engine/build.py sends BLENDER_SAMPLES)
              "stage": {...}}               # the scene's "stage" block from script.json (schema in CLAUDE.md)

Writes <out>/f_0001.png ... (frame k = time (k-1)/fps) and <out>/done.json.
scene.json may also carry "host": "hoot" | "pip" | "luna" | "tilly" (default "bibi" = assets/blender/<host>.blend).
The stage block's host settings live under "host" (or the older key "bibi"): {"spot", "action", "pos", "rot"}.
The set file and assets/blender/<host>.blend are opened/appended in memory only: this script NEVER saves a .blend.
"""
import json, math, os, re, sys
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))
import common as C  # noqa: E402

BIBI_BLEND = os.path.join(ROOT, "assets", "blender", "bibi.blend")
D = math.radians
# host module -> (collection / object-name prefix, head-centre height in m: shots are scaled to it)
HOSTS = {"bibi": ("Bibi", 0.60), "hoot": ("Hoot", 0.572), "pip": ("Pip", 0.55), "luna": ("Luna", 0.528), "tilly": ("Tilly", 0.564),
         "horror_host": ("Sam", 1.17)}   # horror channel host (assets/blender/horror_host.blend)
HOST = {"key": "bibi", "name": "Bibi", "head_z": 0.60, "eyes": []}


def parse_args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return {a[i].lstrip("-"): a[i + 1] for i in range(0, len(a) - 1, 2)}


# ---------------------------------------------------------------- set layouts and spots
# A layout rearranges set objects IN MEMORY for a kind of shot (never saved).
def _move(prefixes, delta=Vector((0, 0, 0)), pivot=None, rot=0.0):
    """Translate (and optionally rotate about pivot, around Z) every object whose name starts with a prefix."""
    for o in bpy.context.scene.objects:
        if o.name.startswith(prefixes):
            p = o.location.copy()
            if pivot is not None:
                v = p - pivot; c, s_ = math.cos(rot), math.sin(rot)
                p = pivot + Vector((v.x * c - v.y * s_, v.x * s_ + v.y * c, v.z))
                o.rotation_euler.z += rot
            o.location = p + delta


def layout_sink():
    """2D-style sink staging (like kit.sink): the counter comes forward, Bibi stands behind it facing the camera
    (on a hidden step, so the counter hides the legs), paws over the basin, tap on the right pointing left."""
    bowl_old, bowl_new = Vector((0.95, 0.98, 0)), Vector((0.95, 0.44, 0))
    _move(("Bath_Vanity", "Bath_Door", "Bath_Bowl"), pivot=Vector((0.95, 1.02, 0)), rot=math.pi,
          delta=Vector((0, 0.40 - 1.02, 0)))                                   # cabinet turns round, comes forward
    _move(("Bath_Tap",), pivot=bowl_old, rot=-math.pi / 2, delta=bowl_new - bowl_old)  # tap to the right side
    _move(("Bath_Soap",), delta=Vector((0.52 - 0.47, 0.40 - 1.06, 0)))           # soap on the left
    _move(("Bath_Cup", "Bath_Toothbrush"), delta=Vector((1.47 - 1.45, 0.42 - 1.08, 0)))
    hide("Bath_Rug")


LAYOUTS = {"sink": layout_sink}
SPOTS = {  # pos (x, y), facing rot (deg, 0 = towards camera), lift (m), layout, default shot target height
    "bathroom": {"center": dict(pos=(0.15, 0.30)), "sink": dict(pos=(0.95, 0.80), lift=0.40, layout="sink"),
                 "towel": dict(pos=(-0.55, 0.55), rot=10), "left": dict(pos=(-1.2, 0.3)), "right": dict(pos=(1.7, 0.2))},
    "garden": {"center": dict(pos=(-0.35, 0.15)), "puddle": dict(pos=(0.35, -0.35), rot=-15),
               "left": dict(pos=(-1.6, 0.3)), "right": dict(pos=(1.7, 0.35)), "fence": dict(pos=(0.0, 1.2))},
    "classroom": {"center": dict(pos=(0.05, 0.25)), "board": dict(pos=(0.0, 1.1)), "desk": dict(pos=(0.95, 0.35), rot=-10),
                  "blocks": dict(pos=(-0.6, 0.4), rot=10), "left": dict(pos=(-1.4, 0.3)), "right": dict(pos=(1.8, 0.0))},
    "bedroom": {"center": dict(pos=(-0.4, 0.3)), "in_bed": dict(pos=(1.25, 1.02), lift=0.2), "bedside": dict(pos=(0.3, 0.55)),
                "window": dict(pos=(-1.2, 1.0)), "left": dict(pos=(-1.8, 0.3)), "right": dict(pos=(2.3, 0.2))},
    "pond": {"center": dict(pos=(-0.6, 0.0)), "pond": dict(pos=(-0.05, -0.05), rot=-10), "left": dict(pos=(-1.8, 0.2)),
             "right": dict(pos=(2.3, -0.4)), "barn": dict(pos=(-1.3, 1.4))},
    "beach": {"center": dict(pos=(-0.2, 0.0)), "shore": dict(pos=(0.3, 1.3)), "palm": dict(pos=(-1.6, 0.5)),
              "rocks": dict(pos=(1.4, 0.4), rot=-10), "left": dict(pos=(-1.2, -0.2)), "right": dict(pos=(1.9, -0.1))},
    # ---- STORY_ADVENTURE sets (kids-cartoon / kids-education; assets/blender/scripts/build_sets.py STORY_SETS)
    "kitchen": {"center": dict(pos=(-0.2, 0.25)), "counter": dict(pos=(-1.05, 0.55), rot=15), "table": dict(pos=(0.55, 0.05), rot=-10),
                "fridge": dict(pos=(1.55, 0.6), rot=-20), "left": dict(pos=(-1.6, 0.2)), "right": dict(pos=(1.9, 0.1))},
    "park": {"center": dict(pos=(-0.2, 0.0)), "slide": dict(pos=(-1.2, 0.45), rot=15), "swing": dict(pos=(1.25, 0.75), rot=-15),
             "bench": dict(pos=(0.35, 1.05)), "sandbox": dict(pos=(0.9, -0.2), rot=-10), "path": dict(pos=(0.0, 1.8), rot=180),
             "left": dict(pos=(-1.8, 0.2)), "right": dict(pos=(2.0, 0.0))},
    "bakery": {"center": dict(pos=(0.2, 0.2)), "counter": dict(pos=(-1.0, 0.35), rot=10), "shelves": dict(pos=(1.2, 0.8), rot=-10),
               "oven": dict(pos=(1.8, 0.2), rot=-25), "left": dict(pos=(-1.8, 0.0)), "right": dict(pos=(2.0, -0.2))},
    "library": {"center": dict(pos=(-0.2, 0.25)), "shelves": dict(pos=(0.0, 0.95), rot=180), "chair": dict(pos=(1.2, 0.2), rot=-15),
                "table": dict(pos=(-1.0, 0.2), rot=15), "left": dict(pos=(-1.8, 0.1)), "right": dict(pos=(2.0, -0.1))},
    "rainy_street": {"center": dict(pos=(-0.3, 0.0)), "puddle": dict(pos=(0.9, -0.3), rot=-10), "door": dict(pos=(0.0, 1.9), rot=180),
                     "lamp": dict(pos=(-2.2, 0.9), rot=20), "left": dict(pos=(-1.8, 0.0)), "right": dict(pos=(2.0, 0.0))},
    "farm": {"center": dict(pos=(-0.2, 0.0)), "barn": dict(pos=(-1.9, 2.2), rot=180), "hay": dict(pos=(0.4, 1.0), rot=-15),
             "trough": dict(pos=(-0.9, 0.35), rot=10), "fence": dict(pos=(0.0, 1.6)), "left": dict(pos=(-1.8, 0.2)),
             "right": dict(pos=(2.0, 0.0))},
    # ---- horror sets (host Sam, ~1.32 m; rot 180 = walking away from the camera)
    "haunted_hallway": {"center": dict(pos=(0.0, 1.4)), "door": dict(pos=(0.75, 4.0), rot=-70), "far": dict(pos=(0.0, 5.6), rot=180),
                        "window": dict(pos=(0.0, 8.6), rot=180), "left": dict(pos=(-0.8, 2.4), rot=40), "right": dict(pos=(0.8, 2.2), rot=-35)},
    "abandoned_house_exterior": {"center": dict(pos=(0.0, -0.2)), "porch": dict(pos=(0.0, 3.4), rot=180), "path": dict(pos=(0.0, 1.4), rot=180),
                                 "gate": dict(pos=(0.0, -1.0)), "left": dict(pos=(-2.0, 0.6), rot=30), "right": dict(pos=(2.2, 0.4), rot=-30)},
    "forest_path": {"center": dict(pos=(0.1, -0.6)), "lantern": dict(pos=(-0.7, 1.4), rot=40), "deeper": dict(pos=(0.3, 3.0), rot=180),
                    "rocks": dict(pos=(0.9, 0.4), rot=-25), "left": dict(pos=(-0.8, -0.2), rot=30), "right": dict(pos=(1.0, -0.4), rot=-30)},
    "old_bedroom": {"center": dict(pos=(-0.3, 0.2)), "bed": dict(pos=(0.6, 0.6), rot=-60), "mirror": dict(pos=(-0.4, 1.3), rot=180),
                    "wardrobe": dict(pos=(-1.6, 0.4), rot=70), "window": dict(pos=(-1.4, 1.2), rot=160), "left": dict(pos=(-1.0, -0.2), rot=20),
                    "right": dict(pos=(0.5, -0.1), rot=-20)},
    "elevator": {"center": dict(pos=(-0.05, 0.3), rot=-15), "doors": dict(pos=(-0.45, 0.0), rot=-90), "corner": dict(pos=(0.45, 0.5), rot=-30),
                 "panel": dict(pos=(-0.5, 0.55), rot=-100)},
    "basement": {"center": dict(pos=(0.0, 0.4)), "stairs": dict(pos=(1.6, 1.0), rot=150), "shelves": dict(pos=(-1.6, 1.4), rot=150),
                 "boiler": dict(pos=(1.1, -0.4), rot=-60), "left": dict(pos=(-1.0, 0.0), rot=25), "right": dict(pos=(0.9, 0.2), rot=-25)},
}


def hide(prefix):
    for o in bpy.context.scene.objects:
        if o.name.startswith(prefix):
            o.hide_render = True; o.hide_viewport = True


# ---------------------------------------------------------------- Bibi
RIG = ("", "_HeadPivot", "_EarPivot.L", "_EarPivot.R", "_ArmPivot.L", "_ArmPivot.R",
       "_Hand.L", "_Hand.R", "_Eye.L", "_Eye.R", "_EyeShine.L", "_EyeShine.R")
LEGS = ("_LegPivot.L", "_LegPivot.R")


def append_host(key="bibi"):
    """Append assets/blender/<key>.blend's host collection. Returns the rig under the generic keys "Bibi", "Bibi_Hand.R"...
    (whatever the host), so every action and prop works for every host."""
    if key not in HOSTS:
        raise ValueError(f"unknown host '{key}' (have: {', '.join(HOSTS)})")
    name, head_z = HOSTS[key]
    with bpy.data.libraries.load(os.path.join(ROOT, "assets", "blender", f"{key}.blend"), link=False) as (src, dst):
        dst.collections = [name]
    coll = dst.collections[0]
    bpy.context.scene.collection.children.link(coll)
    HOST.update(key=key, name=name, head_z=head_z,
                eyes=[o for o in coll.all_objects if o.name.startswith(name + "_Eye")])
    rig = {"Bibi" + suf: bpy.data.objects[name + suf] for suf in RIG}
    ears = set()
    for side in ("L", "R"):
        ears |= {o.name for o in rig[f"Bibi_EarPivot.{side}"].children_recursive}
    HOST["objs"] = [o for o in coll.all_objects if o.type == "MESH"]
    HOST["face"] = [o for o in rig["Bibi_HeadPivot"].children_recursive if o.type == "MESH" and o.name not in ears]
    for suf in LEGS:  # optional leg pivots (Sam): walk / run / hide swing them
        if name + suf in bpy.data.objects:
            rig["Bibi" + suf] = bpy.data.objects[name + suf]
    return rig


def append_bibi():
    return append_host("bibi")


def arm(fwd=0, out=0, inw=0):
    """Arm pose in degrees: fwd = swing forward/up (90 = pointing forward), out = raise sideways
    (90 = horizontal, 160 = up), inw = swing a forward arm in towards the middle."""
    return dict(fwd=fwd, out=out, inw=inw)


REST = arm(4, 8, 0)
UMB = arm(62, 30, 18)  # right paw holding an umbrella handle in front of the shoulder


WALK_SIDE = 1
ROOM = {1: 9.0, -1: 9.0}   # m of free floor on each side of the host (key_bibi): tiptoe stops short of the thing
AIM = None   # key_bibi: arm angles (fwd, out) that point the near paw AT the thing the host uses (reach / point)
FOCUS_INDEX = None   # main: index of the prop the scene's action uses (build.py "subjects" focus)
TARGET = None        # key_bibi: that prop's spec (index, dx, dy, z) in the host's frame
HOST_ACTIONS = []   # the host's stage action(s): a paw-holding grown-up lets go when they need the arms
HAS_UMBRELLA = False  # hop keeps the umbrella arm only when an umbrella is on stage
HOST_PATH = []   # per frame: the host's (dx, dy) from its start spot (walk travel / "to"); a paw-holding grown-up follows it
WALK_TRAVEL = 0.5  # m a walk without "to" travels sideways over WALK_TIME s (key_bibi sets 0 when "to" is given)
WALK_TO_SIDE = 0   # +1 / -1: a walk with "to" goes that way in x (key_bibi): the host turns toward it
WALK_TIME = 2.5    # s: key_bibi sets it to the scene's length (the host keeps walking all through the scene)
WALK_MAX = 1.2     # m: a walk without "to" crosses up to this much of the set (room permitting): visible travel
FOLLOW_K = 0.6     # a walking host: close / medium / full shots follow 60 % of the travel (the set slides past and
                   # the host still moves across the frame); a wide shot stays put and the host crosses it
ACTION_SIDE = 1   # +1 / -1: the side of the host where the thing it uses stands (key_bibi sets it per scene)
KNOCK_TAPS = (0.45, 0.8, 1.15)   # s after "knock" starts: the paw hits the door (engine/build.py adds a knock_soft sfx at each)
READ_ARM, READ_HEAD = 52, 20   # read: arms up to chest height (deg forward over the rest pose), head tipped down
HUG_SMALL = False   # key_bibi: the friend beside the host is smaller than it (not a grown-up): a bend-down hug
BRING_WALK = 1.4    # s "bring" carries the thing over before it holds it out (the thing moves to the friend after it)


def action_pose(name, t):
    """-> dict(armL, armR, head=(rx,ry,rz) deg, bob=m, ear=deg wiggle)."""
    s = math.sin; w = 2 * math.pi
    p = dict(armL=dict(REST), armR=dict(REST), head=(0, 0, 3 * s(w * 0.4 * t)), bob=0.006 * s(w * 0.7 * t), ear=4 * s(w * 0.8 * t),
             legL=0.0, legR=0.0, lean=0.0, tilt=0.0, turn=0.0, travel=0.0, side=ACTION_SIDE,
             room=ROOM.get(ACTION_SIDE, 9.0), aim=AIM)
    # body keys (deg / m): lean = forward towards the camera, tilt = sideways (+ = screen right), turn = yaw (+ = face
    # screen right), travel = sideways step (m); side = +1/-1: where the thing the host uses stands (from the stage)
    sd = ACTION_SIDE; near = "armR" if sd > 0 else "armL"; far = "armL" if sd > 0 else "armR"   # armR is on screen right
    if name == "idle":
        p["armL"]["fwd"] += 4 * s(w * 0.5 * t); p["armR"]["fwd"] += 4 * s(w * 0.5 * t + 1)
    elif name == "wave":   # the paw up beside the head, a little forward so it reads from the front (9:16 too)
        p["armR"] = arm(35, 118 + 20 * s(w * 2.0 * t), -12)
        p["head"] = (0, 6, 4 * s(w * 0.5 * t)); p["smile"] = 0.9
    elif name in ("cheer", "hooray"):
        p["armL"] = arm(15, 140 + 12 * s(w * 2.4 * t)); p["armR"] = arm(15, 140 + 12 * s(w * 2.4 * t + 0.6))
        p["bob"] = 0.045 * abs(s(w * 1.2 * t))
    elif name == "show_paws":  # hold both paws up in front, little giggly shake
        k = 5 * s(w * 3 * t)
        p["armL"] = arm(105 + k, 10, 12); p["armR"] = arm(105 - k, 10, 12)
        p["head"] = (6 * s(w * 1.5 * t), 0, 0); p["bob"] = 0.01 * abs(s(w * 1.5 * t))
    elif name == "wet_hands":  # both paws forward under the water, gentle up/down
        p["armL"] = arm(78 + 5 * s(w * 1.2 * t), 0, 24); p["armR"] = arm(78 + 5 * s(w * 1.2 * t + 0.5), 0, 24)
        p["head"] = (12, 0, 0)
    elif name in ("rub_hands", "wash", "scrub"):  # paws together, alternate up/down = rubbing
        k = 10 * s(w * 3.0 * t)
        p["armL"] = arm(80 + k, 0, 30 + 4 * s(w * 3 * t + 1)); p["armR"] = arm(80 - k, 0, 30 + 4 * s(w * 3 * t))
        p["head"] = (12, 0, 4 * s(w * 0.8 * t)); p["bob"] = 0.006 * s(w * 3 * t)
    elif name == "press_soap":  # right paw pumps the soap, left paw waits cupped
        p["armR"] = arm(70 + 12 * max(0, s(w * 1.6 * t)), 30, 0)
        p["armL"] = arm(78, 0, 28); p["head"] = (10, 0, -8)
    elif name == "pat_dry":  # both paws together, patting up and down
        k = 9 * s(w * 2.6 * t)
        p["armL"] = arm(75 + k, 0, 30); p["armR"] = arm(75 + k, 0, 30); p["head"] = (8, 0, 0)
    elif name in ("eat", "nibble"):
        p["armR"] = arm(125 + 5 * s(w * 3 * t), 0, 38); p["head"] = (6 * s(w * 3 * t), 0, 0)
    elif name == "snack_wave":  # carrot in the right paw, waving with the left
        p["armR"] = arm(62, 0, 22); p["armL"] = arm(10, 150 + 15 * s(w * 2.0 * t))
        p["head"] = (0, -6, 4 * s(w * 0.5 * t))
    elif name == "brush_teeth":
        p["armR"] = arm(118 + 4 * s(w * 5 * t), 0, 42 + 6 * s(w * 5 * t)); p["head"] = (-4, 0, 0)
    elif name == "nod":
        p["head"] = (9 * s(w * 1.5 * t), 0, 0)
    elif name == "point":   # the arm on the thing's side points out at it (sideways: a forward arm hides itself)
        k = min(1.0, t / 0.35); e = k * k * (3 - 2 * k)
        af, ao = (p["aim"]["fwd"], p["aim"]["out"]) if p.get("aim") else (20, 92)   # aimed at the thing
        p[near] = arm(af * e, 8 + (ao - 8) * e + 3 * s(w * 1.2 * t), -6 * e); p[far] = arm(6, 4, 0)
        p["tilt"] = 4 * sd * e; p["turn"] = 14 * sd * e
        p["travel"] = -0.14 * sd * e * max(0.0, min(1.0, (0.75 - p.get("room", 9.0)) / 0.3))   # a step back from a near thing: air between paw and it
        p["head"] = (2, 0, 10 * sd * e)
    elif name == "think":
        p["armR"] = arm(115, 0, 45); p["head"] = (0, 8, 10 * s(w * 0.3 * t))
    elif name == "hello_wave":  # like wave, but the paw stays out to the side and in front of the head (clearly visible)
        p["armR"] = arm(40, 115 + 18 * s(w * 2.0 * t), -15)
        p["head"] = (0, 6, 4 * s(w * 0.5 * t))
    elif name == "arms_up":  # like cheer, but both paws wide in a V in front of the ears (clearly visible), bouncing
        p["armL"] = arm(40, 118 + 12 * s(w * 2.4 * t), -15); p["armR"] = arm(40, 118 + 12 * s(w * 2.4 * t + 0.6), -15)
        p["bob"] = 0.045 * abs(s(w * 1.2 * t))
    elif name == "carry":  # right paw holds something (watering can) low in front, little walk-bounce
        p["armR"] = arm(38 + 3 * s(w * 1.4 * t), 6, 8); p["bob"] = 0.012 * abs(s(w * 1.4 * t))
        p["armL"]["fwd"] += 6 * s(w * 0.7 * t)
    elif name == "pour":  # right paw forward holding the can, gentle tipping; head looks down at the flower
        p["armR"] = arm(84 + 3 * s(w * 0.8 * t), 6, 6); p["head"] = (12, 0, 3 * s(w * 0.4 * t))
    # umbrella poses: the right paw holds the umbrella handle steady (prop 'umbrella' rides on that paw)
    elif name == "umbrella":
        p["armR"] = dict(UMB); p["armL"]["fwd"] += 5 * s(w * 0.5 * t)
        p["head"] = (0, 4 * s(w * 0.4 * t), 5 * s(w * 0.3 * t))
    elif name == "hop":  # umbrella up, little hops (1.5 per second), left paw out for balance
        p["armR"] = dict(UMB) if HAS_UMBRELLA else arm(20, 55 - 10 * s(w * 1.5 * t), 0)
        p["armL"] = arm(20, 55 + 10 * s(w * 1.5 * t), 0)
        p["bob"] = 0.16 * abs(s(w * 0.75 * t)) ** 0.5; p["head"] = (0, 0, 5 * s(w * 0.75 * t))
        p["travel"] = WALK_TRAVEL * WALK_SIDE * min(1.0, t / WALK_TIME)    # hops along, like walk (reads in a still)
        if WALK_TRAVEL:
            p["turn"] = 55 * WALK_SIDE * min(1.0, t / 0.5)
    elif name == "listen":  # umbrella up, head tilted to listen, left paw out to feel the drops
        p["armR"] = dict(UMB); p["armL"] = arm(70, 30 + 4 * s(w * 1.0 * t), -10)
        p["head"] = (-6, 12 + 3 * s(w * 0.6 * t), 6 * s(w * 0.3 * t))
    # ---- actions for the other hosts (work for every host) ----
    elif name == "hug":  # both paws/wings round the tummy (a blanket); with a friend near: steps in and hugs towards it
        k = min(1.0, t / 0.5); e = k * k * (3 - 2 * k); near_room = p.get("room", 9.0)
        if near_room < 1.2 and HUG_SMALL:   # a small friend (frog, duck, puppy...): bend down to it and wrap both
            # arms down round it (owner's review: an upright hug above a small friend's head read as standing)
            p["travel"] = sd * e * max(0.0, min(0.3, near_room - 0.22)); p["turn"] = 38 * sd * e
            p["tilt"] = 16 * sd * e; p["lean"] = 14 * e; p["bob"] = -0.04 * e
            p["armL"] = arm(38 + 6 * s(w * 0.8 * t), 18 * e, 52 * e); p["armR"] = arm(38 + 6 * s(w * 0.8 * t), 18 * e, 52 * e)
        elif near_room < 1.2:     # a friend / thing stands beside the host: lean and turn into the hug
            p["travel"] = sd * e * max(0.0, min(0.25, near_room - 0.3)); p["turn"] = 30 * sd * e; p["tilt"] = 6 * sd * e
            p["armL"] = arm(70, 25 * e, 40); p["armR"] = arm(70, 25 * e, 40)
        else:
            p["armL"] = arm(62, 0, 46); p["armR"] = arm(62, 0, 46)
        p["head"] = (4, 8 * sd * e + 5 * s(w * 0.3 * t), 4 * s(w * 0.3 * t)); p["smile"] = 0.55 + 0.6 * e; p["squint"] = 0.5 * e
    elif name == "knock":  # turns to the door beside it and taps it three times with the near paw, then listens
        k = min(1.0, t / 0.3); e = k * k * (3 - 2 * k)
        tap = sum(max(0.0, 1.0 - abs(t - tt) / 0.09) for tt in KNOCK_TAPS)      # 0..1 spike at each knock
        p["turn"] = 60 * sd * e; p["travel"] = sd * e * max(0.0, min(0.2, p.get("room", 9.0) - 0.42))
        p[near] = arm(62 * e + 22 * tap, 10 + 20 * e, -8 * e); p[far] = arm(8, 6, 0)
        p["head"] = (3, 10 * sd * e * (1.0 if t > KNOCK_TAPS[-1] + 0.2 else 0.3), 12 * sd * e)   # listens after the taps
        p["lean"] = 3 * tap
    elif name in ("giggle", "laugh"):  # happy body bounce, big smile, squeezed eyes; giggle = paws to the mouth
        big = name == "laugh"; f_ = 2.6 if big else 3.4; b = abs(s(w * f_ / 2 * t))
        p["bob"] = (0.035 if big else 0.022) * b
        p["tilt"] = (7 if big else 4) * s(w * f_ / 4 * t); p["head"] = ((-14 if big else -4) + 4 * b, 6 * s(w * f_ / 4 * t), 0)
        if big:     # paws on the tummy, head back
            p["armL"] = arm(48, 6, 44 + 6 * b); p["armR"] = arm(48, 6, 44 + 6 * b)
        else:       # paws up in front of the mouth, little shoulders shake
            p["armL"] = arm(118 + 4 * b, 4, 40); p["armR"] = arm(118 + 4 * b, 4, 40)
        k = min(1.0, t / 0.25); p["smile"] = (1.25 if big else 1.1) * k; p["squint"] = (0.85 if big else 0.65) * k
    elif name == "smile":  # the face changes clearly: small mouth -> big grin, cheeks round up, a happy head tilt
        k = max(0.0, min(1.0, (t - 0.15) / 0.5)); e = k * k * (3 - 2 * k)
        p["smile"] = 0.15 + 1.1 * e; p["squint"] = 0.45 * e
        p["head"] = (-3 * e, 9 * e, 2 * s(w * 0.4 * t)); p["bob"] = 0.012 * e * abs(s(w * 0.8 * t))
        p["armL"] = arm(12 + 8 * e, 14, 10 * e); p["armR"] = arm(12 + 8 * e, 14, 10 * e)
    elif name == "bring":  # carries what is in its right paw over to the friend beside it, then holds it out to them
        k = min(1.0, t / BRING_WALK); e = k * k * (3 - 2 * k)
        g = max(0.0, min(1.0, (t - BRING_WALK) / 0.4)); eg = g * g * (3 - 2 * g)
        p["travel"] = sd * e * max(0.0, min(0.45, p.get("room", 9.0) - 0.4))
        p["turn"] = sd * (40 * min(1.0, t / 0.4) * (1 - eg) + 20 * eg)
        p["bob"] = 0.014 * abs(s(w * 1.4 * t)) * (1 - eg); p["tilt"] = 4 * s(w * 0.7 * t) * (1 - eg)
        p["armR"] = arm(40 + 48 * eg, 6, (-18 if sd > 0 else 22) * eg + 8 * (1 - eg)); p["armL"] = arm(8, 10, 0)
        p["head"] = (4 * eg, 0, 10 * sd); p["smile"] = 0.55 + 0.4 * eg
    elif name == "yawn":  # big sleepy stretch: arms up, head back, then down again (one 3 s cycle)
        k = max(0.0, s(math.pi * min(1.0, (t % 3.0) / 2.2)))
        p["armL"] = arm(20, 30 + 120 * k, 0); p["armR"] = arm(20, 30 + 120 * k, 0); p["head"] = (-14 * k, 0, 0)
    elif name == "sleepy_sway":  # slow side-to-side sway, head nodding a little
        p["head"] = (6 + 3 * s(w * 0.25 * t), 0, 8 * s(w * 0.2 * t)); p["bob"] = 0.004 * s(w * 0.25 * t)
        p["armL"] = arm(50, 0, 40); p["armR"] = arm(50, 0, 40)
    elif name == "flap":  # quick little wing flaps out to the sides (birds), small hop
        k = 30 * s(w * 3.0 * t)
        p["armL"] = arm(5, 70 + k); p["armR"] = arm(5, 70 + k); p["bob"] = 0.02 * abs(s(w * 1.5 * t))
    elif name == "dance":  # sway and bounce to the beat, arms out
        b = s(w * 0.7 * t)                          # whole-body sway + twist, one paw up / one down: reads in a still
        p["armL"] = arm(20, 60 + 70 * max(0.0, b)); p["armR"] = arm(20, 60 + 70 * max(0.0, -b))
        p["head"] = (0, 10 * b, 8 * b); p["bob"] = 0.05 * abs(s(w * 1.4 * t))
        p["tilt"] = 13 * b; p["turn"] = 20 * b
    elif name == "clap":  # paws meet in front, two claps a second
        k = 18 * (0.5 + 0.5 * s(w * 2.0 * t))
        p["armL"] = arm(85, 0, 24 + k); p["armR"] = arm(85, 0, 24 + k); p["bob"] = 0.01 * abs(s(w * 2.0 * t))
        p["smile"] = 1.0; p["squint"] = 0.35
    elif name == "look_far":  # right paw shading the eyes, looking out and slowly turning
        p["armR"] = arm(130, 25, 55); p["head"] = (-6, 0, 18 * s(w * 0.2 * t))
    elif name == "explain":  # teacher gesture: the paw on the friend's side out towards them, little beats; nodding
        # the paw on the friend's side opens out towards them with little beats; body and head turn to the friend
        p[near] = arm(45 + 12 * s(w * 1.2 * t), 70 + 8 * s(w * 1.2 * t), 0); p[far] = arm(30, 10, 20)
        p["turn"] = 24 * sd; p["head"] = (5 * s(w * 1.0 * t), 6 * sd, 14 * sd + 4 * s(w * 0.4 * t))
    elif name == "read":  # holds the note / book UP at chest-to-face height, facing the camera, and reads it
        # (owner's review: a note held low at the tummy, its picture small, did not read as reading). Both paws come
        # up in front of the chest in ~0.4 s; the head tips down a little so the eyes look into it, with a slow
        # reading sway; the thing itself stays below the face (the face is never covered)
        k = min(1.0, t / 0.3); e = 0.6 + 0.4 * k * k * (3 - 2 * k)     # paws already half up: no swing from the knee
        p["armL"] = arm(18 + READ_ARM * e, 6, 42 * e); p["armR"] = arm(18 + READ_ARM * e, 6, 42 * e)
        p["head"] = (READ_HEAD * e + 2 * s(w * 0.3 * t), 0, 5 * s(w * 0.25 * t)); p["tilt"] = 2 * s(w * 0.25 * t)
    # ---- horror actions (Sam; they work for every host, the legs only where the host has leg pivots)
    elif name in ("walk", "run"):  # stride in place (the scene moves the host with "to"); torch forward
        f_ = 0.9 if name == "walk" else 1.6; k = s(w * f_ * t); amp = 22 if name == "walk" else 38
        p["legL"], p["legR"] = amp * k, -amp * k
        p["armL"] = arm(4 - amp * 0.6 * k, 8); p["armR"] = arm(60 + 4 * k, 6, 6) if name == "walk" else arm(10 + amp * 0.6 * k, 10)
        p["bob"] = (0.03 if name == "walk" else 0.045) * abs(s(w * f_ * t)); p["head"] = (2, 0, 4 * s(w * 0.25 * t))
        p["tilt"] = 5 * k; p["lean"] = 4 if name == "walk" else 9   # a side-to-side waddle: walking reads in a still
        r_ = min(1.0, t / WALK_TIME)
        p["travel"] = WALK_TRAVEL * WALK_SIDE * r_     # without "to" the host still visibly moves (Bibi has no legs to stride)
        if WALK_TRAVEL or WALK_TO_SIDE:   # three-quarter view toward where she walks (with "to" too)
            p["turn"] = 55 * (WALK_TO_SIDE or WALK_SIDE) * min(1.0, t / 0.5)
    elif name == "look_around":  # torch up, head sweeps slowly left and right
        p["armR"] = arm(62, 6, 6); p["head"] = (-4, 0, 45 * s(w * 0.22 * t))
    elif name == "hold_torch":  # torch held out forward, small handheld wobble, breathing
        p["armR"] = arm(74 + 2 * s(w * 0.9 * t), 6 + 2 * s(w * 0.6 * t), 6); p["head"] = (3, 0, 5 * s(w * 0.15 * t))
    elif name == "open_door":  # left hand reaches forward and pushes, then holds; torch arm ready
        k = min(1.0, t / 1.2); e = k * k * (3 - 2 * k)
        p["armL"] = arm(20 + 65 * e, 10, 10 * e); p["armR"] = arm(55, 8, 6); p["head"] = (4 * e, 0, -4)
    elif name == "freeze":  # stops dead: stiff, tiny tremble, eyes ahead
        tr = 0.6 * s(w * 9 * t); p["armR"] = arm(66 + tr, 6, 6); p["armL"] = arm(6, 12 + tr)
        p["head"] = (-3, 0, 0); p["bob"] = 0.0
    elif name == "hide":  # sits down hugging the knees, peeks over them (needs leg pivots to read well)
        p["legL"] = p["legR"] = 82; p["bob"] = -0.5; p["armL"] = arm(70, 0, 42); p["armR"] = arm(70, 0, 42)
        p["head"] = (8 + 4 * s(w * 0.3 * t), 0, 12 * s(w * 0.2 * t))
    elif name == "gasp":  # quick startle: hands up to the chest, head back, a small hop back, then still
        k = min(1.0, t / 0.35); e = k * k * (3 - 2 * k)
        p["armL"] = arm(20 + 85 * e, 0, 40 * e); p["armR"] = arm(20 + 60 * e, 10, 20 * e)
        p["head"] = (-12 * e, 0, 0); p["bob"] = 0.03 * s(math.pi * min(1.0, t / 0.4))
    elif name in ADDON_ACTIONS:  # engine/addons/3d/<name>.py with KIND = "action"
        p = ADDON_ACTIONS[name].pose(t, p, arm) or p
    else:
        raise ValueError(f"unknown action '{name}'")
    return p


ACTIONS = ["idle", "wave", "cheer", "show_paws", "wet_hands", "rub_hands", "press_soap", "pat_dry",
           "eat", "snack_wave", "brush_teeth", "nod", "point", "think", "hello_wave", "arms_up", "carry", "pour", "umbrella", "hop", "listen",
           "hug", "yawn", "sleepy_sway", "flap", "dance", "clap", "look_far", "explain", "read",
           "walk", "look_around", "hold_torch", "open_door", "freeze", "run", "hide", "gasp",
           "knock", "giggle", "laugh", "smile", "bring"]


def action_at(acts, t):
    """acts: "name" or [{"action": name, "at": seconds}, ...]; 0.35 s crossfade between actions."""
    if isinstance(acts, str):
        return action_pose(acts, t)
    acts = sorted(acts, key=lambda a: a.get("at", 0))
    cur = max([a for a in acts if a.get("at", 0) <= t] or acts[:1], key=lambda a: a.get("at", 0))
    i = acts.index(cur); p = action_pose(cur["action"], t)
    k = (t - cur.get("at", 0)) / 0.35
    if i > 0 and k < 1:
        q = action_pose(acts[i - 1]["action"], t); e = k * k * (3 - 2 * k)
        mix = lambda a, b: a + (b - a) * e
        for side in ("armL", "armR"):
            p[side] = {key: mix(q[side][key], p[side][key]) for key in p[side]}
        p["head"] = tuple(mix(a, b) for a, b in zip(q["head"], p["head"]))
        p["bob"] = mix(q["bob"], p["bob"])
        p["legL"] = mix(q.get("legL", 0), p.get("legL", 0)); p["legR"] = mix(q.get("legR", 0), p.get("legR", 0))
        for key in ("lean", "tilt", "turn", "travel"):
            p[key] = mix(q.get(key, 0.0), p.get(key, 0.0))
    return p


def key_bibi(B, spot, stage, n, fps):
    root = B["Bibi"]
    x, y = stage.get("bibi", {}).get("pos", spot["pos"])
    rot = stage.get("bibi", {}).get("rot", spot.get("rot", 0)); lift = spot.get("lift", 0.0)
    acts = stage.get("bibi", {}).get("action", "idle")
    to = stage.get("bibi", {}).get("to")            # optional [x, y]: the host walks there over the scene
    global ACTION_SIDE, WALK_TRAVEL, WALK_SIDE, HAS_UMBRELLA, WALK_TIME, WALK_TO_SIDE
    WALK_TIME = max(2.0, n / fps - 0.2)
    _to = stage.get("bibi", {}).get("to"); _p0 = stage.get("bibi", {}).get("pos", spot["pos"])
    WALK_TO_SIDE = (1 if _to[0] > _p0[0] else -1) if _to and abs(_to[0] - _p0[0]) > 0.2 else 0   # actions lean / reach / point towards the thing beside the host
    HOST_ACTIONS[:] = [acts] if isinstance(acts, str) else [a.get("action") if isinstance(a, dict) else a for a in (acts or [])]
    HAS_UMBRELLA = any((pr if isinstance(pr, str) else pr.get("name")) == "umbrella" for pr in stage.get("props", []))
    ACTION_SIDE = 1
    # a walk without "to" goes toward the side with more room and stops ~0.4 m short of whoever stands there
    room = {1: 9.0, -1: 9.0}
    for pr in stage.get("props", []):
        pr = {"name": pr} if isinstance(pr, str) else pr
        if pr.get("place") in ("hand", "paws", "wall") or pr.get("name") in ("rain", "sparkles", "floating_stars") \
                or pr.get("move") == "hold_paw":
            continue
        dxv = float(pr.get("dx", 0.0) or 0.0)
        if abs(dxv) > 0.05:
            sgn = 1 if dxv > 0 else -1   # a grown-up is wide: keep 0.2 m more distance
            room[sgn] = min(room[sgn], abs(dxv) - (0.2 if pr.get("name") == "grownup" else 0.0))
    WALK_SIDE = 1 if room[1] >= room[-1] else -1
    global HUG_SMALL
    _near = sorted([pr for pr in stage.get("props", []) if isinstance(pr, dict) and isinstance(pr.get("dx"), (int, float))
                    and pr.get("place") not in ("hand", "paws", "wall")], key=lambda pr: abs(float(pr["dx"])))
    HUG_SMALL = bool(_near) and _near[0].get("name") != "grownup"
    ROOM.clear(); ROOM.update(room)
    hp = next((float(pr.get("dx", 0.5) or 0.5) for pr in stage.get("props", [])
               if isinstance(pr, dict) and pr.get("move") == "hold_paw"), None)
    if hp is not None and room[-1 if hp > 0 else 1] >= 0.55:
        WALK_SIDE = -1 if hp > 0 else 1        # paw in paw: the child leads, the grown-up follows behind
    WALK_TRAVEL = 0.0 if to else max(0.15, min(WALK_MAX, room[WALK_SIDE] - 0.4))
    global AIM, TARGET
    AIM = TARGET = None
    cands = []
    for pi, pr in enumerate(stage.get("props", [])):
        pr = {"name": pr} if isinstance(pr, str) else pr
        if pr.get("place") in ("hand", "paws", "wall") or pr.get("name") in ("grownup", "rain", "sparkles", "floating_stars") \
                or pr.get("pos") or pr.get("name") in IN_PAW:
            continue
        dxv = float(pr.get("dx", 0.0) or 0.0)
        if abs(dxv) > 0.05:
            cands.append((pi, pr, dxv))
    if cands:   # the thing the action uses (build.py marks it "focus"), else the first thing beside the host
        pi, pr, dxv = next((c for c in cands if c[0] == FOCUS_INDEX), cands[0])
        ACTION_SIDE = 1 if dxv > 0 else -1
        z = pr.get("z") if isinstance(pr.get("z"), (int, float)) else (0.55 if pr.get("place") == "table" else 0.12)
        TARGET = dict(index=pi, dx=dxv, dy=float(pr.get("dy", 0.0) or 0.0), z=float(z))
        try:   # shoulder in the host's frame, at rest
            root.location = (x, y, lift); root.rotation_euler = (0, 0, D(rot)); bpy.context.view_layer.update()
            side = "R" if ACTION_SIDE > 0 else "L"
            d = B[f"Bibi_ArmPivot.{side}"].matrix_world.translation - root.matrix_world.translation
            a = -D(rot); lx = d.x * math.cos(a) - d.y * math.sin(a)
            lat = abs(TARGET["dx"]) - abs(lx); fwd_m = max(0.0, -TARGET["dy"]); vert = TARGET["z"] - (d.z + lift)
            elev = math.degrees(math.atan2(vert, max(0.05, math.hypot(max(lat, 0.05), fwd_m))))
            AIM = dict(out=max(30.0, min(115.0, 90.0 + elev)),
                       fwd=max(0.0, min(45.0, 0.7 * math.degrees(math.atan2(fwd_m, max(lat, 0.05))))))
        except Exception as e:
            print(f"AIM_FAILED {e}", flush=True)
    HOST_PATH.clear()
    for f in range(1, n + 1):
        t = (f - 1) / fps
        t_act = t + (1.0 if SCENE_ID == 1 and START_NOW & set(HOST_ACTIONS) else 0.0)   # scene 1: no ease-in
        p = action_at(acts, t_act)
        k = (f - 1) / max(1, n - 1)
        px, py = (x + (to[0] - x) * k, y + (to[1] - y) * k) if to else (x, y)
        root.location = (px + p.get("travel", 0.0), py, lift + p["bob"])
        HOST_PATH.append((px + p.get("travel", 0.0) - x, py - y))
        root.rotation_euler = (D(p.get("lean", 0.0)), D(p.get("tilt", 0.0)), D(rot + p.get("turn", 0.0)))
        for side in ("L", "R"):
            lp = B.get(f"Bibi_LegPivot.{side}")
            if lp is not None:
                lp.rotation_euler = (-D(p.get("leg" + side, 0)), 0, 0); lp.keyframe_insert("rotation_euler", frame=f)
        root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
        for side, sign in (("L", -1), ("R", 1)):
            a = p["arm" + side]; piv = B[f"Bibi_ArmPivot.{side}"]
            piv.rotation_euler = (-D(a["fwd"]), -sign * D(a["out"]), -sign * D(a["inw"]))
            piv.keyframe_insert("rotation_euler", frame=f)
            ear = B[f"Bibi_EarPivot.{side}"]
            ear.rotation_euler = (D(p["ear"] * 0.5), D(sign * (10 + p["ear"])), 0)
            ear.keyframe_insert("rotation_euler", frame=f)
        hp = B["Bibi_HeadPivot"]; hp.rotation_euler = tuple(D(v) for v in p["head"]); hp.keyframe_insert("rotation_euler", frame=f)
        blink = (t % 3.3) > 3.3 - 0.13
        sq = float(p.get("squint", 0.0) or 0.0)      # happy eyes (giggle / laugh / smile): squeezed, never closed
        for ob in HOST["eyes"] or [B[n] for n in ("Bibi_Eye.L", "Bibi_Eye.R", "Bibi_EyeShine.L", "Bibi_EyeShine.R")]:
            ob.scale = (1, 1, 0.12 if blink else 1.0 - 0.45 * sq); ob.keyframe_insert("scale", frame=f)
        FACE_KEYS.append((f, p.get("smile")))
    key_face(FACE_KEYS)
    return Vector((x, y, lift))


FACE_KEYS = []   # per frame (frame, smile or None): key_bibi -> key_face


def key_face(keys):
    """Smile channel (actions smile / giggle / laugh / hug / clap / bring set p["smile"]: 0 = small closed mouth as
    modelled, 1 = big open grin): a little open-mouth grin is added under the host's nose / beak (parented to the head)
    and grows with it; the cheeks round up. The .blend is untouched (objects added at render time only) and scenes
    whose action does not use the face keep the modelled look exactly."""
    if not any(s is not None for _, s in keys):
        keys.clear(); return
    nm = HOST.get("name", "Bibi")
    head = bpy.data.objects.get(f"{nm}_Head"); piv = bpy.data.objects.get(f"{nm}_HeadPivot")
    cheeks = [o for o in (bpy.data.objects.get(f"{nm}_Cheek.{s}") for s in "LR") if o]
    base = {o.name: tuple(o.scale) for o in cheeks}
    grin = None
    if head is not None and piv is not None:
        bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
        inv = piv.matrix_world.inverted()
        hc = inv @ head.matrix_world.translation; hd = head.dimensions
        nose = next((o for o in piv.children_recursive if o.type == "MESH" and ("Nose" in o.name or "Beak" in o.name)), None)
        if nose is not None:
            nc = inv @ nose.matrix_world.translation; top = nc.z - nose.dimensions.z / 2 - 0.006
        else:
            top = hc.z - 0.28 * hd.z
        wdt = max(0.055, min(0.09, hd.x * 0.175)); hgt = wdt * 0.62
        zc = top - hgt / 2
        u = max(0.0, 1.0 - ((zc - hc.z) / (hd.z / 2)) ** 2)
        yf = hc.y - (hd.y / 2) * math.sqrt(u) - 0.004            # on the front of the (ellipsoid) face
        try:   # the real face surface (a muzzle sticks out): first host mesh hit from the front, teeth ignored
            mw = piv.matrix_world; dg = bpy.context.evaluated_depsgraph_get()
            hits = []
            for o in piv.children_recursive:
                if o.type != "MESH" or "Tooth" in o.name or "Eye" in o.name:
                    continue
                mi = o.matrix_world.inverted()
                org = mi @ (mw @ Vector((0, hc.y - 1.0, zc))); dst_ = mi @ (mw @ Vector((0, hc.y + 1.0, zc)))
                ok_, loc_, _, _ = o.ray_cast(org, (dst_ - org).normalized())
                if ok_:
                    hits.append((mw.inverted() @ (o.matrix_world @ loc_)).y)
            if hits:
                yf = min(hits) - 0.003
        except Exception as e:
            print(f"GRIN_RAY_FAILED {e}", flush=True)
        pts = [(x_, -abs(z_)) for x_, z_ in [(wdt / 2 * math.cos(math.pi * i / 16), hgt * math.sin(math.pi * i / 16)) for i in range(17)]]
        col = _coll()
        mouth_m = C.mat("Prop_GrinMouth", (110, 45, 60), 0.6, 0.1); tongue_m = C.mat("Prop_GrinTongue", (255, 130, 150), 0.6, 0.1)
        grin = C.empty("Prop_GrinRoot", col, (0, yf, top), parent=piv)
        grin.rotation_euler = (math.atan2(-(zc - hc.z) * (hd.y / hd.z), max(0.05, hd.y / 2)) * 0.6, 0, 0)

        def flat(name, pp, m, y):
            n_ = len(pp); verts = [(x_, y - 0.002, z_) for x_, z_ in pp] + [(x_, y + 0.002, z_) for x_, z_ in pp]
            faces = [list(range(n_)), list(range(2 * n_ - 1, n_ - 1, -1))] + [[i, i + n_, (i + 1) % n_ + n_, (i + 1) % n_] for i in range(n_)]
            me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.materials.append(m)
            ob = bpy.data.objects.new(name, me); col.objects.link(ob); ob.parent = grin; return ob
        flat("Prop_GrinMouth", pts, mouth_m, 0.0)
        flat("Prop_GrinTongue", [(x_ * 0.55, z_ * 0.5 - hgt * 0.42) for x_, z_ in pts], tongue_m, -0.003)
        for o in grin.children:
            o.visible_shadow = False
    for f, s in keys:
        s = 0.55 if s is None else max(0.0, min(1.4, float(s)))   # 0.55 ~ the modelled smile
        if grin is not None:
            g = max(0.0, min(1.0, (s - 0.6) / 0.45)); g = g * g * (3 - 2 * g)
            grin.scale = (max(0.001, 0.4 + 0.6 * g) if g > 0 else 0.001, 1, max(0.001, g)); grin.keyframe_insert("scale", frame=f)
        for o in cheeks:
            bx, by, bz = base[o.name]; k = 0.85 + 0.4 * s
            o.scale = (bx * k, by * k, bz * k); o.keyframe_insert("scale", frame=f)
    keys.clear()


# ---------------------------------------------------------------- props
def _coll():
    c = bpy.data.collections.get("Stage_Props")
    if not c:
        c = bpy.data.collections.new("Stage_Props"); bpy.context.scene.collection.children.link(c)
    return c


def _attach(ob, hand, offset):
    ob.parent = hand; ob.location = offset
    return ob


def prop_mud_paws(B, ctx, spec):
    m = C.mat("Prop_Mud", (150, 104, 70), 0.4, 0.3); out = []
    for side in ("L", "R"):
        for i, (dx, dy, dz, r) in enumerate(((-0.012, -0.03, 0.01, 0.018), (0.015, -0.032, -0.008, 0.015), (0.0, -0.028, -0.022, 0.012))):
            out.append(_attach(C.ellipsoid(f"Prop_Mud.{side}{i}", _coll(), (r, r * 0.6, r), m, seg=8, rings=4), B[f"Bibi_Hand.{side}"], (dx, dy, dz)))
    return out


def prop_soap_blob(B, ctx, spec):
    m = C.mat("Prop_SoapBlob", (255, 150, 200), 0.3, 0.4)
    return [_attach(C.ellipsoid("Prop_SoapBlob", _coll(), (0.025, 0.022, 0.016), m, seg=10, rings=5, outline=0.003), B["Bibi_Hand.L"], (0.0, -0.01, 0.035))]


def prop_foam(B, ctx, spec):
    m = C.mat("Prop_Foam", (255, 255, 255), 0.5, 0.2, emit=0.15); out = []
    for side in ("L", "R"):
        for i, (dx, dy, dz, r) in enumerate(((0, -0.02, 0.025, 0.026), (0.025, -0.01, 0.0, 0.02), (-0.022, -0.015, -0.01, 0.022), (0, -0.035, -0.02, 0.018))):
            out.append(_attach(C.ellipsoid(f"Prop_Foam.{side}{i}", _coll(), (r, r, r), m, seg=8, rings=4), B[f"Bibi_Hand.{side}"], (dx, dy, dz)))
    return out


def prop_bubbles(B, ctx, spec):
    """Bubbles rising from between the hands (world space, keyed per frame)."""
    m = C.mat("Prop_Bubble", (225, 245, 255), 0.05, 0.6, emit=0.25); out = []
    hands = ctx["hands_mid"]
    for i in range(10):
        r = 0.018 + 0.012 * (i % 3)
        b = C.ellipsoid(f"Prop_Bubble{i}", _coll(), (r, r, r), m, seg=10, rings=5); out.append(b)
        ph = i / 10; side = -1 if i % 2 else 1
        for f in range(1, ctx["n"] + 1, 2):
            t = (f - 1) / ctx["fps"]; k = (t * 0.45 + ph) % 1
            b.location = hands + Vector((side * (0.16 + 0.28 * k) + 0.03 * math.sin(t * 3 + i), -0.08 - 0.05 * k, 0.02 + 0.5 * k))
            s = min(1.0, k * 6) * (1 - max(0, k - 0.85) / 0.15)
            b.scale = (s, s, s)
            b.keyframe_insert("location", frame=f); b.keyframe_insert("scale", frame=f)
    return out


def prop_water(B, ctx, spec):
    """Water stream from the bathroom tap into the basin, with falling drops."""
    noz = bpy.data.objects.get("Bath_TapNozzle"); inside = bpy.data.objects.get("Bath_BowlInside")
    if not noz or not inside:
        raise RuntimeError("prop 'water' needs the bathroom set")
    top = noz.matrix_world.translation - Vector((0, 0, 0.025)); bot = Vector((top.x, top.y, inside.matrix_world.translation.z))
    m = C.mat("Prop_Water", (110, 190, 250), 0.05, 0.6, emit=0.35)
    out = [C.limb("Prop_WaterStream", _coll(), top, bot, 0.011, m, seg=10)]
    for i in range(5):
        d = C.ellipsoid(f"Prop_WaterDrop{i}", _coll(), (0.012, 0.012, 0.016), m, seg=8, rings=4); out.append(d)
        for f in range(1, ctx["n"] + 1, 2):
            t = (f - 1) / ctx["fps"]; k = (t * 2.2 + i / 5) % 1
            d.location = bot + Vector((0.07 * math.cos(i * 1.3) * k, 0.07 * math.sin(i * 1.3) * k, 0.06 * math.sin(k * math.pi)))
            d.keyframe_insert("location", frame=f)
    return out


def prop_towel_in_hands(B, ctx, spec):
    hide("Bath_Towel")  # the towel leaves the rail
    m = C.mat("Prop_Towel", (255, 200, 90), 0.9, 0.05)
    t = C.box("Prop_Towel", _coll(), (0.2, 0.03, 0.16), m, bevel=0.02, outline=0.006)
    return [_attach(t, B["Bibi_Hand.R"], (-0.06, -0.035, 0.0))]


def prop_carrot(B, ctx, spec):
    o = C.mat("Prop_Carrot", (255, 150, 60), 0.6, 0.1); g = C.mat("Prop_CarrotTop", (100, 190, 90), 0.7, 0.1)
    body = C.cylinder("Prop_Carrot", _coll(), 0.028, 0.16, o, seg=10, r2=0.004, outline=0.004)
    _attach(body, B["Bibi_Hand.R"], (0, -0.02, -0.04)); body.rotation_euler = (D(180), 0, 0)
    out = [body]
    for i, a in enumerate((-25, 0, 25)):
        leaf = C.ellipsoid(f"Prop_CarrotLeaf{i}", _coll(), (0.01, 0.01, 0.04), g, seg=8, rings=4, outline=0.003)
        out.append(_attach(leaf, B["Bibi_Hand.R"], (0.012 * math.sin(D(a)), -0.02, 0.07))); leaf.rotation_euler = (0, D(a), 0)
    return out


def prop_toothbrush(B, ctx, spec):
    h = C.mat("Prop_Brush", (255, 120, 90), 0.4, 0.3); b = C.mat("Prop_Bristle", (120, 220, 235), 0.6, 0.2)
    hand = B["Bibi_Hand.R"]
    stick = _attach(C.cylinder("Prop_BrushHandle", _coll(), 0.009, 0.16, h, seg=8, outline=0.003), hand, (-0.05, -0.02, 0.03))
    stick.rotation_euler = (0, D(-70), 0)
    head = _attach(C.box("Prop_BrushHead", _coll(), (0.03, 0.02, 0.018), b, bevel=0.005, outline=0.003), hand, (-0.12, -0.025, 0.055))
    return [stick, head]


def prop_brush(B, ctx, spec):
    """Big, clearly visible toothbrush keyed per frame in world space (instead of riding inside the paw).
    mode "mouth" (default): brush head just in front of Bibi's teeth, handle running out through the right paw
    (use with action brush_teeth). mode "hold": held beside the right paw, bristles up, head towards
    `offset` (world m from the paw, default left/front/up). "paste": true adds a pea-sized dot of toothpaste
    on the bristles (optional "paste_from" seconds)."""
    mode = spec.get("mode", "mouth")
    hm = C.mat("Prop_Brush", (255, 120, 90), 0.4, 0.3); bm = C.mat("Prop_Bristle", (120, 220, 235), 0.6, 0.2)
    rig = bpy.data.objects.new("Prop_BrushRig", None); _coll().objects.link(rig); rig.rotation_mode = "QUATERNION"
    out = [C.cylinder("Prop_BrushHandle", _coll(), 0.011, 0.2, hm, loc=(0.11, 0, 0), rot=(0, D(90), 0), seg=10, outline=0.004, parent=rig),
           C.box("Prop_BrushBack", _coll(), (0.06, 0.016, 0.026), hm, loc=(0.0, -0.004, 0), bevel=0.005, outline=0.004, parent=rig),
           C.box("Prop_BrushBristles", _coll(), (0.05, 0.02, 0.022), bm, loc=(0.0, 0.014, 0), bevel=0.003, outline=0.003, parent=rig)]
    for o in out:  # make sure the local offsets are relative to the rig
        o.matrix_parent_inverse.identity()
    out[0].location = (0.11, 0, 0); out[1].location = (0.0, -0.004, 0); out[2].location = (0.0, 0.014, 0)
    if spec.get("paste"):
        pm = C.mat("Prop_Paste", (140, 235, 200), 0.4, 0.3, emit=0.1)
        dot = C.ellipsoid("Prop_BrushPaste", _coll(), (0.02, 0.014, 0.014), pm, seg=10, rings=5, outline=0.003, parent=rig)
        dot.matrix_parent_inverse.identity(); dot.location = (0.0, 0.032, 0)
        visibility([dot], {"from": spec.get("paste_from")}, ctx["fps"])
    sc = bpy.context.scene; hand = B["Bibi_Hand.R"]; tl, tr = bpy.data.objects["Bibi_Tooth.L"], bpy.data.objects["Bibi_Tooth.R"]
    off = Vector(spec.get("offset", (-0.15, -0.06, 0.07)))
    pts = []
    for f in range(1, ctx["n"] + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        pts.append((hand.matrix_world.translation.copy(), (tl.matrix_world.translation + tr.matrix_world.translation) / 2))
    mean = sum((h for h, _ in pts), Vector((0, 0, 0))) / len(pts)
    for f, (h, teeth) in enumerate(pts, 1):
        if mode == "mouth":
            head = teeth + Vector((0.0, -0.035, 0.0)) + (h - mean) * 0.8
            rig.location = head; rig.rotation_quaternion = (h - head).to_track_quat("X", "Z")  # bristles (+y) face the teeth
        else:
            head = h + off
            rig.location = head; rig.rotation_quaternion = (h - head).to_track_quat("X", "Y")  # bristles (+y) face up
        rig.keyframe_insert("location", frame=f); rig.keyframe_insert("rotation_quaternion", frame=f)
    return out


def prop_spit_foam(B, ctx, spec):
    """Little white toothpaste-foam drops falling from Bibi's mouth into the bathroom basin (spitting).
    Use "from"/"until" to time it."""
    inside = bpy.data.objects.get("Bath_BowlInside")
    if not inside:
        raise RuntimeError("prop 'spit_foam' needs the bathroom set")
    sc = bpy.context.scene; tl, tr = bpy.data.objects["Bibi_Tooth.L"], bpy.data.objects["Bibi_Tooth.R"]
    m = C.mat("Prop_SpitFoam", (255, 255, 255), 0.5, 0.2, emit=0.15); out = []
    t0 = spec.get("from", 0.0)
    mouths = []
    for f in range(1, ctx["n"] + 1, 2):
        sc.frame_set(f); bpy.context.view_layer.update()
        mouths.append((tl.matrix_world.translation + tr.matrix_world.translation) / 2 + Vector((0, -0.03, -0.03)))
    bowl_z = inside.matrix_world.translation.z
    for i in range(6):
        r = 0.016 + 0.006 * (i % 3)
        d = C.ellipsoid(f"Prop_SpitFoam{i}", _coll(), (r, r, r), m, seg=8, rings=4); out.append(d)
        for j, f in enumerate(range(1, ctx["n"] + 1, 2)):
            t = (f - 1) / ctx["fps"]; k = (max(0.0, t - t0) * 1.4 + i / 6) % 1
            a = mouths[j]
            d.location = Vector((a.x + 0.03 * math.sin(i * 2.1), a.y - 0.02 * k, a.z + (bowl_z - a.z) * k * k))
            d.keyframe_insert("location", frame=f)
    return out


def prop_sparkles(B, ctx, spec):
    m = C.mat("Prop_Sparkle", (255, 230, 90), 0.4, 0.1, emit=1.5); out = []
    c = Vector(spec["at"]) if spec.get("at") else ctx["hands_mid"]  # optional "at": [x, y, z] world centre
    for i in range(7):
        a = i / 7 * 2 * math.pi
        s = C.box(f"Prop_Sparkle{i}", _coll(), (0.05, 0.004, 0.012), m); s2 = C.box(f"Prop_Sparkle{i}b", _coll(), (0.012, 0.004, 0.05), m)
        s2.parent = s
        s.location = c + Vector((0.22 * math.cos(a), -0.08, 0.15 + 0.2 * math.sin(a))); s.rotation_euler = (0, D(45 * (i % 2)), 0)
        for f in range(1, ctx["n"] + 1, 2):
            t = (f - 1) / ctx["fps"]; k = 0.35 + 0.65 * abs(math.sin(t * 3 + i))
            s.scale = (k, k, k); s.keyframe_insert("scale", frame=f)
        out += [s, s2]
    return out


def prop_picnic_blanket(B, ctx, spec):
    """Pink striped blanket under the host and the friend beside it. 0.74 m wide: a wider one makes the 9:16 camera go so
    far back that the host is under the size limit. spec: "dx" (centre, default 0.16)."""
    m = C.mat("Prop_Blanket", (255, 190, 210), 0.95, 0.05); w = C.mat("Prop_BlanketStripe", (255, 255, 255), 0.95, 0.05)
    x, y = ctx["bibi_xy"]
    x += float(spec.get("dx", 0.16) or 0.0)
    out = [C.box("Prop_Blanket", _coll(), (0.74, 0.7, 0.015), m, (x, y - 0.12, 0.008), bevel=0.04, outline=0.006)]
    for i in range(3):
        out.append(C.box(f"Prop_BlanketStripe{i}", _coll(), (0.045, 0.7, 0.017), w, (x - 0.23 + i * 0.23, y - 0.12, 0.009)))
    plate = C.cylinder("Prop_Plate", _coll(), 0.085, 0.02, C.mat("Prop_Plate", (255, 255, 255), 0.3, 0.4), (x + 0.1, y - 0.36, 0.025), seg=20, outline=0.004)
    return out + [plate]


def prop_watering_can(B, ctx, spec):
    """Blue watering can held by the handle in Bibi's right paw (world space, follows the paw every 2 frames).
    spec: "pour": true | seconds (tips forward from then on, sprinkling drops), "pour_until": seconds."""
    from mathutils import Euler, Matrix
    sc = bpy.context.scene; col = _coll()
    blue = C.mat("Prop_Can", (110, 190, 240), 0.45, 0.3); trim = C.mat("Prop_CanTrim", (255, 200, 90), 0.5, 0.2)
    piv = C.empty("Prop_CanPivot", col)
    # the paw (pivot origin) grips the back handle; the can body sits in front of it at paw height, spout forward (-Y)
    parts = [C.cylinder("Prop_CanBody", col, 0.062, 0.11, blue, (0, -0.075, -0.01), seg=24, outline=0.004, parent=piv),
             C.cylinder("Prop_CanRim", col, 0.066, 0.014, trim, (0, -0.075, 0.045), seg=24, outline=0.003, parent=piv),
             C.torus("Prop_CanHandle", col, 0.045, 0.01, trim, (0, -0.03, 0.0), (0, D(90), 0), seg=24, rseg=8, outline=0.003, parent=piv),
             C.limb("Prop_CanSpout", col, (0, -0.12, -0.04), (0, -0.24, 0.04), 0.011, blue, outline=0.003, parent=piv),
             C.limb("Prop_CanRose", col, (0, -0.235, 0.037), (0, -0.258, 0.052), 0.024, trim, outline=0.003, parent=piv)]
    tip_local = Vector((0, -0.265, 0.056))
    pour = spec.get("pour", False); until = spec.get("pour_until", 1e9)
    t_on = 0.0 if pour is True else (float(pour) if pour not in (False, None) else None)
    water = C.mat("Prop_CanWater", (110, 190, 250), 0.05, 0.6, emit=0.35)
    drops = [C.ellipsoid(f"Prop_CanDrop{i}", col, (0.009, 0.009, 0.013), water, seg=8, rings=4) for i in range(14)] if t_on is not None else []
    rot = D(ctx["bibi_rot"]); g = 2.2; cs = spec.get("scale", 1.4)
    piv.scale = (cs, cs, cs)
    for f in list(range(1, ctx["n"] + 1, 2)) + [ctx["n"]]:
        t = (f - 1) / ctx["fps"]
        sc.frame_set(f); hand = B["Bibi_Hand.R"].matrix_world.translation.copy()
        k = 0.0
        if t_on is not None:
            k = min(1.0, max(0.0, (t - t_on) / 0.5)) * min(1.0, max(0.0, (until + 0.5 - t) / 0.5))
            k = k * k * (3 - 2 * k)
        tilt = D(k * (spec.get("tilt", 14) + 4 * math.sin(t * 5)))
        piv.location = hand; piv.rotation_euler = (tilt, 0, rot)
        piv.keyframe_insert("location", frame=f); piv.keyframe_insert("rotation_euler", frame=f)
        R = Euler((tilt, 0, rot)).to_matrix()
        tip = hand + R @ (tip_local * cs); vdir = (R @ Vector((0, -1, -0.6))).normalized()
        M = R.to_4x4()
        for i, d in enumerate(drops):
            ph = (t * 1.5 + i / len(drops)) % 1; tau = ph * 0.42
            side = (M.to_3x3() @ Vector((1, 0, 0))) * (0.02 * math.sin(i * 2.3))
            pos = tip + vdir * (0.35 * tau) + side + Vector((0, 0, -0.5 * g * tau * tau))
            vis = k > 0.6 and pos.z > 0.01
            d.location = pos; s = 1.0 if vis else 0.0; d.scale = (s, s, s)
            d.keyframe_insert("location", frame=f); d.keyframe_insert("scale", frame=f)
    return [piv] + parts + drops


def prop_new_flower(B, ctx, spec):
    """A flower that grows up out of the grass. spec: "pos": [x, y], "grow": [t0, t1] seconds, "color": rgb."""
    col = _coll(); x, y = spec.get("pos", (0.4, -0.3))
    petal = C.mat("Prop_NewPetal", tuple(spec.get("color", (255, 140, 170))), 0.6, 0.1)
    stem = C.mat("Prop_NewStem", (90, 170, 80), 0.8, 0.1); mid = C.mat("Prop_NewCentre", (255, 230, 120), 0.6, 0.1)
    root = C.empty("Prop_NewFlower", col, (x, y, 0)); h = 0.42
    parts = [C.cylinder("Prop_NewFlowerStem", col, 0.016, h, stem, (0, 0, h / 2), seg=8, outline=0.004, parent=root)]
    for j, sgn in enumerate((1, -1)):
        parts.append(C.ellipsoid(f"Prop_NewFlowerLeaf{j}", col, (0.08, 0.02, 0.03), stem, (sgn * 0.07, 0, h * 0.4),
                                 (0, D(-30 * sgn), 0), seg=8, rings=4, outline=0.004, parent=root))
    for a in range(5):
        ang = math.radians(a * 72 + 18)
        parts.append(C.ellipsoid(f"Prop_NewFlowerPetal{a}", col, (0.06, 0.026, 0.06), petal,
                                 (0.08 * math.cos(ang), 0, h + 0.08 * math.sin(ang)), seg=10, rings=5, outline=0.004, parent=root))
    parts.append(C.ellipsoid("Prop_NewFlowerCentre", col, (0.048, 0.036, 0.048), mid, (0, -0.016, h), seg=10, rings=5, outline=0.004, parent=root))
    t0, t1 = spec.get("grow", (0.0, 0.0)); s0, s1 = spec.get("size", (0.02, 1.0))  # size: [start, end] scale
    for f in list(range(1, ctx["n"] + 1, 2)) + [ctx["n"]]:
        t = (f - 1) / ctx["fps"]
        k = 1.0 if t1 <= t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        s = s0 + (s1 - s0) * (k * k * (3 - 2 * k)); sway = D(4 * math.sin(t * 2.2))
        root.scale = (s, s, s); root.rotation_euler = (0, sway, 0)
        root.keyframe_insert("scale", frame=f); root.keyframe_insert("rotation_euler", frame=f)
    return [root] + parts


def prop_drop_icon(B, ctx, spec):
    """Big friendly water-drop icon floating at spec "at": [x, y, z] (an idea bubble: 'needs water')."""
    col = _coll(); x, y, z = spec.get("at", (0, 0, 0.8))
    m = C.mat("Prop_DropIcon", (110, 190, 250), 0.2, 0.5, emit=0.4); w = C.mat("Prop_DropShine", (255, 255, 255), 0.3, 0.2, emit=0.6)
    root = C.empty("Prop_DropIconRoot", col, (x, y, z))
    parts = [C.ellipsoid("Prop_DropIconBall", col, (0.075, 0.05, 0.075), m, (0, 0, 0), seg=16, rings=8, outline=0.005, parent=root),
             C.cylinder("Prop_DropIconTip", col, 0.066, 0.1, m, (0, 0, 0.07), seg=16, r2=0.0, outline=0.005, parent=root),
             C.ellipsoid("Prop_DropIconShine", col, (0.016, 0.01, 0.026), w, (-0.03, -0.045, 0.015), seg=8, rings=4, parent=root)]
    for f in list(range(1, ctx["n"] + 1, 2)) + [ctx["n"]]:
        t = (f - 1) / ctx["fps"]
        root.location = (x, y, z + 0.03 * math.sin(t * 2.5)); root.keyframe_insert("location", frame=f)
    return [root] + parts


# ---- rainy-day props (kids-cartoon video6) ----
def _umbrella_top(ctx):
    """World centre of the umbrella canopy rim (set by prop_umbrella), used to keep rain off Bibi."""
    return ctx.get("umbrella_top")


def prop_umbrella(B, ctx, spec):
    """Yellow umbrella held up in Bibi's right paw. Built in world space at a frame where the paw is in an
    umbrella pose (spec "pose_at" seconds, default: "from"+0.4 or mid-scene), then parented to the paw."""
    sc = bpy.context.scene; col = _coll(); fps = ctx["fps"]
    t0 = spec.get("pose_at", spec["from"] + 0.4 if spec.get("from") is not None else (ctx["n"] / 2) / fps)
    f0 = max(1, min(ctx["n"], int(t0 * fps) + 1)); sc.frame_set(f0); bpy.context.view_layer.update()
    hand = B["Bibi_Hand.R"]; h = hand.matrix_world.translation.copy()
    base = B["Bibi"].matrix_world.translation.copy()
    top = Vector((h.x - 0.02, h.y + 0.04, base.z + 1.13))  # shaft straight up from the paw, beside the face
    canopy = C.mat("Prop_Umbrella", (255, 205, 80), 0.5, 0.15); tipm = C.mat("Prop_UmbrellaTip", (255, 130, 160), 0.5, 0.2)
    stick = C.mat("Prop_UmbrellaStick", (240, 120, 150), 0.5, 0.2)
    shaft_dir = (top - h).normalized()
    root = C.empty("Prop_UmbrellaRoot", col, h)
    parts = [C.limb("Prop_UmbrellaShaft", col, h - shaft_dir * 0.1, top + shaft_dir * 0.2, 0.012, stick, seg=8, outline=0.004)]
    cone = C.cylinder("Prop_UmbrellaCanopy", col, 0.52, 0.22, canopy, top + shaft_dir * 0.1, seg=16, r2=0.035, outline=0.008)
    cone.rotation_euler = shaft_dir.to_track_quat("Z", "Y").to_euler(); parts.append(cone)
    for i in range(16):  # scalloped rim: little round bumps
        a = i / 16 * 2 * math.pi
        parts.append(C.ellipsoid(f"Prop_UmbrellaRim{i:02}", col, (0.07, 0.07, 0.03), canopy if i % 2 else tipm,
                                 top + Vector((0.5 * math.cos(a), 0.5 * math.sin(a), -0.005)), seg=8, rings=4))
    parts.append(C.ellipsoid("Prop_UmbrellaTip", col, (0.035, 0.035, 0.035), tipm, top + shaft_dir * 0.23, seg=10, rings=5, outline=0.004))
    hook = h - shaft_dir * 0.1
    parts.append(C.ellipsoid("Prop_UmbrellaHook", col, (0.022, 0.022, 0.03), stick, hook, seg=8, rings=4, outline=0.004))
    sc.frame_set(f0); bpy.context.view_layer.update()
    for o in parts:
        mw = o.matrix_world.copy(); o.parent = hand; o.matrix_parent_inverse = hand.matrix_world.inverted(); o.matrix_world = mw
    bpy.data.objects.remove(root)
    ctx["umbrella_top"] = top
    sc.frame_set(max(1, ctx["n"] // 2))
    return parts


def prop_rain(B, ctx, spec):
    """Gentle rain around Bibi: grey clouds, falling light-blue drops; the smiley sun hides (spec "overcast",
    default true) and sunlight dims. With "shelter": true no drop falls through a 0.6 m column over Bibi."""
    col = _coll(); bx, by = ctx["bibi_xy"]; fps = ctx["fps"]
    m = C.mat("Prop_Rain", (150, 200, 245), 0.1, 0.5, emit=0.5)
    grey = C.mat("Prop_RainCloud", (190, 198, 215), 0.9, 0.0, emit=0.25)
    out = []
    if spec.get("overcast", True):
        for o in bpy.context.scene.objects:
            if o.name.startswith("Garden_Sun") and o.type != "LIGHT":
                o.hide_render = True
            elif o.type == "LIGHT" and o.name.endswith("SunLight"):
                o.data.energy *= 0.7
    for i, (dx, dy, z, s) in enumerate(((-2.2, 6.5, 2.7, 1.0), (0.4, 7.5, 3.1, 1.2), (2.8, 7.0, 2.6, 0.9))):
        for j, (ox, oz, rx, rz) in enumerate(((0, 0, 0.9, 0.38), (0.55, 0.25, 0.6, 0.45), (-0.5, 0.12, 0.5, 0.3))):
            out.append(C.ellipsoid(f"Prop_RainCloud{i}_{j}", col, (rx * s, 0.3 * s, rz * s), grey, (bx + dx + ox * s, by + dy, z + oz * s), seg=14, rings=7))
    shelter = spec.get("shelter", False); top = _umbrella_top(ctx)
    cx, cy = (top.x, top.y) if top is not None else (bx, by)
    import random
    rnd = random.Random(7); speed = 3.2; H = 2.6
    for i in range(spec.get("count", 90)):
        d = C.ellipsoid(f"Prop_RainDrop{i:03}", col, (0.012, 0.012, 0.07), m, seg=6, rings=4); out.append(d)
        x = bx + rnd.uniform(-2.6, 2.6); y = by + rnd.uniform(-1.4, 2.0); ph = rnd.random()
        covered = shelter and math.hypot(x - cx, y - cy) < 0.62
        for f in range(1, ctx["n"] + 1):
            t = (f - 1) / fps; z = H * (1 - ((t * speed / H + ph) % 1))
            d.location = (x, y, z)
            v = 0.0 if (covered and z < 1.35) else 1.0
            d.scale = (v, v, v)
            d.keyframe_insert("location", frame=f); d.keyframe_insert("scale", frame=f)
    return out


def prop_splash(B, ctx, spec):
    """Water splashes popping out round Bibi's feet each time the 'hop' action lands (1.5 hops per second)."""
    col = _coll(); bx, by = ctx["bibi_xy"]; fps = ctx["fps"]
    m = C.mat("Prop_Splash", (150, 205, 250), 0.1, 0.5, emit=0.45); out = []
    for i in range(12):
        a = i / 12 * 2 * math.pi + 0.2
        d = C.ellipsoid(f"Prop_Splash{i:02}", col, (0.025, 0.025, 0.03), m, seg=8, rings=4); out.append(d)
        for f in range(1, ctx["n"] + 1):
            t = (f - 1) / fps; ph = (t * 1.5 + 0.02) % 1
            if ph < 0.5:
                r = 0.18 + 0.4 * ph; z = 0.02 + 1.6 * ph - 3.2 * ph * ph; s = 1.0 - ph
            else:
                r, z, s = 0.18, 0.0, 0.0
            d.location = (bx + r * math.cos(a), by - 0.04 + 0.6 * r * math.sin(a), z); d.scale = (s, s, s)
            d.keyframe_insert("location", frame=f); d.keyframe_insert("scale", frame=f)
    return out


def prop_water_puddle(B, ctx, spec):
    """Turns the garden's mud puddle into a clear blue rain puddle (in memory only) and makes it a bit bigger."""
    w = C.mat("Prop_PuddleWater", (120, 180, 235), 0.1, 0.6, emit=0.15); sh = C.mat("Prop_PuddleShine", (200, 232, 255), 0.1, 0.6, emit=0.3)
    for name, m in (("Garden_Puddle", w), ("Garden_PuddleShine", sh)):
        o = bpy.data.objects.get(name)
        if o:
            o.material_slots[0].material = m
            if name == "Garden_Puddle":
                o.scale = (1.15, 1.25, 1.0)
    return []


def prop_rainbow(B, ctx, spec):
    """Big rainbow arc in the sky behind the fence (its lower half sinks under the ground)."""
    col = _coll(); bx, by = ctx["bibi_xy"]
    cols = [(255, 120, 130), (255, 175, 90), (255, 225, 110), (130, 210, 120), (120, 175, 240), (185, 145, 245)]
    cx = bx + spec.get("dx", 0.6); y = by + spec.get("dy", 8.5); R = spec.get("radius", 3.0); out = []
    for i, c in enumerate(cols):
        m = C.mat(f"Prop_Rainbow{i}", c, 0.6, 0.1, emit=0.55)
        out.append(C.torus(f"Prop_Rainbow{i}", col, R - i * 0.15, 0.08, m, (cx, y, 0.2), rot=(D(90), 0, 0), seg=64, rseg=8))
    return out


# ---- washing-hands props (kids-cartoon 2026-11-25 video1): bigger, clearly readable mud and suds ----
def prop_mud_big(B, ctx, spec):
    """Big brown mud patches over the front of both paws (readable in medium/full shots; mud_paws is tiny)."""
    m = C.mat("Prop_MudBig", (140, 96, 62), 0.5, 0.25); out = []
    for side in ("L", "R"):
        for i, (dx, dy, dz, r) in enumerate(((0.0, -0.026, 0.0, 0.034), (0.026, -0.012, 0.022, 0.022),
                                             (-0.028, -0.014, -0.016, 0.022), (0.02, -0.018, -0.03, 0.017))):
            out.append(_attach(C.ellipsoid(f"Prop_MudBig.{side}{i}", _coll(), (r, r * 0.55, r), m, seg=10, rings=5, outline=0.003),
                               B[f"Bibi_Hand.{side}"], (dx, dy, dz)))
    return out


def prop_suds(B, ctx, spec):
    """Big white soap suds clumped round both paws (bigger than foam)."""
    m = C.mat("Prop_Suds", (255, 255, 255), 0.5, 0.2, emit=0.2); out = []
    for side in ("L", "R"):
        for i, (dx, dy, dz, r) in enumerate(((0, -0.03, 0.03, 0.034), (0.038, -0.012, 0.008, 0.028), (-0.036, -0.016, -0.006, 0.03),
                                             (0.0, -0.04, -0.026, 0.026), (0.02, -0.01, 0.05, 0.022), (-0.024, -0.02, 0.044, 0.02))):
            out.append(_attach(C.ellipsoid(f"Prop_Suds.{side}{i}", _coll(), (r, r, r), m, seg=10, rings=5, outline=0.002),
                               B[f"Bibi_Hand.{side}"], (dx, dy, dz)))
    return out


# (duck and drips moved to engine/addons/3d/: duck.py, drips.py)


def prop_book(B, ctx, spec):
    """Open picture book held in both paws in front of the tummy (use with action "read" or "hug")."""
    col = _coll(); hl, hr = B["Bibi_Hand.L"], B["Bibi_Hand.R"]
    sc = bpy.context.scene; sc.frame_set(1); bpy.context.view_layer.update()
    mid = (hl.matrix_world.translation + hr.matrix_world.translation) / 2
    cover = C.mat("Prop_BookCover", spec.get("color", (120, 200, 170)), 0.6, 0.1); page = C.mat("Prop_BookPage", (255, 252, 240), 0.8, 0.05)
    out = []
    for s_ in (-1, 1):
        c = C.box(f"Prop_BookCover.{s_}", col, (0.13, 0.012, 0.17), cover, (0, 0, 0), rot=(D(-30), D(-s_ * 18), 0), bevel=0.004, outline=0.004)
        pg = C.box(f"Prop_BookPage.{s_}", col, (0.12, 0.006, 0.16), page, (0, -0.008, 0), parent=c)
        c.location = mid + Vector((s_ * 0.065, -0.07, -0.05)); out += [c, pg]
    root = bpy.data.objects.new("Prop_Book", None); col.objects.link(root); root.location = mid
    for o in out[::2]:
        o.parent = root; o.location = o.location - mid
    root.parent = B["Bibi"]; root.matrix_parent_inverse = B["Bibi"].matrix_world.inverted()
    return out


def prop_pointer(B, ctx, spec):
    """Teacher's pointer stick in the right paw (use with "explain" or "point")."""
    col = _coll(); wood = C.mat("Prop_Pointer", (196, 146, 100), 0.6, 0.15); tip = C.mat("Prop_PointerTip", (255, 90, 90), 0.5, 0.2)
    st = C.limb("Prop_PointerStick", col, (0, 0, 0), (0, -0.05, 0.42), 0.008, wood, seg=8, outline=0.003)
    tp = C.ellipsoid("Prop_PointerTip", col, (0.016, 0.016, 0.016), tip, (0, -0.05, 0.42), seg=8, rings=4, outline=0.003)
    return [_attach(st, B["Bibi_Hand.R"], (0, -0.02, -0.02)), _attach(tp, B["Bibi_Hand.R"], (0, -0.07, 0.40))]


def _floaters(B, ctx, spec, name, make, count, rise=0.5, period=2.6, spread=0.55, base_h=0.75):
    """Things that float up and fade (scale) around the host's head: music notes, zzz, stars."""
    col = _coll(); x0, y0 = ctx["bibi_xy"]; fps = ctx["fps"]; n = ctx["n"]; hz = HOST["head_z"] / 0.6
    objs = []
    for i in range(count):
        ob = make(i, col)
        side = (-1) ** i; ph = i / count
        for f in range(1, n + 1, 2):
            k = ((f - 1) / fps / period + ph) % 1.0
            ob.location = (x0 + side * (0.25 + spread * 0.5 * (i % 3) / 2) + 0.06 * math.sin(6 * k), y0 - 0.15,
                           (base_h + rise * k) * hz + 0.1 * (i % 2))
            sc_ = math.sin(math.pi * k) ** 0.6
            ob.scale = (sc_, sc_, sc_); ob.rotation_euler = (0, D(15 * math.sin(4 * k + i)), 0)
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("scale", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        objs += [ob] + list(ob.children_recursive)
    return objs


def prop_music_notes(B, ctx, spec):
    """Colourful music notes floating up round the host (songs, rhymes)."""
    import shapes as S_
    cols = [C.mat(f"Prop_Note{i}", c, 0.5, 0.1, emit=0.2) for i, c in enumerate(((255, 120, 150), (110, 170, 240), (255, 190, 70), (140, 200, 110)))]
    def make(i, col):
        m = cols[i % 4]
        head = C.ellipsoid(f"Prop_NoteHead{i}", col, (0.04, 0.02, 0.03), m, (0, 0, 0), rot=(0, D(-20), 0), seg=10, rings=5, outline=0.004)
        stem = C.box(f"Prop_NoteStem{i}", col, (0.01, 0.01, 0.13), m, (0.033, 0, 0.065), parent=head)
        C.box(f"Prop_NoteFlag{i}", col, (0.04, 0.01, 0.012), m, (0.018, 0, 0.06), rot=(0, D(-30), 0), parent=stem)
        return head
    return _floaters(B, ctx, spec, "notes", make, spec.get("count", 5))


def prop_zzz(B, ctx, spec):
    """Sleepy 'z' shapes drifting up from the host (drawn as little zigzags, not text)."""
    m = C.mat("Prop_Zzz", (200, 210, 255), 0.6, 0.0, emit=0.6)
    def make(i, col):
        r = 0.035 + 0.012 * (i % 3)
        return C.curve_line(f"Prop_Z{i}", col, [(-r, 0, r), (r, 0, r), (-r, 0, -r), (r, 0, -r)], m, depth=0.008)
    return _floaters(B, ctx, spec, "zzz", make, spec.get("count", 3), rise=0.45, period=3.2, spread=0.2, base_h=0.95)


def prop_floating_stars(B, ctx, spec):
    """Soft yellow stars twinkling and floating round the host (bedtime, wonder)."""
    import shapes as S_
    m = C.mat("Prop_FloatStar", (255, 226, 110), 0.5, 0.0, emit=1.2)
    def make(i, col):
        return S_.star(f"Prop_FloatStar{i}", col, 0.035 + 0.01 * (i % 3), 0.01, m, inner=0.5, outline=0.003)
    return _floaters(B, ctx, spec, "stars", make, spec.get("count", 6), rise=0.6, period=3.6, spread=0.7, base_h=0.55)




# ---------------------------------------------------------------- horror props (Sam / the horror sets)
MAX_FLICKERS_PER_S = 3  # photosensitivity limit (also checked on the encoded video by engine/review.py)


def _host_place(ctx, dx=0.0, dy=0.0):
    """A point next to the host in the host's own frame (dx right, dy behind; facing rot 0 = towards camera -Y)."""
    a = D(ctx["bibi_rot"]); x, y = ctx["bibi_xy"]
    return Vector((x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a), 0))


def _where(ctx, spec, dx, dy):
    if spec.get("pos"):
        return Vector((spec["pos"][0], spec["pos"][1], spec.get("z", 0.0)))
    return _host_place(ctx, *spec.get("offset", (dx, dy)))


def _glow_mat(name, rgb, strength=1.0, alpha=0.12):
    """See-through emissive material (torch beam): transparent + emission, blended."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = C.lin(rgb); em.inputs["Strength"].default_value = strength
    mix.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    for k, v in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED"), ("shadow_method", "NONE")):
        if hasattr(m, k):
            try:
                setattr(m, k, v)
            except Exception:
                pass
    return m


def _volume_mat(name, density, rgb=(235, 235, 245)):
    """Volume-only material (no surface): the mesh is a pocket of dust the torch's spot light scatters in = a beam."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); v = nt.nodes.new("ShaderNodeVolumeScatter")
    v.inputs["Color"].default_value = C.lin(rgb); v.inputs["Density"].default_value = density
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    return m


def flicker_curve(n, fps, rate=2.0, seed=0, dip=0.12):
    """Per-frame light level 0..1: steady with short dips; never more than MAX_FLICKERS_PER_S dips in any second."""
    import random
    rate = max(0.0, min(float(rate), MAX_FLICKERS_PER_S)); rnd = random.Random(seed)
    lv = [1.0] * n; f = 0; per = fps / max(rate, 1e-6) if rate else n + 1
    while rate and f < n:
        f += int(math.ceil(per * rnd.uniform(1.0, 1.3)))  # gap >= 1/rate: never more than `rate` dips in any 1 s
        for k in range(max(1, int(0.07 * fps))):
            if f + k < n:
                lv[f + k] = dip
    return lv


def prop_torch_beam(B, ctx, spec):
    """Visible soft beam cone from the torch (Sam's right hand); use with hold_torch / look_around / walk."""
    col = _coll(); h = B["Bibi_Hand.R"]; L = spec.get("length", 2.2)
    cone = C.cylinder("Prop_TorchBeam", col, 0.03, L, _volume_mat("Prop_TorchBeamFog", spec.get("density", 0.9)),
                      (0, 0, 0), seg=20, r2=L * math.tan(D(17)), smooth=True)
    cone.parent = h; cone.location = (0, -0.035, -0.215 - L / 2); cone.rotation_euler = (math.pi, 0, 0)
    for o in h.children:  # the host's own torch light (Sam_TorchLight) lights the dust in the cone
        if o.type == "LIGHT":
            o.data.energy = max(o.data.energy, spec.get("power", 120))
            if hasattr(o.data, "volume_factor"):
                o.data.volume_factor = spec.get("glow", 6.0)
    return [cone]


def prop_door(B, ctx, spec):
    """A standalone old door in a frame beside the host that creaks open (spec: open = degrees, at = s, side = 1|-1)."""
    col = _coll(); side = spec.get("side", 1); base = _where(ctx, spec, -0.55 * side, 0.35)
    wood = C.mat("Prop_DoorWood", spec.get("color", (84, 62, 52)), 0.7); fr = C.mat("Prop_DoorFrame", (52, 40, 36), 0.6)
    knob = C.mat("Prop_DoorKnob", (180, 150, 90), 0.3, metal=0.6)
    rz = D(ctx["bibi_rot"] + spec.get("turn", 90 * side))
    frame = C.box("Prop_DoorFrameTop", col, (0.98, 0.1, 0.08), fr, base + Vector((0, 0, 2.1)), rot=(0, 0, rz), outline=0.008)
    posts = [C.box(f"Prop_DoorPost{k}", col, (0.06, 0.1, 2.1), fr, base + Vector((k * 0.46 * math.cos(rz), k * 0.46 * math.sin(rz), 1.05)),
                   rot=(0, 0, rz), outline=0.008) for k in (-1, 1)]
    hinge = C.empty("Prop_DoorHinge", col, base + Vector((-0.43 * math.cos(rz), -0.43 * math.sin(rz), 0)))
    leaf = C.box("Prop_Door", col, (0.86, 0.05, 2.04), wood, (0.43, 0, 1.02), bevel=0.01, outline=0.008, parent=hinge)
    kn = C.ellipsoid("Prop_DoorKnob", col, (0.03, 0.03, 0.03), knob, (0.76, -0.05, 1.0), seg=10, rings=5, parent=hinge)
    at = spec.get("at", 0.5); ang = spec.get("open", 70)
    for f in range(1, ctx["n"] + 1):
        t = (f - 1) / ctx["fps"]; k = max(0.0, min(1.0, (t - at) / 2.2)); e = k * k * (3 - 2 * k)
        hinge.rotation_euler = (0, 0, rz + D(ang) * e); hinge.keyframe_insert("rotation_euler", frame=f)
    return [frame, *posts, leaf, kn]


def prop_candle(B, ctx, spec):
    """A candle with a living flame (small warm point light, gentle — not a flicker) on the floor or a given pos."""
    col = _coll(); p = _where(ctx, spec, -0.45, -0.2)
    wax = C.mat("Prop_CandleWax", (236, 226, 200), 0.6); fl = C.mat("Prop_CandleFlame", (255, 200, 110), 0.4, emit=8.0)
    c = C.cylinder("Prop_Candle", col, 0.035, 0.2, wax, p + Vector((0, 0, 0.1)), seg=10, outline=0.004)
    f_ = C.ellipsoid("Prop_CandleFlame", col, (0.016, 0.016, 0.04), fl, p + Vector((0, 0, 0.24)), seg=8, rings=5)
    d = bpy.data.lights.new("Prop_CandleLight", "POINT"); d.energy = spec.get("power", 14); d.color = C.lin((255, 190, 120))[:3]
    d.shadow_soft_size = 0.03; L = bpy.data.objects.new("Prop_CandleLight", d); col.objects.link(L); L.location = p + Vector((0, 0, 0.27))
    for f in range(1, ctx["n"] + 1):
        t = (f - 1) / ctx["fps"]; d.energy = spec.get("power", 14) * (0.92 + 0.08 * math.sin(2 * math.pi * 1.3 * t) * math.sin(5.1 * t))
        d.keyframe_insert("energy", frame=f)
    return [c, f_, L]


def prop_old_phone(B, ctx, spec):
    """An old flip phone in the left hand with a glowing screen (use with gasp / freeze; "ring" adds a screen pulse)."""
    col = _coll(); h = B["Bibi_Hand.L"]
    body = C.box("Prop_PhoneBody", col, (0.06, 0.022, 0.11), C.mat("Prop_Phone", (40, 42, 50), 0.4, metal=0.3), (0, -0.04, -0.07), bevel=0.008,
                 outline=0.003, parent=h)
    scr = C.box("Prop_PhoneScreen", col, (0.046, 0.004, 0.05), C.mat("Prop_PhoneGlow", (170, 220, 255), 0.3, emit=4.0), (0, -0.052, -0.05),
                parent=h)
    d = bpy.data.lights.new("Prop_PhoneLight", "POINT"); d.energy = 3; d.color = C.lin((170, 220, 255))[:3]; d.shadow_soft_size = 0.02
    L = bpy.data.objects.new("Prop_PhoneLight", d); col.objects.link(L); L.parent = h; L.location = (0, -0.12, -0.05)
    return [body, scr, L]


def prop_music_box(B, ctx, spec):
    """A small music box on the floor near the host; its lid opens and a tiny dancer turns (pair with sfx music_box)."""
    col = _coll(); p = _where(ctx, spec, 0.45, -0.25)
    wood = C.mat("Prop_MusicBoxWood", (120, 70, 60), 0.5); gold = C.mat("Prop_MusicBoxGold", (210, 180, 110), 0.3, metal=0.6)
    box = C.box("Prop_MusicBox", col, (0.2, 0.14, 0.1), wood, p + Vector((0, 0, 0.05)), bevel=0.01, outline=0.004)
    hinge = C.empty("Prop_MusicBoxHinge", col, p + Vector((0, 0.07, 0.1)))
    lid = C.box("Prop_MusicBoxLid", col, (0.2, 0.14, 0.02), wood, (0, -0.07, 0.01), bevel=0.006, outline=0.004, parent=hinge)
    dancer = C.cylinder("Prop_MusicBoxDancer", col, 0.012, 0.07, gold, p + Vector((0, 0, 0.14)), seg=8, r2=0.025)
    at = spec.get("at", 0.3)
    for f in range(1, ctx["n"] + 1):
        t = (f - 1) / ctx["fps"]; k = max(0.0, min(1.0, (t - at) / 1.0))
        hinge.rotation_euler = (D(-100 * k), 0, 0); hinge.keyframe_insert("rotation_euler", frame=f)
        dancer.rotation_euler = (0, 0, 2 * math.pi * 0.4 * max(0.0, t - at)); dancer.keyframe_insert("rotation_euler", frame=f)
    return [box, lid, dancer]


def prop_mirror(B, ctx, spec):
    """A tall standing mirror in a frame beside the host (shiny, reflects the room's light)."""
    col = _coll(); p = _where(ctx, spec, -0.7, 0.3); rz = D(ctx["bibi_rot"] + spec.get("turn", 20))
    fr = C.mat("Prop_MirrorFrame", (110, 90, 60), 0.5, metal=0.3); gl = C.mat("Prop_MirrorGlass", (150, 160, 180), 0.05, 0.8, metal=0.9)
    a = C.box("Prop_MirrorFrame", col, (0.62, 0.06, 1.5), fr, p + Vector((0, 0, 0.85)), rot=(D(-6), 0, rz), outline=0.008)
    b = C.box("Prop_MirrorGlass", col, (0.52, 0.02, 1.38), gl, (0, -0.035, 0), parent=a)
    return [a, b]


def prop_lantern(B, ctx, spec):
    """An old oil lantern hanging from the left hand, with a warm point light."""
    col = _coll(); h = B["Bibi_Hand.L"]
    metal = C.mat("Prop_LanternMetal", (50, 50, 56), 0.4, metal=0.6); glass = C.mat("Prop_LanternGlass", (255, 200, 130), 0.3, emit=3.0)
    top = C.cylinder("Prop_LanternTop", col, 0.06, 0.04, metal, (0, 0, -0.1), seg=10, r2=0.02, outline=0.004, parent=h)
    g = C.cylinder("Prop_LanternGlass", col, 0.05, 0.12, glass, (0, 0, -0.19), seg=10, parent=h)
    base = C.cylinder("Prop_LanternBase", col, 0.06, 0.025, metal, (0, 0, -0.26), seg=10, outline=0.004, parent=h)
    d = bpy.data.lights.new("Prop_LanternLight", "POINT"); d.energy = spec.get("power", 25); d.color = C.lin((255, 190, 120))[:3]
    d.shadow_soft_size = 0.05; L = bpy.data.objects.new("Prop_LanternLight", d); col.objects.link(L); L.parent = h; L.location = (0, -0.02, -0.19)
    return [top, g, base, L]


def prop_footprints(B, ctx, spec):
    """A trail of muddy footprints on the floor leading away from the host (spec: count, dir = [dx, dy])."""
    col = _coll(); m = C.mat("Prop_Footprint", spec.get("color", (40, 34, 30)), 0.9)
    x, y = ctx["bibi_xy"]; dx, dy = spec.get("dir", (0.0, 1.0)); n_ = spec.get("count", 8)
    start = Vector(spec.get("start", (x + 0.3, y - 0.4))); d = Vector((dx, dy)).normalized(); side = Vector((-d.y, d.x))
    out = []
    for k in range(n_):
        c = start + d * (0.38 * k) + side * (0.09 if k % 2 else -0.09)
        ob = C.ellipsoid(f"Prop_Footprint{k:02}", col, (0.045, 0.11, 0.004), m, (c.x, c.y, 0.004),
                         rot=(0, 0, math.atan2(d.y, d.x) - math.pi / 2), seg=10, rings=3)
        out.append(ob)
    return out


def prop_flickering_bulb(B, ctx, spec):
    """A bare bulb on a wire above the host whose light dips now and then. rate = dips per second (capped at 3)."""
    col = _coll(); p = _where(ctx, spec, 0.2, 0.3); z = spec.get("height", 2.1)
    wire = C.limb("Prop_BulbWire", col, (p.x, p.y, z + 0.5), (p.x, p.y, z + 0.06), 0.005, C.mat("Prop_Wire", (20, 20, 22), 0.8), seg=6)
    gm = C.mat("Prop_BulbGlass", (255, 210, 150), 0.3, emit=8.0)
    bulb = C.ellipsoid("Prop_Bulb", col, (0.045, 0.045, 0.065), gm, (p.x, p.y, z), seg=10, rings=6)
    d = bpy.data.lights.new("Prop_BulbLight", "POINT"); P = spec.get("power", 60); d.color = C.lin((255, 200, 140))[:3]; d.shadow_soft_size = 0.04
    L = bpy.data.objects.new("Prop_BulbLight", d); col.objects.link(L); L.location = (p.x, p.y, z - 0.05)
    em = gm.node_tree.nodes.get("Principled BSDF")
    lv = flicker_curve(ctx["n"], ctx["fps"], spec.get("rate", 1.5), seed=spec.get("seed", 3))
    prefs = bpy.context.preferences.edit; old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "CONSTANT"          # hard on/off dips, no fades
    for f, v in enumerate(lv, 1):
        d.energy = P * v; d.keyframe_insert("energy", frame=f)
        if em is not None and "Emission Strength" in em.inputs:
            em.inputs["Emission Strength"].default_value = 8.0 * v; em.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    prefs.keyframe_new_interpolation_type = old
    return [wire, bulb, L]


def prop_shadow_figure(B, ctx, spec):
    """A tall faceless silhouette (pure dark shape, NO face or features) standing behind the host; it can drift
    sideways ("drift" m over the scene) and appear/vanish with "from"/"until". Never touches the host."""
    col = _coll(); p = _where(ctx, spec, 1.1, 2.2); m = C.mat("Prop_Shadow", (6, 6, 10), 1.0, 0.0)
    root = C.empty("Prop_ShadowFigure", col, p); h = spec.get("height", 1.9) / 1.9
    parts = [C.ellipsoid("Prop_ShadowHead", col, (0.13 * h, 0.12 * h, 0.16 * h), m, (0, 0, 1.72 * h), seg=12, rings=8, parent=root),
             C.cylinder("Prop_ShadowBody", col, 0.2 * h, 1.1 * h, m, (0, 0, 1.0 * h), seg=12, r2=0.14 * h, parent=root),
             C.cylinder("Prop_ShadowCoat", col, 0.3 * h, 0.75 * h, m, (0, 0, 0.38 * h), seg=12, r2=0.2 * h, parent=root)]
    for s_ in (-1, 1):
        parts.append(C.limb(f"Prop_ShadowArm{s_}", col, (s_ * 0.2 * h, 0, 1.45 * h), (s_ * 0.3 * h, 0, 0.6 * h), 0.05 * h, m, seg=8, parent=root))
    rim = bpy.data.lights.new("Prop_ShadowRim", "AREA"); rim.energy = spec.get("rim", 40); rim.size = 1.2
    rim.color = C.lin((150, 170, 230))[:3]; R = bpy.data.objects.new("Prop_ShadowRim", rim); col.objects.link(R)
    R.parent = root; R.location = (0, 0.9, 1.4 * h); R.rotation_euler = (D(-70), 0, 0)   # behind it: an outline of light
    parts.append(R)
    drift = spec.get("drift", 0.0); rz = D(ctx["bibi_rot"])
    for f in range(1, ctx["n"] + 1):
        k = (f - 1) / max(1, ctx["n"] - 1)
        root.location = p + Vector((drift * k * math.cos(rz), drift * k * math.sin(rz), 0)); root.keyframe_insert("location", frame=f)
    for o in parts:
        if o.type == "MESH":
            o.visible_shadow = False
    return parts


PROPS = {n[5:]: f for n, f in globals().items() if n.startswith("prop_")}
NO_SHADOW = {"bubbles", "foam", "suds", "water", "sparkles", "soap_blob", "drop_icon", "rain", "splash", "rainbow", "spit_foam",
             "music_notes", "zzz", "floating_stars", "torch_beam", "footprints", "shadow_figure"}


# ---------------------------------------------------------------- add-ons: engine/addons/3d/<name>.py
# A prop add-on has build(ctx, spec) -> {name: object} and optionally animate(parts, t, ctx, spec); an action add-on
# has KIND = "action" and pose(t, p, arm). Template: engine/addons/3d/_template.py. A file that fails to load is
# skipped (scenes that use it then fail and fall back to 2D) and does not break the others.
ADDON_DIR = os.path.join(ROOT, "engine", "addons", "3d")
ADDON_ACTIONS = {}
ADDON_ERRORS = {}


def _addon_ctx(B, ctx):
    import shapes as S_
    return dict(C=C, S=S_, D=D, Vector=Vector, bpy=bpy, math=math, coll=_coll(), n=ctx["n"], fps=ctx["fps"],
                host_xy=ctx["bibi_xy"], host_rot=ctx["bibi_rot"], hands_mid=ctx["hands_mid"], head_z=HOST["head_z"],
                host=HOST["key"], rig=B, hand=lambda side: B[f"Bibi_Hand.{side}"],
                host_actions=list(HOST_ACTIONS),
                host_offset=lambda t: HOST_PATH[max(0, min(len(HOST_PATH) - 1, int(round(t * ctx["fps"]))))] if HOST_PATH else (0.0, 0.0))


def _addon_prop(mod):
    def run(B, ctx, spec):
        actx = _addon_ctx(B, ctx)
        parts = mod.build(actx, spec)
        if not isinstance(parts, dict):
            parts = {f"o{i}": o for i, o in enumerate(parts)}
        objs = [o for k, o in parts.items() if not k.startswith("_") and isinstance(o, bpy.types.Object)]
        if hasattr(mod, "animate"):
            for f in range(1, ctx["n"] + 1):
                mod.animate(parts, (f - 1) / ctx["fps"], actx, spec)
                for o in objs:
                    o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
                    o.keyframe_insert("scale", frame=f)
        if hasattr(mod, "after_camera"):   # optional: placement that needs the keyed camera (e.g. keep a label on screen)
            ctx.setdefault("_after_camera", []).append((mod, parts, actx, spec))
        return objs
    return run


ARRIVE_S = {}    # (add-on, entering move) -> seconds until it has arrived (from the add-on's docstring)


def load_addons():
    import glob, importlib.util
    for f in sorted(glob.glob(os.path.join(ADDON_DIR, "*.py"))):
        name = os.path.basename(f)[:-3]
        if name.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location(f"addon3d_{name}", f)
            mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        except Exception as e:
            ADDON_ERRORS[name] = f"{type(e).__name__}: {e}"; print(f"ADDON_LOAD_FAILED {name}: {e}"); continue
        if getattr(mod, "KIND", "prop") == "action":
            if name not in ACTIONS:
                ADDON_ACTIONS[name] = mod; ACTIONS.append(name)
        elif name not in PROPS:
            PROPS[name] = _addon_prop(mod)
            for mv, sec in re.findall(r"(\w+_in) \([^)]*?arrives by ([\d.]+) s", mod.__doc__ or ""):
                ARRIVE_S[(name, mv)] = float(sec)
            if getattr(mod, "NO_SHADOW", False):
                NO_SHADOW.add(name)


load_addons()


# ---------------------------------------------------------------- camera
SHOTS = {"medium": (2.4, 0.62), "close": (1.45, 0.72), "full": (3.2, 0.55), "extreme_close": (1.0, 0.70),
         "over_shoulder": (0.0, 0.0)}  # distance m, target height on Bibi ("wide" = set camera; over_shoulder: see _shot)
MOVES = ["static", "push_in", "pull_out", "pan_left", "pan_right", "orbit_left", "orbit_right", "rise", "handheld", "reveal",
         "quick_zoom", "quick_zoom_out"]
QUICK = 0.35   # seconds a quick zoom takes (then it holds)
# 9:16 Shorts (scene.json "portrait": 1080x1920). Blender fits the 36 mm sensor to the long (vertical) side, so the
# same lens shows a tall, narrow slice: zoom in so the host comes out bigger and the frame never sees above the set's
# walls. wide = the set camera turned onto the host (a vertical crop of the establishing view).
PORTRAIT = False
PORTRAIT_ZOOM = {"wide": 1.75, "shot": 1.6, "over_shoulder": 1.5}
# 9:16: aim below the subject by this share of the visible height, so the host sits in the upper-middle and the
# burned-in captions (~68-75 % down) fall under the feet, not across the body
GROUP_TOP = 0.0      # 9:16: height (m) of the tallest one in the group when taller than the host (a grown-up)
GROUP = (0.0, 0.0)   # 9:16: (centre dx, width m) of the host + friends/props placed at "dx" (set in main)
PORTRAIT_LIFT = {"wide": 0.12, "full": 0.16, "medium": 0.16, "close": 0.17, "extreme_close": 0.15}


def camera_shots(cam_spec):
    """The scene's camera as a list of shots [{"shot", "move", "amount", "height", "at"}], sorted by "at" (s).
    One dict (the old form) = one shot for the whole scene; a list = hard cuts at each shot's "at"."""
    shots = cam_spec if isinstance(cam_spec, list) else [cam_spec or {}]
    shots = [dict(s) for s in shots if isinstance(s, dict)] or [{}]
    for k, s in enumerate(shots):
        s["at"] = 0.0 if k == 0 else float(s.get("at", 0.0))
        if s.get("shot", "wide") not in SHOTS and s.get("shot", "wide") != "wide":
            raise ValueError(f"unknown camera shot '{s.get('shot')}' (have: wide, {', '.join(SHOTS)})")
        if s.get("move", "static") not in MOVES:
            raise ValueError(f"unknown camera move '{s.get('move')}'")
    return sorted(shots, key=lambda s: s["at"])


def _fit_top(lens, dist, target, base):
    """9:16 with a grown-up: widen (not below 35 mm) and raise the aim so the tallest head stays in frame."""
    if GROUP_TOP <= 0:
        return lens, target
    need_half = GROUP_TOP * 0.62
    lens = max(min(lens, dist * 18 / need_half), min(lens, 35.0))
    half = dist * 18 / lens
    top_z = base.z + GROUP_TOP + 0.05
    if target.z + half * 0.9 < top_z:
        target = target.copy(); target.z = top_z - half * 0.9
    return lens, target


def _fit_group(lens, dist):
    """9:16: the longest lens (<= lens) whose frame width at dist holds the whole group, never below 35 mm."""
    need = GROUP[1] * 1.2
    if need <= 0:
        return lens
    return max(min(lens, dist * 36 * 9 / 16 / need), min(lens, 35.0))


def _shot(cam, cam0, lens0, spec, bibi_base):
    """-> (loc0, target, lens) of one shot. cam0/lens0 = the set camera's own location and lens."""
    if PORTRAIT and spec.get("shot", "wide") not in ("over_shoulder", "extreme_close"):
        bibi_base = bibi_base + Vector((GROUP[0], 0, 0))   # frame the group, not just the host
    fwd = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    shot = spec.get("shot", "wide")
    k_ = HOST["head_z"] / 0.6
    if shot == "wide":
        dist = (bibi_base + Vector((0, 0, 0.55)) - cam0).length
        if PORTRAIT:   # keep the set camera's place and tilt, turn it onto the host, zoom to a vertical slice
            d_ = (bibi_base - cam0).length
            lens = _fit_group(lens0 * PORTRAIT_ZOOM["wide"], d_); vis = d_ * 36 / lens
            tgt = bibi_base + Vector((0, 0, HOST["head_z"] * 0.55 - min(0.3 * k_, PORTRAIT_LIFT["wide"] * vis)))
            lens, tgt = _fit_top(lens, d_, tgt, bibi_base)
            return cam0.copy(), tgt, lens
        return cam0.copy(), cam0 + fwd * dist, lens0
    if shot == "over_shoulder":   # behind the host's right shoulder, looking past the head into the set
        fh = Vector((fwd.x, fwd.y, 0)).normalized(); right = fh.cross(Vector((0, 0, 1))).normalized()
        loc0 = bibi_base - fh * 1.25 * k_ + right * 0.50 * k_ + Vector((0, 0, HOST["head_z"] * 1.55))
        target = bibi_base + fh * 3.2 * k_ - right * 0.35 * k_ + Vector((0, 0, spec.get("height", HOST["head_z"] * 0.55)))
        return loc0, target, 30 * (PORTRAIT_ZOOM["over_shoulder"] if PORTRAIT else 1)
    dist, h = SHOTS[shot]
    dist, h = dist * k_, h * k_
    h = spec.get("height", h)  # optional: aim higher (e.g. to fit an umbrella above Bibi)
    target = bibi_base + Vector((0, 0, h))
    if PORTRAIT:   # vertical: aim straight along the set camera's heading at the host, a little lower (head ~40 % down)
        lens = 35 * PORTRAIT_ZOOM["shot"] if shot == "extreme_close" else _fit_group(35 * PORTRAIT_ZOOM["shot"], dist)
        target = bibi_base + Vector((0, 0, h - min(0.3 * k_, PORTRAIT_LIFT.get(shot, 0.1) * dist * 36 / lens)))
        if shot in ("full", "medium"):
            lens, target = _fit_top(lens, dist, target, bibi_base)
        return target - fwd * dist, target, lens
    return target - fwd * dist, target, 35



# ---------------------------------------------------------------- 9:16 framing (show, don't tell)
# Every subject of the scene (the host, each friend / grown-up, every story item the narration names) must be fully
# inside the frame: nothing cut by the side edges, no head cut at the top. After a shot is planned, its keyed camera is
# measured on a few frames (projected bounding boxes); the shot is panned / tilted / widened until everything fits.
# framing.json (per sampled frame: every subject's box and face box, 0..1 with y up) goes to the review and to
# engine/build.py, which keeps speech bubbles and captions off the faces.
SUBJECTS = []            # [{"label", "kind": host|character|item, "objs": [meshes], "face": [meshes] or None}]
SIDE_M, TOP_M, BOTTOM_M = 0.035, 0.03, 0.02
SHOT_LOG = []
HEADROOM = 0.06     # tolerance below the wanted top of the subjects
HEAD_TOP = 0.80     # subjects' top (ears) at ~80 % height: faces stay above the caption band
HOOK_FRAMES = 0     # scene 1: frames under the hook title (from scene.json "hook_s")
LENS_MIN = 12.0     # mm: the solver never widens past this (wider = fisheye, then nothing)
LENS_NORMAL = 24.0  # mm: close / medium shots and every shot of a lesson scene never go wider (wide lenses stretch a
                    # circle near the frame edge into an oval): the camera steps back instead
LESSON_PROPS = {"shape_card", "count_card", "abc_item", "day_card", "week_calendar", "rainbow_card", "size_show",
                "sock_card"}
LESSON_Z_MAX = 0.95  # m: floating teaching cards stay near the characters (a card above the heads forces a wide lens)
LESSON_SCENE = False  # set per scene: a lesson prop (or the script's lesson item) is on the stage
SCENE_ID = None       # set per scene (scene 1: the host's action is already in full pose on the first frame)
START_NOW = {"point", "peek", "reach", "hold_up", "explain", "read", "open_lid", "pick_up", "give", "smile"}
FACE_LOW = 0.335    # faces end above this height (camera 0..1 from the bottom): the caption band is below
HOOK_TOP = 0.66     # ...where the subjects' top stays below the hook title (top third)


def _meshes(objs):
    seen, out = set(), []
    for o in objs:
        for x in [o] + list(o.children_recursive):
            if x.type in ("MESH", "FONT", "CURVE") and x.name not in seen:   # letters / numbers are text objects
                seen.add(x.name); out.append(x)
    return out


def _ndc_box(sc, cam, objs):
    from bpy_extras.object_utils import world_to_camera_view
    xs, ys = [], []
    for o in objs:
        if o.hide_render or o.matrix_world.to_scale().length < 1e-3:
            continue
        mw = o.matrix_world
        for c in o.bound_box:
            v = world_to_camera_view(sc, cam, mw @ Vector(c))
            if v.z > 0:
                xs.append(v.x); ys.append(v.y)
    return [min(xs), min(ys), max(xs), max(ys)] if xs else None


def _too_near(sc, cam, frames, subjects, near=0.3):
    """True when a subject is behind the camera or closer than `near` m on any frame (a host walking into a close
    shot planned at its start): its projected box is meaningless, the camera must back off."""
    from bpy_extras.object_utils import world_to_camera_view
    for f in frames:
        sc.frame_set(f)
        for x in subjects:
            if f < _arrive_frame(x):
                continue
            for o in x["objs"]:
                if o.hide_render or o.matrix_world.to_scale().length < 1e-3:
                    continue
                mw = o.matrix_world
                if any(world_to_camera_view(sc, cam, mw @ Vector(c)).z < near for c in o.bound_box):
                    return True
    return False


def _face_box(sc, cam, s, box):
    if s["kind"] == "host" and s.get("face"):
        return _ndc_box(sc, cam, s["face"])
    if box is None or s["kind"] == "item":
        return None
    share = 0.34 if s["label"].startswith("grownup") else 0.55     # top of a character = its head
    return [box[0], box[3] - (box[3] - box[1]) * share, box[2], box[3]]


def _face_low(sc, cam, frames, subjects):
    """Lowest face bottom (camera 0..1, y up) of the characters in subjects over the frames, or None."""
    lo = None
    for f in frames:
        sc.frame_set(f)
        for x in subjects:
            if x["kind"] == "item":
                continue
            b = _ndc_box(sc, cam, x["objs"])
            fb = _face_box(sc, cam, x, b) if b else None
            if fb and fb[3] > 0 and fb[1] < 1:
                lo = fb[1] if lo is None else min(lo, fb[1])
    return lo


def shot_subjects(shot):
    """Who a shot must show whole: wide/full/medium = everyone; close = the host + the focus item(s) (the thing the
    narration is about; others may be cut at the edge of an intentional close-up)."""
    if shot != "close":
        return SUBJECTS
    focus = [s for s in SUBJECTS if s.get("focus")] or [s for s in SUBJECTS if s["kind"] == "item"][:1]
    chars = [s for s in SUBJECTS if s["kind"] == "character" and s not in focus]   # a named friend stays in the close-up
    return [s for s in SUBJECTS if s["kind"] == "host"] + focus + chars


ENTER_DEFAULT_S = 2.4
HOST_SIDE_M = 0.06    # the host keeps this much air from the left / right edge in every shot (close-ups too)
MEDIUM_H = (0.45, 0.60)   # 9:16 medium shot: the host fills 45-60 % of the frame height
WIDE_CHAR_H = 0.20        # 9:16 wide / full shot: every named character is at least 20 % of the frame height
SIZE_FAIL = {"medium": 0.40, "wide": 0.18}   # the precheck fails below these (the solver aims for the numbers above)


def _arrive_frame(subj):
    """First frame on which an entering friend (move "*_in") has arrived, else 1."""
    spec = subj.get("spec") or {}
    mv = str(spec.get("move", ""))
    if not mv.endswith("_in"):
        return 1
    sec = ARRIVE_S.get((spec.get("name"), mv), ENTER_DEFAULT_S)
    return int(round(min(sec, 4.0) * FPS_NOW[0])) + 1


FPS_NOW = [24]


def _frames_for(subj, frames):
    a = _arrive_frame(subj)
    fr = [f for f in frames if f >= a]
    return fr


def _measure(sc, cam, frames, subjects=None):
    """-> (union box of every subject over the frames, lowest item bottom) in camera 0..1 coords (y up)."""
    U, ylo = None, None
    for f in frames:
        sc.frame_set(f)
        for s in subjects or SUBJECTS:
            if f < _arrive_frame(s):
                continue
            b = _ndc_box(sc, cam, s["objs"])
            if not b:
                continue
            U = b if U is None else [min(U[0], b[0]), min(U[1], b[1]), max(U[2], b[2]), max(U[3], b[3])]
            if s["kind"] == "item":
                ylo = b[1] if ylo is None else min(ylo, b[1])
    return U, ylo


def _host_box(sc, cam, frames):
    """Union box of the host over the frames (camera 0..1, y up), or None."""
    hs = next((x for x in SUBJECTS if x["kind"] == "host"), None)
    U = None
    for f in frames:
        sc.frame_set(f)
        b = _ndc_box(sc, cam, hs["objs"]) if hs else None
        if b:
            U = b if U is None else [min(U[0], b[0]), min(U[1], b[1]), max(U[2], b[2]), max(U[3], b[3])]
    return U


def _char_heights(sc, cam, frames, subjects):
    """{label: smallest projected height (0..1 of the frame) over the frames} of the host and each named character."""
    out = {}
    for x in subjects:
        if x["kind"] not in ("host", "character"):
            continue
        for f in _frames_for(x, frames):
            sc.frame_set(f)
            b = _ndc_box(sc, cam, x["objs"])
            if b:
                h = b[3] - b[1]
                out[x["label"]] = min(out.get(x["label"], 9.0), h)
    return out


def _partly_in(sc, cam, frames, subj, m=0.01):
    """True when the subject is partly inside the frame (some of it visible, some cut by an edge) on any frame."""
    for f in _frames_for(subj, frames):
        sc.frame_set(f)
        b = _ndc_box(sc, cam, subj["objs"])
        if not b:
            continue
        inside = b[2] > 0.02 and b[0] < 0.98 and b[3] > 0.02 and b[1] < 0.98
        whole = b[0] >= -m and b[2] <= 1 + m and b[3] <= 1 + m
        if inside and not whole:
            return True
    return False


def _solve_shot(sc, cam, spec, plan, f0, f1, fps):
    """Pan / tilt / widen one shot until every subject it must show is whole in the 9:16 frame (sides, top, items'
    bottoms), heads sit high (no empty sky with the faces sunk into the caption band) and, under the hook title
    (scene 1's first seconds), low enough to stay below it. Steps are damped (subjects stand nearer than the aim
    point, so a full step overshoots); after 4 steps that still do not fit, the lens also widens."""
    loc0, target, lens = plan
    lmin = LENS_NORMAL if (LESSON_SCENE or spec.get("shot", "wide") in ("close", "medium", "extreme_close", "over_shoulder")) \
        else LENS_MIN
    if lens < lmin:          # keep the framing: step the camera back instead of a wide lens
        loc0 = target - (target - loc0) * (lmin / lens); lens = lmin
    q = min(f1, f0 + int(QUICK * fps) + 2)
    # every 4th frame: a moving thing (a rolling ball, a friend walking in) must stay whole all through the shot
    frames = sorted({f0, q, (f0 + f1) // 2, f1} | set(range(f0, f1 + 1, 4)))
    must = list(shot_subjects(spec.get("shot", "wide")))
    top_lim = 1 - TOP_M
    if HOOK_FRAMES and f0 <= HOOK_FRAMES:
        top_lim = HOOK_TOP              # heads below the hook title while it is on screen
    log = dict(at=spec.get("at", 0.0), f0=f0, f1=f1, shot=spec.get("shot", "wide"), was=spec.get("was"), lens0=round(lens, 1),
               steps=0, must_show=[x["label"] for x in must])
    for it in range(14):
        _key_shot(cam, spec, loc0, target, lens, f0, f1, fps)
        if log.get("backed_off", 0) < 2 and _too_near(sc, cam, frames, must):
            # a subject walks into / past the camera: back off along the line of sight (towards the set camera,
            # where there is room), keeping the aim
            fwd = (target - loc0).normalized()
            loc0 = loc0 - fwd * 0.35
            log["steps"] = it + 1; log["backed_off"] = log.get("backed_off", 0) + 1
            continue
        U, ylo = _measure(sc, cam, frames, must)
        if U is None:
            break
        x0, y0, x1, y1 = U
        side_ok = x0 >= SIDE_M and x1 <= 1 - SIDE_M
        HB = _host_box(sc, cam, frames)
        if side_ok and HB and (HB[0] < HOST_SIDE_M or HB[2] > 1 - HOST_SIDE_M):
            side_ok = False                    # the host never touches a side edge (close-ups too)
            x0, x1 = min(x0, HB[0] - (HOST_SIDE_M - SIDE_M)), max(x1, HB[2] + (HOST_SIDE_M - SIDE_M))
        top_ok = y1 <= top_lim
        low_ok = ylo is None or ylo >= BOTTOM_M
        # headroom: the subjects' top may not sit low in the frame (faces would sink into the caption band)
        want_top = min(top_lim - 0.03, 1 - TOP_M - 0.04 if y0 < 0.0 else HEAD_TOP)
        room_ok = y1 >= want_top - HEADROOM
        fits = side_ok and top_ok and low_ok
        if fits and not room_ok:
            # tilt so the top comes up to want_top, but never so far that an item's bottom leaves the frame
            dzn = y1 - want_top             # < 0: the camera tilts down, the subjects come up
            if abs(dzn) > 0.01:
                dist = (target - loc0).length
                fwd = (target - loc0).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd).normalized()
                dz = 0.8 * dzn * dist * 36 / lens
                target = target + up * dz          # re-aim (tilt): the camera itself never moves
                log["steps"] = it + 1
                continue
        if fits:
            # faces stay above the caption band (captions sit at 68-79 % height): a face that reaches into it ->
            # tilt the subjects up while there is headroom, else widen
            fl = _face_low(sc, cam, frames, must)
            if fl is not None and fl < FACE_LOW:
                room = top_lim - 0.01 - y1
                dist = (target - loc0).length
                fwd = (target - loc0).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd).normalized()
                if room > 0.015:
                    dz = -0.8 * min(FACE_LOW - fl + 0.01, room) * dist * 36 / lens
                    target = target + up * dz
                else:
                    lens = max(lmin, lens * 0.9)
                log["steps"] = it + 1; log["face_low"] = round(fl, 3)
                continue
            # a close shot framed on the host may leave a friend half in the picture (cut by the edge or the top):
            # a subject that is partly in frame is brought fully in (no body cut at the side, no head cropped)
            cut = [x for x in SUBJECTS if x not in must and _partly_in(sc, cam, frames, x)]
            if cut:
                must += cut
                log["must_show"] = [x["label"] for x in must]
                continue
        log.update(fits=fits, box=[round(v, 3) for v in U])
        if os.environ.get("SOLVE_DEBUG"):
            print("SOLVE", it, [round(v, 3) for v in U], round(lens, 1), flush=True)
        if fits:
            break
        log["steps"] = it + 1
        if lens <= lmin + 0.05:
            # the widest allowed lens still does not fit: a push-in / zoom keeps closing in -> hold the shot still;
            # then step back (more often for a normal-lens shot: it must never widen)
            if spec.get("move") in ("push_in", "quick_zoom", "pull_out", "quick_zoom_out"):
                log["move_dropped"] = spec.get("move"); spec["move"] = "static"
                continue
            if log.get("backed_off", 0) < (10 if lmin > LENS_MIN else 3):
                fwd = (target - loc0).normalized(); loc0 = loc0 - fwd * 0.3
                log["backed_off"] = log.get("backed_off", 0) + 1
                continue
        dist = (target - loc0).length
        fwd = (target - loc0).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd).normalized()
        vis_w = dist * 36 * 9 / 16 / lens; vis_h = dist * 36 / lens
        zoom = 1.0
        if x1 - x0 > 1 - 2 * SIDE_M - 0.02:
            zoom = min(zoom, (1 - 2 * SIDE_M - 0.03) / (x1 - x0))
        span = y1 - (ylo if ylo is not None else y1 - 0.2)
        if span > top_lim - BOTTOM_M - 0.06:
            zoom = min(zoom, (top_lim - BOTTOM_M - 0.08) / span)
        if it >= 4:
            zoom = min(zoom, 0.9)
        dz = 0.0
        if not top_ok:
            dz = (y1 - (top_lim - 0.03)) * vis_h
        elif not low_ok:
            dz = -(BOTTOM_M + 0.03 - ylo) * vis_h
        dx = ((x0 + x1) / 2 - 0.5) * vis_w
        # pan / tilt by re-aiming only: moving the camera could put it inside scenery (a bush, a wall) that
        # hides the subjects although they project inside the frame
        target = target + right * (0.8 * dx) + up * (0.8 * dz)
        lens = max(lmin, lens * zoom) if zoom < 0.999 else lens
    if log.get("fits"):
        loc0, target, lens = _size_pass(sc, cam, spec, loc0, target, lens, frames, must, top_lim, f0, f1, fps, log)
    log["lens"] = round(lens, 1); log["lens_min"] = lmin; log["lesson"] = LESSON_SCENE
    SHOT_LOG.append(log)
    return loc0, target, lens


def _fit_state(sc, cam, frames, must, top_lim):
    """-> (fits, U, y1) of the current keyed camera: every subject whole (sides, top, items' bottoms), the host clear
    of the side edges, faces above the caption band."""
    U, ylo = _measure(sc, cam, frames, must)
    if U is None:
        return False, None
    x0, y0, x1, y1 = U
    ok = x0 >= SIDE_M and x1 <= 1 - SIDE_M and y1 <= top_lim and (ylo is None or ylo >= BOTTOM_M)
    HB = _host_box(sc, cam, frames)
    if ok and HB and (HB[0] < HOST_SIDE_M or HB[2] > 1 - HOST_SIDE_M):
        ok = False
    if ok:
        fl = _face_low(sc, cam, frames, must)
        ok = fl is None or fl >= FACE_LOW
    return ok, U


def _size_pass(sc, cam, spec, loc0, target, lens, frames, must, top_lim, f0, f1, fps, log):
    """9:16 size rule (owner's review): in a medium shot the host fills 45-60 % of the frame height (no tiny host
    above a wide empty floor); in a wide / full shot every named character is >= 20 % of the frame height. Zoom in
    (re-tilting so the heads stay high) as far as everything still fits; what cannot be reached is logged for the
    staging precheck (which then brings the friends / things nearer the host)."""
    shot = spec.get("shot", "wide")
    if shot not in ("medium", "full", "wide"):
        return loc0, target, lens
    hts = _char_heights(sc, cam, frames, must)
    if not hts:
        return loc0, target, lens
    if shot == "medium":
        cur = hts.get("host", 1.0); want = MEDIUM_H[0] + 0.03
    else:
        cur = min(hts.values()); want = WIDE_CHAR_H + 0.03
    log["size0"] = round(cur, 3)
    if cur >= want - 0.02:
        log["size"] = round(cur, 3)
        return loc0, target, lens
    need = min(2.2, want / max(cur, 0.02))
    best = None
    zs = [need] + [1 + (need - 1) * k / 6 for k in range(5, 0, -1)]
    for z in zs:
        ln = lens * z
        tgt = target.copy()
        for _ in range(3):           # re-tilt: the subjects' top up to HEAD_TOP (heads high, less floor below)
            _key_shot(cam, spec, loc0, tgt, ln, f0, f1, fps)
            U, _ = _measure(sc, cam, frames, must)
            if U is None:
                break
            want_top = min(top_lim - 0.03, HEAD_TOP)
            dzn = U[3] - want_top
            if abs(dzn) < 0.015:
                break
            dist = (tgt - loc0).length
            fwd = (tgt - loc0).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd).normalized()
            dxn = (U[0] + U[2]) / 2 - 0.5
            tgt = tgt + up * (0.8 * dzn * dist * 36 / ln) + right * (0.8 * dxn * dist * 36 * 9 / 16 / ln)
        ok, U = _fit_state(sc, cam, frames, must, top_lim)
        if ok:
            best = (z, tgt, ln)
            break
    if best:
        z, target, lens = best
        hts = _char_heights(sc, cam, frames, must)
        log["size_zoom"] = round(z, 2)
    _key_shot(cam, spec, loc0, target, lens, f0, f1, fps)
    hts = _char_heights(sc, cam, frames, must)
    log["size"] = round(hts.get("host", 1.0) if shot == "medium" else min(hts.values()), 3)
    log["heights"] = {k: round(v, 3) for k, v in hts.items()}
    return loc0, target, lens


def _hidden(sc, cam, subj, mine):
    """True when scenery (not a subject, not a render-hidden prop) blocks the camera's view of both the subject's
    middle and its head height: the subject is in frame but not seen (e.g. the camera is inside a bush)."""
    objs = [o for o in subj["objs"] if o.type == "MESH"]
    if not objs:
        return False
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    mid = (lo + hi) / 2
    probes = [mid, Vector((mid.x, mid.y, lo.z + 0.75 * (hi.z - lo.z)))]
    dg = bpy.context.evaluated_depsgraph_get()
    org = cam.matrix_world.translation
    blocked = 0
    for p in probes:
        d = p - org
        hit, _, _, _, ob, _ = sc.ray_cast(dg, org, d.normalized(), distance=max(0.0, d.length - 0.05))
        if hit and ob is not None and ob.name not in mine and not ob.original.hide_render:
            blocked += 1
    return blocked == len(probes)


def write_framing(sc, cam, n, out, step=3):
    frames = list(range(1, n + 1, step)) + ([n] if (n - 1) % step else [])
    rows = []
    for f in frames:
        sc.frame_set(f)
        subs = []
        mine = {o.name for x in SUBJECTS for o in x["objs"]}
        for s in SUBJECTS:
            b = _ndc_box(sc, cam, s["objs"])
            try:
                hid = bool(b) and _hidden(sc, cam, s, mine)
            except Exception:
                hid = False
            subs.append(dict(label=s["label"], kind=s["kind"], box=[round(v, 4) for v in b] if b else None,
                             face=[round(v, 4) for v in _face_box(sc, cam, s, b)] if b and _face_box(sc, cam, s, b) else None,
                             hidden=hid, arrive=round((_arrive_frame(s) - 1) / sc.render.fps, 2)))
        rows.append(dict(f=f, subjects=subs))
    json.dump(dict(fps=sc.render.fps, n=n, shots=SHOT_LOG, frames=rows), open(os.path.join(out, "framing.json"), "w"))

def _host_at(sc, base, f):
    """Where the host stands at frame f (it may walk with "to"): shots are planned around the host's place in the
    middle of the shot, not its start (a close shot planned at the start would end inside / behind a walking host)."""
    hs = next((x for x in SUBJECTS if x["kind"] == "host"), None)
    if not hs or not hs["objs"]:
        return base
    sc.frame_set(max(1, f))
    pts = [o.matrix_world @ Vector(c) for o in hs["objs"] if o.type == "MESH" for c in o.bound_box]
    if not pts:
        return base
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2; cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    if (Vector((cx, cy)) - Vector((base.x, base.y))).length < 0.05:
        return base
    return Vector((cx, cy, base.z))


def key_camera(sc, cam_spec, bibi_base, n, fps):
    """Keys the camera on every frame. cam_spec: one shot dict or a list of shots with "at" (hard cuts)."""
    cam = sc.camera
    cam0, rot0, lens0 = cam.location.copy(), cam.rotation_euler.copy(), cam.data.lens
    shots = camera_shots(cam_spec)
    if PORTRAIT:   # 9:16: no shot that hides the action or the subject (over-the-shoulder, eyes-only close-ups)
        for s_ in shots:
            if s_.get("shot") == "over_shoulder":
                s_["shot"] = "medium"; s_["was"] = "over_shoulder"
            elif s_.get("shot") == "extreme_close":
                s_["shot"] = "close"; s_["was"] = "extreme_close"
    plans = []
    starts0 = [int(round(s_["at"] * fps)) + 1 for s_ in shots] + [n + 1]
    for i, s in enumerate(shots):   # every shot is planned from the set camera's own direction
        cam.location, cam.rotation_euler = cam0, rot0
        bpy.context.view_layer.update()
        plans.append(_shot(cam, cam0, lens0, s, _host_at(sc, bibi_base, (starts0[i] + min(n, starts0[i + 1] - 1)) // 2)))
    cam.location, cam.rotation_euler = cam0, rot0
    bpy.context.view_layer.update()
    starts = [int(round(s["at"] * fps)) + 1 for s in shots] + [n + 1]
    for i, (spec, (loc0, target, lens)) in enumerate(zip(shots, plans)):
        f0, f1 = max(1, starts[i]), min(n, starts[i + 1] - 1)
        if f1 < f0:
            continue
        if PORTRAIT and SUBJECTS:
            loc0, target, lens = _solve_shot(sc, cam, spec, (loc0, target, lens), f0, f1, fps)
        _key_shot(cam, spec, loc0, target, lens, f0, f1, fps)


WALKING = {"walk", "run", "hop", "tiptoe"}


def _key_shot(cam, spec, loc0, target, lens, f0, f1, fps):
    move = spec.get("move", "static"); amt = spec.get("amount", 1.0)
    follow = 0.0
    if HOST_PATH and spec.get("shot", "wide") != "wide" and set(HOST_ACTIONS) & WALKING:
        a_, b_ = HOST_PATH[max(0, f0 - 1)], HOST_PATH[min(len(HOST_PATH) - 1, f1 - 1)]
        if math.hypot(b_[0] - a_[0], b_[1] - a_[1]) > 0.25:
            follow = FOLLOW_K
    fwd = (target - loc0).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    m = f1 - f0 + 1
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(1, m - 1); e = k * k * (3 - 2 * k)
        loc, tgt, ln = loc0.copy(), target.copy(), lens
        if move in ("quick_zoom", "quick_zoom_out"):   # a fast, snappy lens zoom over QUICK s, then it holds
            q = min(1.0, (f - f0) / max(1.0, QUICK * fps)); q = 1 - (1 - q) ** 3
            z = 1 + 0.5 * amt * (q if move == "quick_zoom" else 1 - q)
            ln = lens * z
        elif move == "push_in": loc = loc0 + (target - loc0) * 0.16 * amt * e
        elif move == "pull_out": loc = loc0 + (target - loc0) * 0.16 * amt * (1 - e)
        elif move in ("pan_left", "pan_right"):
            d = (-1 if move == "pan_left" else 1) * 0.35 * amt * (e - 0.5); loc = loc0 + right * d; tgt = target + right * d
        elif move in ("orbit_left", "orbit_right"):
            a = D((-1 if move == "orbit_left" else 1) * 8 * amt * (e - 0.5)); v = loc0 - target
            loc = target + Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), v.z))
        elif move == "rise": loc = loc0 + Vector((0, 0, 0.25 * amt * e)); tgt = target + Vector((0, 0, 0.1 * amt * e))
        elif move == "handheld":  # slow, small shake (smooth sines, no jitter), plus a slight creep forward
            t = (f - 1) / fps; j = 0.012 * amt
            loc = loc0 + (target - loc0) * 0.05 * e + Vector((j * math.sin(2.1 * t) + 0.5 * j * math.sin(5.3 * t + 1),
                                                              0.5 * j * math.sin(1.7 * t + 2), j * math.sin(2.9 * t + 0.5)))
            tgt = target + Vector((1.5 * j * math.sin(1.3 * t + 0.3), 0, 1.5 * j * math.sin(1.9 * t + 1.2)))
        elif move == "reveal":  # starts looking away (to the side), swings onto the subject while pulling back a little
            off = right * (-1.1 * amt * (1 - e)); loc = loc0 + (target - loc0) * 0.12 * (1 - e); tgt = target + off
        elif move != "static":
            raise ValueError(f"unknown camera move '{move}'")
        if follow:     # track the walking host (relative to where it was when the shot started)
            a_, b_ = HOST_PATH[max(0, f0 - 1)], HOST_PATH[min(len(HOST_PATH) - 1, f - 1)]
            dv = Vector((b_[0] - a_[0], b_[1] - a_[1], 0)) * follow
            loc = loc + dv; tgt = tgt + dv
        cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = ln
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


# ---------------------------------------------------------------- main
def visibility(objs, spec, fps):
    """Optional "from"/"until" seconds on a prop -> keyed hide_render."""
    a, b = spec.get("from"), spec.get("until")
    if a is None and b is None:
        return
    keys = [(1, a is None)]
    if a is not None: keys.append((int(a * fps) + 1, True))
    if b is not None: keys.append((int(b * fps) + 1, False))
    for o in objs:  # boolean keys are constant (no in-between values)
        for f, vis in keys:
            o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)


# ---------------------------------------------------------------- staging precheck (before the render)
# Every required character >= 70 % visible (in frame and not covered), every required thing in frame and not covered,
# and for a hand action the acting paw in frame, uncovered and within reach of the thing. A failure comes back with
# a staging fix (move a friend / thing sideways, move the thing in reach and to the camera side, or a wider shot);
# engine/build.py applies it and runs the scene again (normal-lens rule unchanged: the camera solver re-frames).
PROP_OF = {}          # mesh name -> prop index
FACE_LOG = []
RIG_B = {}            # the host rig (generic keys "Bibi_Hand.R"...)
SEE_THROUGH = set()   # airy props (rain, bubbles, sparkles...): rays pass through them
CHAR_MIN, ITEM_MIN, HAND_MIN = 0.70, 0.50, 0.50
ITEM_IN_FRAME = 0.85  # a required thing is (almost) whole on screen, not cut by the frame edge
FACE_MIN = 0.85       # the host's face (eyes, beak / nose): a thing in front of it hides who is acting
HUG_COVER = 0.35        # ...or this much when the host hugs that friend (its arm round the host is the point)
HOST_PROP_COVER = 0.12  # a prop (not one the host holds) may hide at most this much of the host
REACH_GAP = 0.16      # m: paw to the thing for reach / pick_up / open_lid / give
HAND_ACTS = {"reach", "point", "pick_up", "open_lid", "give", "hold_up", "read", "knock", "bring"}
HOLD_ACTS = {"reach", "point", "pick_up", "open_lid", "read", "give", "bring"}   # key pose held >= HOLD_S, checked
HOLD_S, HOLD_MOVE = 0.5, 0.08   # s the key pose holds; m the acting paw may drift meanwhile (a lifting lid: ~5.5 cm)
NEAR_ACTS = {"reach", "pick_up", "open_lid", "knock"}
IN_PAW = {"carrot", "toothbrush", "brush", "umbrella", "towel_in_hands", "watering_can", "pointer", "snack"}   # always in the host's paw: dx / dy do not move them
WIDER = {"extreme_close": "close", "close": "medium", "over_shoulder": "medium", "medium": "full", "full": "wide"}
PRECHECK_ROUNDS = 3
DIGIT_MIN = 0.07     # a counting card's number is at least this share of the frame height (readable on a phone)


def _points(objs, dg, cap=180):
    """Points spread evenly over the objects' surface (by area: a dense eye mesh counts no more than a plain belly)."""
    polys, extra = [], []
    for o in objs:
        if o.hide_render or o.matrix_world.to_scale().length < 1e-3:
            continue
        if o.type != "MESH":     # a text / curve object (a big letter): a 3x3x3 grid through its box
            bb = [Vector(c) for c in o.bound_box]
            lo = Vector([min(c[i] for c in bb) for i in range(3)]); hi = Vector([max(c[i] for c in bb) for i in range(3)])
            extra += [o.matrix_world @ Vector((lo.x + (hi.x - lo.x) * a, lo.y + (hi.y - lo.y) * b, lo.z + (hi.z - lo.z) * c))
                      for a in (0.1, 0.5, 0.9) for b in (0.1, 0.5, 0.9) for c in (0.1, 0.5, 0.9)]
            continue
        try:
            me = o.evaluated_get(dg).data
        except Exception:
            me = o.data
        mw = o.matrix_world; sc2 = (sum(mw.to_scale()) / 3) ** 2
        polys += [(pg.area * sc2, mw @ pg.center) for pg in me.polygons]
    pts = list(extra)
    total = sum(a for a, _ in polys)
    if polys and total > 0:
        step = total / cap; acc = 0.0; nxt = step / 2
        for a, c in polys:
            acc += a
            while acc >= nxt:
                pts.append(c); nxt += step
    return pts


def _grid(objs, k=5):
    """Even points through the objects' joint box (a face: every part counts the same, however dense its mesh)."""
    bb = [o.matrix_world @ Vector(c) for o in objs if not o.hide_render for c in o.bound_box]
    if not bb:
        return []
    lo = Vector([min(c[i] for c in bb) for i in range(3)]); hi = Vector([max(c[i] for c in bb) for i in range(3)])
    q = [0.1 + 0.8 * i / (k - 1) for i in range(k)]
    return [Vector((lo.x + (hi.x - lo.x) * a, lo.y + (hi.y - lo.y) * b, lo.z + (hi.z - lo.z) * c)) for a in q for b in (0.2, 0.5) for c in q]


def _flat_blockers(sc, cam, own):
    """Text / curve props (big letters, numbers): the ray test does not hit them, so their screen box and nearest depth."""
    from bpy_extras.object_utils import world_to_camera_view
    out = []
    for o in bpy.data.objects:
        if o.type in ("FONT", "CURVE") and o.name in PROP_OF and o.name not in own and not o.hide_render \
                and o.matrix_world.to_scale().length > 1e-3:
            vs = [world_to_camera_view(sc, cam, o.matrix_world @ Vector(c)) for c in o.bound_box]
            if all(v.z > 0 for v in vs):
                out.append((o.name, min(v.x for v in vs), min(v.y for v in vs), max(v.x for v in vs), max(v.y for v in vs),
                            min(v.z for v in vs)))
    return out


def _seen(sc, cam, objs, own, dg, pts=None):
    """-> (visible share, in-frame share, {blocker mesh name: count}) of a subject's surface points from the camera."""
    from bpy_extras.object_utils import world_to_camera_view
    pts = pts if pts is not None else _points(objs, dg)
    if not pts:
        return 1.0, 1.0, {}
    org = cam.matrix_world.translation
    flat = _flat_blockers(sc, cam, own)
    vis = inside = 0; blk = {}
    for pt in pts:
        v = world_to_camera_view(sc, cam, pt)
        if not (v.z > 0 and 0 <= v.x <= 1 and 0 <= v.y <= 1):
            continue
        inside += 1
        d = pt - org; dist = d.length - 0.012; dirn = d.normalized(); o0 = org.copy(); hit_by = None
        fb = next((f_[0] for f_ in flat if f_[1] <= v.x <= f_[3] and f_[2] <= v.y <= f_[4] and f_[5] < v.z - 0.02), None)
        if fb:
            blk[fb] = blk.get(fb, 0) + 1
            continue
        for _ in range(5):
            hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, o0, dirn, distance=max(0.0, dist - (o0 - org).length))
            if not hit or ob is None:
                break
            nm = ob.original.name
            if nm in own:
                break
            if ob.original.hide_render or nm in SEE_THROUGH or ob.original.dimensions.z < 0.03:   # rugs / mats: flat
                o0 = loc + dirn * 0.003; continue
            hit_by = nm; break
        if hit_by:
            blk[hit_by] = blk.get(hit_by, 0) + 1
        else:
            vis += 1
    return vis / len(pts), inside / len(pts), blk


def _who(name):
    if name in PROP_OF:
        return PROP_OF[name]
    hs = next((x for x in SUBJECTS if x["kind"] == "host"), None)
    if hs and name in {o.name for o in hs["objs"]}:
        return "host"
    return "scenery"


def _span(objs, axis):
    vals = [(o.matrix_world @ Vector(c)).dot(axis) for o in objs if o.type == "MESH" and not o.hide_render for c in o.bound_box]
    return (min(vals), max(vals)) if vals else (0.0, 0.0)


def _apart(sc, cam, f, mover, other, stage, ctx, toward=True):
    """New (dx, dy) for prop `mover` so that, seen from the camera, it overlaps `other` (objs) by <= 30 % of its width:
    sideways along the camera's right axis, plus a little towards the camera (diagonal, never straight behind)."""
    sc.frame_set(f)
    spec = stage["props"][mover]
    right = cam.matrix_world.to_3x3().col[0].normalized()
    mo = [o for o in _meshes([o for o in bpy.data.objects if PROP_OF.get(o.name) == mover])]
    a0, a1 = _span(mo, right); b0, b1 = _span(other, right)
    w = max(0.05, a1 - a0)
    ca, cb = (a0 + a1) / 2, (b0 + b1) / 2
    a = D(ctx["bibi_rot"]); hx = Vector((math.cos(a), math.sin(a), 0))   # the host's +dx axis in the world
    k = hx.dot(right)
    dxs = float(spec.get("dx", 0) or 0)
    hs_ = next((x for x in SUBJECTS if x["kind"] == "host"), None)
    if hs_ and other is hs_["objs"] and abs(dxs) > 0.05 and abs(k) > 0.3:
        sgn = (1 if dxs > 0 else -1) * (1 if k > 0 else -1)      # away from the host: outward, the side it already is on
    else:
        sgn = (1 if ca >= cb else -1) if abs(ca - cb) > 0.02 else (1 if dxs >= 0 else -1)
    walk = Vector((HOST_PATH[-1][0], HOST_PATH[-1][1], 0)) if HOST_PATH else Vector((0, 0, 0))
    if walk.dot(right) ** 2 > 0.25 ** 2 and spec.get("move") != "hold_paw":   # a real walk, not a pose's little step
        # the host walks: a friend goes AHEAD of it (it leads, the host follows), never back behind it
        sgn = 1 if walk.dot(right) > 0 else -1
        sc.frame_set(sc.frame_end); e0, e1 = _span(other, right); a0, a1 = _span(mo, right); sc.frame_set(f)
        need_ahead = (e1 - a0) if sgn > 0 else (a1 - e0)       # clear the host's END position: it walks up behind
    need = (b1 - 0.3 * w - a0) if sgn > 0 else (a1 - (b0 + 0.3 * w))
    if "need_ahead" in locals():
        need = need_ahead
    need = max(0.08, need + 0.05)
    dx0 = dx = float(spec.get("dx", 0.0) or 0.0); dy = float(spec.get("dy", 0.0) or 0.0)
    if abs(k) > 0.3:      # small steps (<= 0.22 m a round): the precheck runs again and stops at the first clear spot
        step_ = sgn * (need if "need_ahead" in locals() else min(need, 0.22)) / k
        dx += step_ if "need_ahead" in locals() else max(-0.3, min(0.3, step_))
    dx = max(-1.0, min(1.0, dx))
    to = None
    left = need - abs((dx - dx0) * k)
    hb = stage.get("bibi", {})
    if left > 0.02 and "need_ahead" in locals() and hb.get("to"):
        # the friend cannot go further out (a vertical frame is narrow): the host stops shorter instead
        x0, y0 = hb.get("pos") or SPOTS[stage["set"]][hb.get("spot", "center")]["pos"]
        wv = Vector((hb["to"][0] - x0, hb["to"][1] - y0, 0)); L = wv.length
        if L > 0.05:
            keep = max(0.0, L - left / max(0.3, abs(wv.normalized().dot(right))))
            to = [round(x0 + wv.x / L * keep, 3), round(y0 + wv.y / L * keep, 3)]
    return round(dx, 3), round(max(-0.45, dy - 0.08) if toward else min(0.3, max(dy, 0.0) + 0.05), 3), to


def _shot_at(f):
    return next((i for i, s in enumerate(SHOT_LOG) if s.get("f0", 1) <= f <= s.get("f1", 10 ** 6)), None)


def _hand_frame(stage, n, fps):
    acts = stage.get("bibi", {}).get("action", "idle")
    seq = [{"action": acts, "at": 0}] if isinstance(acts, str) else \
        [a if isinstance(a, dict) else {"action": a, "at": 0} for a in (acts or [])]
    seq = sorted(seq, key=lambda a: a.get("at", 0))
    for i, a in enumerate(seq):
        if a.get("action") in HAND_ACTS:
            hold = {"pick_up": 2.0, "open_lid": 1.1, "knock": KNOCK_TAPS[0], "bring": BRING_WALK + 0.5}.get(a["action"], 0.8)
            t = a.get("at", 0) + hold - (1.0 if SCENE_ID == 1 and a.get("at", 0) == 0 and a["action"] in START_NOW else 0.0)
            nxt = seq[i + 1].get("at") if i + 1 < len(seq) else None
            HAND_NEXT[0] = int(round(float(nxt) * fps)) + 1 if isinstance(nxt, (int, float)) else n + 1
            return a["action"], max(1, min(n, int(round(t * fps)) + 1))
    return None, None


HAND_NEXT = [10 ** 6]   # frame where the action after the hand action starts (its key pose must hold until then)


def staging_precheck(sc, cam, stage, ctx, n, fps):
    dg = bpy.context.evaluated_depsgraph_get()
    problems, checks, fix = [], [], {}
    hs = next((x for x in SUBJECTS if x["kind"] == "host"), None)
    shots = camera_shots(stage.get("camera", {}))
    for si, sh in enumerate(SHOT_LOG):
        f0, f1 = sh.get("f0", 1), sh.get("f1", n)
        must = shot_subjects(sh.get("shot"))
        close = sh.get("shot") in ("close", "extreme_close")
        held_names = {o.name for o in bpy.data.objects if isinstance(PROP_OF.get(o.name), int)
                      and isinstance(stage["props"][PROP_OF[o.name]], dict)
                      and (stage["props"][PROP_OF[o.name]].get("place") in ("hand", "paws")
                           or stage["props"][PROP_OF[o.name]].get("name") in IN_PAW)}
        for x in must:
            spec = x.get("spec") or {}
            entering = str(spec.get("move", "")).endswith("_in")
            if entering and f1 < _arrive_frame(x):
                continue          # still walking in during this shot: it enters the frame, it need not be whole yet
            frames = [max(_arrive_frame(x), int(f0 + 0.9 * (f1 - f0)))] if entering else \
                sorted({int(f0 + 0.6 * (f1 - f0)), int(f0 + 0.9 * (f1 - f0))})
            if isinstance(spec.get("go"), (int, float)):     # a thing that is put away (into a box) later: seen before it goes
                fg = int(float(spec["go"]) * fps) - 1
                if fg < f0 + 2:
                    continue
                frames = [min(fr, fg) for fr in frames]
            worst = None
            for f in frames:
                sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
                own_ = {o.name for o in x["objs"]} | (held_names if x["kind"] == "host" else set())   # a held thing is not in the way
                share, inside, blk = _seen(sc, cam, x["objs"], own_, dg)
                if worst is None or share < worst[1]:
                    worst = (f, share, inside, blk)
            f, share, inside, blk = worst
            covered = 1.0 - (share / inside if inside > 0 else 0.0)
            need = CHAR_MIN if x["kind"] in ("host", "character") else ITEM_MIN
            if x["kind"] == "host" and close:      # a close-up may crop the host's body: only covering counts
                ok = covered <= 1 - CHAR_MIN and inside >= 0.4
            else:
                ok = share >= need and (x["kind"] != "item" or inside >= ITEM_IN_FRAME)
            face_fail = False
            if ok and x["kind"] == "host" and blk:     # a thing standing in front of the host
                held = lambda i: isinstance(stage["props"][i], dict) and stage["props"][i].get("place") in ("hand", "paws")
                tot = sum(blk.values())
                byp = {}
                for nm, c in blk.items():
                    w_ = _who(nm)
                    if isinstance(w_, int) and not held(w_):
                        byp[w_] = byp.get(w_, 0) + c
                if byp and tot:
                    pi_, c_ = max(byp.items(), key=lambda kv: kv[1])
                    cover = (inside - share) * c_ / tot
                    hugging = "hug" in HOST_ACTIONS and isinstance(stage["props"][pi_], dict) and (
                        stage["props"][pi_].get("name") in ("grownup",) or stage["props"][pi_].get("move") == "hug"
                        or any(s_.get("index") == pi_ and s_["kind"] == "character" for s_ in SUBJECTS))
                    if cover > (HUG_COVER if hugging else HOST_PROP_COVER):    # a hug: the friend's arm is round the host
                        lab = next((s_["label"] for s_ in SUBJECTS if s_.get("index") == pi_), stage["props"][pi_].get("name"))
                        problems.append(f"shot {si + 1} ({sh.get('shot')}): {lab} hides {cover:.0%} of the host (max {HOST_PROP_COVER:.0%})")
                        if not stage["props"][pi_].get("pos") and stage["props"][pi_].get("place") != "wall":
                            mdx, mdy, _ = _apart(sc, cam, f, pi_, x["objs"], stage, ctx, toward=False)
                            fix.setdefault("props", {})[str(pi_)] = (mdx, mdy)
                        ok = False; face_fail = True
            if ok and x["kind"] == "host" and x.get("face"):     # the face itself must be seen
                fobj = x["face"]; fshare, finside, fblk = _seen(sc, cam, fobj, {o.name for o in x["objs"]}, dg, pts=_grid(fobj))
                FACE_LOG.append(dict(shot=si, frame=f, face_visible=round(fshare, 2), face_in_frame=round(finside, 2),
                                     blockers={k: v for k, v in fblk.items()}))
                if finside > 0.5 and fshare < FACE_MIN:
                    top = max(fblk.items(), key=lambda kv: kv[1])[0] if fblk else None
                    by = _who(top) if top else None
                    lab = next((s_["label"] for s_ in SUBJECTS if s_.get("index") == by), by) if by is not None else None
                    problems.append(f"shot {si + 1} ({sh.get('shot')}): the host's face is only {fshare:.0%} visible"
                                    + (f" (covered by {lab})" if lab else ""))
                    if isinstance(by, int) and isinstance(stage["props"][by], dict) and not stage["props"][by].get("pos") \
                            and stage["props"][by].get("place") not in ("hand", "paws", "wall") and stage["props"][by].get("name") not in IN_PAW:
                        mdx, mdy, _ = _apart(sc, cam, f, by, x["objs"], stage, ctx, toward=False)
                        fix.setdefault("props", {})[str(by)] = (mdx, mdy)
                    ok = False; face_fail = True
            row = dict(shot=si, kind=x["kind"], label=x["label"], frame=f, visible=round(share, 2),
                       in_frame=round(inside, 2), ok=ok)
            if face_fail:
                row["face"] = problems[-1]
            if not ok and not face_fail:
                top = max(blk.items(), key=lambda kv: kv[1])[0] if blk else None
                by = _who(top) if top else None
                row["covered_by"] = (SUBJECTS[[s.get("index") for s in SUBJECTS].index(by)]["label"]
                                     if isinstance(by, int) and by in [s.get("index") for s in SUBJECTS] else by)
                if spec.get("name") in IN_PAW:
                    problems.append(f"{x['label']} is a thing the host always holds in a paw (dx / dy cannot move it)")
                problems.append(f"shot {si + 1} ({sh.get('shot')}): {x['label']} only {share:.0%} visible"
                                + (f" (covered by {row['covered_by']})" if by is not None and covered > 0.15 else " (out of frame)"))
                if by == "scenery" and covered > 0.15 and top in bpy.data.objects:
                    bo = bpy.data.objects[top]
                    if max(bo.dimensions) < 2.5 and not bo.name.lower().startswith(("floor", "ground", "wall", "sky")):
                        fix.setdefault("hide", [])
                        if bo.name not in fix["hide"]:
                            fix["hide"].append(bo.name)          # a small set piece between the camera and the stage
                    elif si < len(shots) and WIDER.get(shots[si].get("shot", "medium")):
                        cam_fix = fix.setdefault("camera", [dict(s_) for s_ in shots])
                        cam_fix[si] = {k: v for k, v in cam_fix[si].items() if k != "move"} | {"shot": WIDER[shots[si].get("shot", "medium")]}
                elif by is not None and covered > 0.15:
                    mover, other = (x.get("index"), (SUBJECTS[[s.get("index") for s in SUBJECTS].index(by)]["objs"]
                                    if isinstance(by, int) and by in [s.get("index") for s in SUBJECTS] else
                                    (hs["objs"] if by == "host" else None)))
                    if x["kind"] == "host" and isinstance(by, int):     # a thing in front of the host moves, not the host
                        mover, other = by, hs["objs"]
                    occ = next((s_ for s_ in SUBJECTS if s_.get("index") == by), None) if isinstance(by, int) else None
                    if x["kind"] == "item" and occ is not None and occ["kind"] == "character" and isinstance(mover, int) \
                            and isinstance(stage["props"][mover], dict) and not stage["props"][mover].get("pos") \
                            and stage["props"][mover].get("place") not in ("hand", "paws", "wall") and stage["props"][mover].get("name") not in IN_PAW:
                        # a thing covered by a friend (who may walk over it): it comes forward, in front of the friend
                        pm = stage["props"][mover]
                        fix.setdefault("props", {})[str(mover)] = (float(pm.get("dx", 0) or 0),
                                                                   round(max(-0.5, float(pm.get("dy", 0) or 0) - 0.16), 3))
                        mover = None
                    if isinstance(mover, int) and other and isinstance(stage["props"][mover], dict) \
                            and not stage["props"][mover].get("pos") \
                            and stage["props"][mover].get("place") not in ("hand", "paws", "wall") and stage["props"][mover].get("name") not in IN_PAW:
                        mdx, mdy, mto = _apart(sc, cam, f, mover, other, stage, ctx)
                        fix.setdefault("props", {})[str(mover)] = (mdx, mdy)
                        if mto:
                            fix["host_to"] = mto
                elif inside < need and si < len(shots):
                    wider = WIDER.get(shots[si].get("shot", "medium"))
                    if wider:
                        cam_fix = fix.setdefault("camera", [dict(s_) for s_ in shots])
                        cam_fix[si] = {k: v for k, v in cam_fix[si].items() if k != "move"} | {"shot": wider}
            checks.append(row)
    # 9:16 size and edges (owner's review): medium = host 45-60 % of the frame height; wide / full = every named
    # character >= ~20 %; the host never cut by a side edge (close-ups too)
    TIGHTER = {"wide": "full", "full": "medium"}
    for si, sh in enumerate(SHOT_LOG):
        f0, f1 = sh.get("f0", 1), sh.get("f1", n)
        frs = sorted(set(range(f0, f1 + 1, 2)) | {f1})
        kind = sh.get("shot")
        if PORTRAIT and hs:
            HB = _host_box(sc, cam, frs)
            if HB and (HB[0] < HOST_SIDE_M - 0.025 or HB[2] > 1 - HOST_SIDE_M + 0.025):
                edge = "left" if HB[0] < HOST_SIDE_M - 0.025 else "right"
                problems.append(f"shot {si + 1} ({kind}): the host is cut by the {edge} frame edge")
                checks.append(dict(shot=si, kind="edge", label="host", box=[round(v, 3) for v in HB], ok=False))
                if si < len(shots) and WIDER.get(shots[si].get("shot", "medium")):
                    cam_fix = fix.setdefault("camera", [dict(s_) for s_ in shots])
                    cam_fix[si] = {k: v for k, v in cam_fix[si].items() if k != "move"} | {"shot": WIDER[shots[si].get("shot", "medium")]}
        if not PORTRAIT or kind not in ("medium", "full", "wide"):
            continue
        hts = _char_heights(sc, cam, frs, shot_subjects(kind))
        if not hts:
            continue
        if kind == "medium":     # a two-shot (a friend beside the host) is limited by the 9:16 width: "about" 45 %
            lab, h = "host", hts.get("host", 1.0)
            lim = SIZE_FAIL["medium"] - (0.04 if len(hts) > 1 else 0.0)
        else:
            lab, h = min(hts.items(), key=lambda kv: kv[1]); lim = SIZE_FAIL["wide"]
        ok = h >= lim
        checks.append(dict(shot=si, kind="size", label=lab, height=round(h, 3), need=lim, ok=ok))
        if ok:
            continue
        problems.append(f"shot {si + 1} ({kind}): {lab} is only {h:.0%} of the frame height (needs "
                        f"{'45-60' if kind == 'medium' else '20'} %): bring friends / things nearer the host")
        # fix: everything placed beside the host comes nearer (a narrower group lets the camera close in);
        # a wide / full shot with a tiny friend also becomes one step tighter
        moved = False
        for pi_, p_ in enumerate(stage.get("props") or []):
            if not isinstance(p_, dict) or p_.get("pos") or p_.get("place") in ("hand", "paws", "wall") \
                    or p_.get("name") in IN_PAW or not isinstance(p_.get("dx"), (int, float)):
                continue
            cur = fix.get("props", {}).get(str(pi_))
            dx, dy = cur if cur else (float(p_["dx"]), float(p_.get("dy", 0) or 0))
            near_ = 0.33 if p_.get("name") != "grownup" else 0.5      # side by side, never inside the host
            if abs(dx) > near_ + 0.02:
                fix.setdefault("props", {})[str(pi_)] = (round((abs(dx) - min(0.12, abs(dx) - near_)) * (1 if dx > 0 else -1), 3), dy)
                moved = True
        if kind != "medium" and si < len(shots) and TIGHTER.get(shots[si].get("shot", "wide")) and (not moved or h < lim * 0.7):
            cam_fix = fix.setdefault("camera", [dict(s_) for s_ in shots])
            cam_fix[si] = dict(cam_fix[si]) | {"shot": TIGHTER[shots[si].get("shot", "wide")]}
    # counting cards: the number reads at phone size (its height on screen >= DIGIT_MIN of the frame), whole number in frame
    from bpy_extras.object_utils import world_to_camera_view
    for pi_, spec_ in enumerate(stage.get("props") or []):
        if not (isinstance(spec_, dict) and spec_.get("name") == "count_card" and spec_.get("mode") != "line"
                and spec_.get("digit", True)):
            continue
        digs = [o for o in bpy.data.objects if PROP_OF.get(o.name) == pi_ and o.parent is not None
                and o.parent.name.endswith("Digit") and o.parent.name.startswith("Prop_Count")]
        if not digs:
            continue
        worst = None
        for sh in SHOT_LOG:
            f = int(sh.get("f0", 1) + 0.9 * (sh.get("f1", n) - sh.get("f0", 1)))
            sc.frame_set(f)
            vs = [world_to_camera_view(sc, cam, o.matrix_world @ Vector(c)) for o in digs for c in o.bound_box]
            hgt = max(v.y for v in vs) - min(v.y for v in vs)
            inside = all(-0.01 <= v.x <= 1.01 and -0.01 <= v.y <= 1.01 and v.z > 0 for v in vs)
            if worst is None or (hgt, inside) < (worst[0], worst[1]):
                worst = (hgt, inside, f)
        hgt, inside, f = worst
        row = dict(kind="number", label=f"count_card {spec_.get('n')}", frame=f, height=round(hgt, 3), in_frame=inside,
                   ok=hgt >= DIGIT_MIN and inside)
        checks.append(row)
        if not row["ok"]:
            problems.append(f"the number {spec_.get('n')} on the counting card is "
                            + (f"too small ({hgt:.0%} of the frame height, needs {DIGIT_MIN:.0%})" if inside else "cut by the frame edge"))
            if not spec_.get("pos"):
                dx = float(spec_.get("dx", 0.6) or 0.6)
                fix.setdefault("size", {})[str(pi_)] = round(min(1.45, float(spec_.get("size", 1.0)) * 1.2), 2)
                fix.setdefault("props", {})[str(pi_)] = (round(dx - 0.08 * (1 if dx > 0 else -1), 3), float(spec_.get("dy", -0.3)))
    # the acting paw: in frame, not covered, within reach of the thing
    act, fa = _hand_frame(stage, n, fps)
    if act and hs:
        sc.frame_set(fa); dg = bpy.context.evaluated_depsgraph_get()
        sides = ["R" if ACTION_SIDE > 0 else "L"] if act in ("reach", "point", "open_lid", "knock") else (["R"] if act == "bring" else ["R", "L"])
        best = None
        for sd_ in sides:
            hand = RIG_B.get(f"Bibi_Hand.{sd_}")
            if hand is None:
                continue
            hm = _meshes([hand]) or [hand]
            held = {o.name for o in bpy.data.objects if TARGET and PROP_OF.get(o.name) == TARGET["index"]}
            held |= {o.name for o in bpy.data.objects if isinstance(PROP_OF.get(o.name), int)
                     and isinstance(stage["props"][PROP_OF[o.name]], dict)
                     and stage["props"][PROP_OF[o.name]].get("place") in ("hand", "paws")}
            share, inside, blk = _seen(sc, cam, hm, {o.name for o in hm} | held, dg)   # a paw on the thing it uses is fine
            if best is None or share > best[1]:
                best = (sd_, share, inside, blk, hand)
        if best:
            sd_, share, inside, blk, hand = best
            row = dict(kind="hand", label=f"{act} paw", frame=fa, visible=round(share, 2), in_frame=round(inside, 2))
            gap = None
            if TARGET and act in NEAR_ACTS | {"give", "bring"}:
                tobjs = [o for o in bpy.data.objects if PROP_OF.get(o.name) == TARGET["index"] and o.type == "MESH"]
                if tobjs:
                    pts = [o.matrix_world @ Vector(c) for o in tobjs for c in o.bound_box]
                    lo = Vector([min(p_[i] for p_ in pts) for i in range(3)]); hi = Vector([max(p_[i] for p_ in pts) for i in range(3)])
                    hp_ = hand.matrix_world.translation
                    q = Vector([max(lo[i], min(hi[i], hp_[i])) for i in range(3)])
                    gap = (hp_ - q).length; row["gap_m"] = round(gap, 3)
            # the key pose holds >= HOLD_S: the paw drifts < HOLD_MOVE over the next 0.5 s, inside the scene and before
            # the next action starts (checked, not just logged)
            hf = int(round(HOLD_S * fps))
            p0 = hand.matrix_world.translation.copy(); sc.frame_set(min(n, fa + hf))
            row["hold_move_m"] = round((hand.matrix_world.translation - p0).length, 3); sc.frame_set(fa)
            room = min(n, HAND_NEXT[0] - 1) - fa
            row["hold_s"] = round(max(0, room) / fps, 2)
            hold_ok = act not in HOLD_ACTS or (row["hold_move_m"] <= HOLD_MOVE and room >= hf)
            if not hold_ok:
                if room < hf:
                    problems.append(f"the {act} pose holds only {max(0, room) / fps:.1f} s before the "
                                    f"{'scene ends' if HAND_NEXT[0] > n else 'next action'} (needs {HOLD_S:g} s): start "
                                    f"it earlier, give the scene more words or move the next action later")
                else:
                    problems.append(f"the {act} paw keeps moving ({row['hold_move_m']:.2f} m in {HOLD_S:g} s): its key "
                                    f"pose does not hold")
            row["ok"] = share >= HAND_MIN and (gap is None or gap <= REACH_GAP) and hold_ok
            if share < HAND_MIN:
                si = _shot_at(fa)
                covered = 1.0 - (share / inside if inside > 0 else 0.0)
                problems.append(f"the {act} paw is {'covered' if covered > 0.3 else 'out of frame'} ({share:.0%} visible)")
                if covered > 0.3 and TARGET and not stage["props"][TARGET["index"]].get("pos"):
                    tp = fix.setdefault("props", {}).get(str(TARGET["index"]))
                    dx = tp[0] if tp else TARGET["dx"]
                    fix["props"][str(TARGET["index"])] = (round(max(0.32, abs(dx)) * (1 if dx >= 0 else -1), 3),
                                                          round(min(TARGET["dy"], 0.0) - 0.12, 3))   # camera side
                elif si is not None and si < len(shots) and WIDER.get(shots[si].get("shot", "medium")):
                    cam_fix = fix.setdefault("camera", [dict(s_) for s_ in shots])
                    cam_fix[si] = {k: v for k, v in cam_fix[si].items() if k != "move"} | {"shot": WIDER[shots[si].get("shot", "medium")]}
            if gap is not None and gap > REACH_GAP:
                problems.append(f"the {TARGET and stage['props'][TARGET['index']].get('name')} is {gap:.2f} m from the {act} paw "
                                f"(max {REACH_GAP:g})")
                if not stage["props"][TARGET["index"]].get("pos"):
                    tp = fix.setdefault("props", {}).get(str(TARGET["index"]))
                    dx, dy = tp if tp else (TARGET["dx"], TARGET["dy"])
                    step = min(abs(dx) - 0.28, gap - REACH_GAP * 0.6)
                    spec_t = stage["props"][TARGET["index"]]
                    if step > 0.02:
                        fix["props"][str(TARGET["index"])] = (round(dx - step * (1 if dx > 0 else -1), 3), round(min(dy, 0.0), 3))
                    elif not (stage.get("bibi") or {}).get("to"):
                        # closer sideways would put it inside the host: put the thing where the paw actually is
                        bx, by = (ctx.get("bibi_xy") or (0.0, 0.0))[:2]
                        px, py = hp_.x - bx, hp_.y - by
                        nd = (round(max(0.2, abs(px)) * (1 if px >= 0 else -1), 3), round(max(-0.4, min(0.0, py)), 3))
                        if abs(nd[0] - dx) > 0.03 or abs(nd[1] - dy) > 0.03:
                            fix["props"][str(TARGET["index"])] = nd
                        if act == "pick_up" and spec_t.get("place", "table") == "table" and hp_.z < 0.3:
                            fix.setdefault("place", {})[str(TARGET["index"])] = "floor"   # the paw picks it up low
            checks.append(row)
    fix = {k: v for k, v in fix.items() if v}          # an empty fix is no fix: fail clearly instead of retrying
    return dict(ok=not problems, problems=problems, checks=checks, face=FACE_LOG, fix=fix or None)


def main():
    args = parse_args()
    data = json.load(open(args["scene"])); out = args["out"]; os.makedirs(out, exist_ok=True)
    stage = dict(data["stage"]); fps = data.get("fps", 24); n = max(1, int(round(data["duration"] * fps)))
    FPS_NOW[0] = fps
    stage["bibi"] = stage.get("host") or stage.get("bibi") or {}      # "host" is the new name, "bibi" still works
    sc = bpy.context.scene
    set_name = stage["set"]
    spot_name = stage.get("bibi", {}).get("spot", "center")
    spot = dict(SPOTS[set_name][spot_name])
    if spot.get("layout"):
        LAYOUTS[spot["layout"]]()
    for pre in stage.get("hide", []):
        hide(pre)
    B = append_host(data.get("host", "bibi"))
    RIG_B.update(B)
    for pre in stage.get("hide", []):  # also lets a scene hide host parts, e.g. "Luna_Blanket"
        hide(pre)
    shots = camera_shots(stage.get("camera", {}))
    if all(s.get("shot") == "over_shoulder" for s in shots) and "rot" not in stage["bibi"]:
        stage["bibi"] = dict(stage["bibi"], rot=180)   # over-the-shoulder only: the host looks into the set
    global SCENE_ID, LESSON_SCENE
    SCENE_ID = data.get("id")
    lesson = str(data.get("lesson_item") or "").lower()
    LESSON_SCENE = False
    for pr in stage.get("props", []):
        if not isinstance(pr, dict):
            continue
        if pr.get("name") in LESSON_PROPS:
            LESSON_SCENE = True
            if isinstance(pr.get("z"), (int, float)) and pr["z"] > LESSON_Z_MAX:
                pr["z"] = LESSON_Z_MAX          # floating teaching cards stay near the characters
        if lesson and lesson in {str(pr.get(k, "")).lower() for k in ("shape", "picture", "item", "n", "letter")}:
            LESSON_SCENE = True
    global FOCUS_INDEX
    FOCUS_INDEX = next((int(x["index"]) for x in (data.get("subjects") or []) if x.get("focus")), None)
    base = key_bibi(B, spot, stage, n, fps)
    sc.frame_start, sc.frame_end = 1, n
    sc.frame_set(max(1, n // 2)); bpy.context.view_layer.update()
    hands_mid = (B["Bibi_Hand.L"].matrix_world.translation + B["Bibi_Hand.R"].matrix_world.translation) / 2
    ctx = dict(n=n, fps=fps, hands_mid=hands_mid, bibi_xy=(base.x, base.y),
               bibi_rot=stage.get("bibi", {}).get("rot", spot.get("rot", 0)))
    global HOOK_FRAMES
    HOOK_FRAMES = int(float(data.get("hook_s") or 0) * data.get("fps", 24))
    subj = {int(x["index"]): x for x in (data.get("subjects") or [])}   # engine/build.py: which props must be seen
    SUBJECTS.append(dict(label="host", kind="host", objs=HOST.get("objs", []), face=HOST.get("face")))
    for pi, spec in enumerate(stage.get("props", [])):
        spec = {"name": spec} if isinstance(spec, str) else spec
        if spec["name"] not in PROPS:
            why = ADDON_ERRORS.get(spec["name"])
            raise ValueError(f"unknown prop '{spec['name']}'" + (f" (add-on failed to load: {why})" if why else ""))
        objs = PROPS[spec["name"]](B, ctx, spec)
        for o in _meshes(objs):
            PROP_OF[o.name] = pi
            if spec["name"] in NO_SHADOW:
                SEE_THROUGH.add(o.name)
        if pi in subj:
            SUBJECTS.append(dict(label=subj[pi].get("label", spec["name"]), kind=subj[pi].get("kind", "item"), objs=_meshes(objs),
                                 focus=bool(subj[pi].get("focus")), index=pi, spec=spec))
        if spec["name"] in NO_SHADOW:  # light, airy props: their shadows read as dirt on Bibi
            for o in objs: o.visible_shadow = False
        visibility(objs, spec, fps)
    global PORTRAIT, GROUP, GROUP_TOP
    PORTRAIT = bool(data.get("portrait")) or data.get("height", 720) > data.get("width", 1280)
    dxs = [float(p["dx"]) for p in stage.get("props", []) if isinstance(p, dict) and isinstance(p.get("dx"), (int, float))
           and abs(float(p["dx"])) <= 1.6]
    if dxs:   # host at 0 plus everything placed beside it; ~0.45 m of body width around the outermost ones
        lo, hi = min([0.0] + dxs), max([0.0] + dxs)
        GROUP = ((lo + hi) / 2, hi - lo + 0.45)
    for p in stage.get("props", []):
        if isinstance(p, dict) and p.get("name") == "grownup":
            GROUP_TOP = max(GROUP_TOP, p.get("size", 1.0) * (1.18 if p.get("who") == "grandpa_owl" else 1.47))
    r = sc.render   # resolution first: screen-space add-ons (after_camera) read the frame's aspect
    r.resolution_x, r.resolution_y, r.resolution_percentage = data.get("width", 1280), data.get("height", 720), 100
    key_camera(sc, stage.get("camera", {}), base, n, fps)
    try:
        write_framing(sc, sc.camera, n, out)
    except Exception as e:   # measuring must never cost the scene its render
        print(f"FRAMING_FAILED {type(e).__name__}: {e}", flush=True)
    for mod, parts, actx, spec in ctx.get("_after_camera", []):   # add-ons that place things in screen space
        try:
            mod.after_camera(parts, actx, spec)
        except Exception as e:   # a placement helper must never cost the scene its 3D render
            print(f"ADDON_AFTER_CAMERA_FAILED {spec.get('name')}: {type(e).__name__}: {e}", flush=True)

    if data.get("subjects") is not None:     # Shorts: staging precheck before any frame is rendered
        pre = staging_precheck(sc, sc.camera, stage, ctx, n, fps)
        pre["round"] = int(data.get("precheck_round", 0))
        json.dump(pre, open(os.path.join(out, "precheck.json"), "w"), indent=1)
        if not pre["ok"]:
            if pre.get("fix") and pre["round"] < PRECHECK_ROUNDS:
                print("STAGING_RETRY " + "; ".join(pre["problems"])[:300], flush=True)
                return                                           # engine/build.py applies pre["fix"] and runs again
            soft = [p_ for p_ in pre["problems"] if "of the frame height" in p_]
            if soft and len(soft) == len(pre["problems"]) and not data.get("precheck_only"):
                # a character a little small is a quality note, never a reason to lose the 3D scene (the staging
                # pass already sent it back to REWRITE-STAGE once): render, and say so in the log / review
                pre["soft"] = soft
                json.dump(pre, open(os.path.join(out, "precheck.json"), "w"), indent=1)
                print("STAGING_SOFT " + "; ".join(soft)[:300], flush=True)
            else:
                raise RuntimeError("staging precheck failed: " + "; ".join(pre["problems"])[:300])
        if data.get("precheck_only"):            # engine/build.py --staging: staged and measured, nothing rendered
            print("STAGING_OK", flush=True)
            return

    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = data.get("width", 1280), data.get("height", 720), 100
    r.fps = fps; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 15; r.film_transparent = False
    w_ = sc.world
    if w_ and w_.node_tree and any(l.to_socket.name == "Volume" for l in w_.node_tree.links):  # fog sets (horror)
        for k, v in (("volumetric_tile_size", "4"), ("volumetric_samples", 64)):           # clean fog at 8 samples
            if hasattr(sc.eevee, k):
                setattr(sc.eevee, k, v)
    samples = int(data.get("samples", 8))  # set by engine/build.py (BLENDER_SAMPLES); 8 only for a scene.json without it
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = samples
    frames = data.get("frames") or list(range(1, n + 1))
    if data.get("frames"):
        for f in frames:
            sc.frame_set(f); r.filepath = os.path.join(out, f"f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        r.filepath = os.path.join(out, "f_####.png")
        bpy.ops.render.render(animation=True)
    missing = [f for f in frames if not os.path.exists(os.path.join(out, f"f_{f:04d}.png"))]
    if missing:
        raise RuntimeError(f"{len(missing)} frames missing, first {missing[:3]}")
    json.dump({"frames": len(frames), "n": n, "set": set_name, "spot": spot_name, "host": HOST["key"], "samples": samples},
              open(os.path.join(out, "done.json"), "w"))
    print("BLENDER_RENDER_OK", len(frames))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # make failure visible to engine/build.py (non-zero exit -> 2D fallback)
        import traceback; traceback.print_exc()
        print("BLENDER_RENDER_FAILED", e)
        sys.stdout.flush()
        os._exit(1)
