"""3D host of the horror channel: SAM, a friendly (never scary) young person in a dark-teal hoodie and jeans, holding
a torch. Low-poly, smooth shaded, INK outlines like the kids hosts, but taller (~1.32 m) and in a darker palette.

Rig (engine/blender_render.py poses it like every host, under the generic "Bibi*" keys):
  Sam (root empty), Sam_HeadPivot, Sam_EarPivot.L/R (empties), Sam_ArmPivot.L/R (arms hang straight down at rest),
  Sam_Hand.L/R, Sam_Eye.L/R, Sam_EyeShine.L/R, and LEGS: Sam_LegPivot.L/R (hips; legs hang down) for walk/run/hide.
  The torch rides on Sam_Hand.R: Sam_Torch* meshes + Sam_TorchLight (spot light along the arm). Hide it with
  "hide": ["Sam_Torch"] in a scene's stage block.
Writes nothing itself: build_horror_all.py saves assets/blender/horror_host.blend.
"""
import math
import bpy
from mathutils import Vector
import common as C

NAME = "Sam"
OL, OL_S = 0.009, 0.005
SKIN = (222, 170, 136); SKIN_SH = (196, 142, 112); HAIR = (46, 34, 30); HOODIE = (34, 104, 112); HOODIE_DK = (24, 78, 86)
JEANS = (62, 78, 110); SHOE = (40, 40, 48); SOLE = (210, 210, 214); EYE = (30, 24, 30); WHITE = (255, 255, 255)
TORCH = (70, 74, 82); LENS = (255, 246, 210)
HEAD_Z = 1.17                      # head centre (blender_render.py HOSTS["horror_host"])
SHOULDER_Z, HIP_Z = 0.99, 0.64


def mat(key, rgb, rough=0.7, spec=0.15, **kw):
    return C.mat(f"{NAME}_{key}", rgb, rough, spec, **kw)


def build(sc):
    coll = C.new_coll(sc, NAME)
    root = C.empty(NAME, coll, size=0.3)
    m = dict(skin=mat("Skin", SKIN, 0.6), skin_sh=mat("SkinShade", SKIN_SH, 0.6), hair=mat("Hair", HAIR, 0.8),
             hoodie=mat("Hoodie", HOODIE, 0.9, 0.05), hoodie_dk=mat("HoodieDark", HOODIE_DK, 0.9, 0.05),
             jeans=mat("Jeans", JEANS, 0.85, 0.05), shoe=mat("Shoe", SHOE, 0.6), sole=mat("Sole", SOLE, 0.6),
             eye=mat("Eye", EYE, 0.3, 0.3), shine=mat("EyeShine", WHITE, 0.3, 0.2, emit=0.6),
             ink=mat("Ink", C.INK, 0.9, 0.0), torch=mat("TorchBody", TORCH, 0.35, 0.5, metal=0.4),
             lens=mat("TorchLens", LENS, 0.2, 0.2, emit=6.0), white=mat("String", (235, 235, 240), 0.7))
    # ---- legs (pivots at the hips; jeans + shoes hang straight down)
    for s, tag in ((-1, "L"), (1, "R")):
        lp = C.empty(f"{NAME}_LegPivot.{tag}", coll, (s * 0.085, 0, HIP_Z), parent=root, size=0.05)
        C.limb(f"{NAME}_Leg.{tag}", coll, (0, 0, 0.02), (0, 0, -HIP_Z + 0.09), 0.062, m["jeans"], seg=12, outline=OL, parent=lp)
        C.box(f"{NAME}_Shoe.{tag}", coll, (0.11, 0.2, 0.08), m["shoe"], (0, -0.04, -HIP_Z + 0.045), bevel=0.03, outline=OL, parent=lp)
        C.box(f"{NAME}_Sole.{tag}", coll, (0.115, 0.205, 0.02), m["sole"], (0, -0.04, -HIP_Z + 0.01), bevel=0.008, parent=lp)
    # ---- hoodie body
    C.ellipsoid(f"{NAME}_Hips", coll, (0.165, 0.11, 0.09), m["jeans"], (0, 0, HIP_Z + 0.02), seg=16, rings=8, outline=OL, parent=root)
    C.cylinder(f"{NAME}_Torso", coll, 0.175, 0.38, m["hoodie"], (0, 0, 0.84), seg=18, r2=0.19, outline=OL, parent=root)
    C.ellipsoid(f"{NAME}_Chest", coll, (0.19, 0.125, 0.09), m["hoodie"], (0, 0, 1.0), seg=18, rings=8, outline=OL, parent=root)
    C.box(f"{NAME}_Pocket", coll, (0.2, 0.02, 0.09), m["hoodie_dk"], (0, -0.12, 0.76), bevel=0.02, parent=root)
    C.torus(f"{NAME}_Hood", coll, 0.1, 0.04, m["hoodie_dk"], (0, 0.045, 1.07), rot=(math.radians(70), 0, 0), seg=20, rseg=8,
            outline=OL_S, parent=root)
    for s, tag in ((-1, "L"), (1, "R")):
        C.limb(f"{NAME}_String.{tag}", coll, (s * 0.04, -0.125, 1.04), (s * 0.045, -0.15, 0.92), 0.006, m["white"], seg=6, parent=root)
    # ---- arms (pivots at the shoulders; sleeves hang straight down, hands at the end)
    hands = {}
    for s, tag in ((-1, "L"), (1, "R")):
        ap = C.empty(f"{NAME}_ArmPivot.{tag}", coll, (s * 0.215, 0, SHOULDER_Z), parent=root, size=0.05)
        C.ellipsoid(f"{NAME}_Shoulder.{tag}", coll, (0.065, 0.065, 0.065), m["hoodie"], (0, 0, 0), seg=12, rings=6, outline=OL, parent=ap)
        C.limb(f"{NAME}_Arm.{tag}", coll, (0, 0, 0), (0, 0, -0.44), 0.052, m["hoodie"], seg=12, outline=OL, parent=ap)
        C.cylinder(f"{NAME}_Cuff.{tag}", coll, 0.056, 0.05, m["hoodie_dk"], (0, 0, -0.45), seg=12, outline=OL_S, parent=ap)
        hands[tag] = C.ellipsoid(f"{NAME}_Hand.{tag}", coll, (0.045, 0.04, 0.055), m["skin"], (0, 0, -0.51), seg=12, rings=6,
                                 outline=OL, parent=ap)
    # ---- torch in the right hand: body along the arm (-Z), lens at the tip, spot light shining along it
    h = hands["R"]
    C.cylinder(f"{NAME}_TorchBody", coll, 0.022, 0.2, m["torch"], (0, -0.035, -0.07), seg=12, outline=OL_S, parent=h)
    C.cylinder(f"{NAME}_TorchHead", coll, 0.034, 0.05, m["torch"], (0, -0.035, -0.18), seg=14, r2=0.026, outline=OL_S, parent=h)
    C.cylinder(f"{NAME}_TorchLens", coll, 0.03, 0.006, m["lens"], (0, -0.035, -0.207), seg=14, parent=h)
    d = bpy.data.lights.new(f"{NAME}_TorchLight", "SPOT"); d.energy = 60; d.spot_size = math.radians(34); d.spot_blend = 0.5
    d.color = C.lin((255, 236, 200))[:3]; d.shadow_soft_size = 0.02
    tl = bpy.data.objects.new(f"{NAME}_TorchLight", d); coll.objects.link(tl)
    tl.parent = h; tl.location = (0, -0.035, -0.215); tl.rotation_euler = (0, 0, 0)   # spot lights shine along -Z
    # ---- head
    hp = C.empty(f"{NAME}_HeadPivot", coll, (0, 0, 1.06), parent=root, size=0.08)
    rz = HEAD_Z - 1.06
    C.cylinder(f"{NAME}_Neck", coll, 0.045, 0.06, m["skin_sh"], (0, 0, 0.0), seg=10, parent=hp)
    C.ellipsoid(f"{NAME}_Head", coll, (0.11, 0.115, 0.13), m["skin"], (0, 0, rz), seg=22, rings=12, outline=OL, parent=hp)
    C.ellipsoid(f"{NAME}_Hair", coll, (0.118, 0.124, 0.09), m["hair"], (0, 0.012, rz + 0.06), seg=22, rings=10, outline=OL, parent=hp)
    C.ellipsoid(f"{NAME}_Fringe", coll, (0.1, 0.04, 0.035), m["hair"], (0.02, -0.088, rz + 0.085), rot=(0, math.radians(-12), 0),
                seg=14, rings=6, parent=hp)
    for s, tag in ((-1, "L"), (1, "R")):
        C.empty(f"{NAME}_EarPivot.{tag}", coll, (s * 0.11, 0, rz), parent=hp, size=0.03)   # no animal ears: empties
        C.ellipsoid(f"{NAME}_Ear.{tag}", coll, (0.018, 0.03, 0.035), m["skin_sh"], (s * 0.108, 0.0, rz - 0.005), seg=10, rings=5,
                    outline=OL_S, parent=hp)
        C.ellipsoid(f"{NAME}_Eye.{tag}", coll, (0.016, 0.01, 0.022), m["eye"], (s * 0.042, -0.105, rz + 0.01), seg=12, rings=6, parent=hp)
        C.ellipsoid(f"{NAME}_EyeShine.{tag}", coll, (0.006, 0.004, 0.007), m["shine"], (s * 0.042 + 0.005, -0.114, rz + 0.018),
                    seg=8, rings=4, parent=hp)
        C.box(f"{NAME}_Brow.{tag}", coll, (0.04, 0.008, 0.009), m["hair"], (s * 0.044, -0.104, rz + 0.048),
              rot=(0, math.radians(s * -6), 0), parent=hp)
    C.ellipsoid(f"{NAME}_Nose", coll, (0.014, 0.014, 0.018), m["skin_sh"], (0, -0.118, rz - 0.018), seg=8, rings=4, parent=hp)
    pts = [(0.03 * math.cos(math.radians(a)), -0.11 + 0.012 * abs(math.sin(math.radians(a))), rz - 0.05 - 0.012 * math.sin(math.radians(a)))
           for a in range(200, 341, 20)]
    C.curve_line(f"{NAME}_Smile", coll, [tuple(p) for p in pts], m["ink"], depth=0.004, parent=hp)
    return coll, root


def build_scene():
    """Studio scene with Sam for checking the model (night-ish key light, the torch on)."""
    sc = C.fresh_scene(NAME)
    coll, root = build(sc)
    studio = C.new_coll(sc, f"{NAME}_Studio")
    C.cylinder(f"{NAME}_StudioFloor", studio, 1.8, 0.02, C.mat("HStudio_Floor", (60, 66, 84), 0.9, 0.05), (0, 0, -0.01), seg=48)
    C.world(sc, "HStudio_World", (30, 36, 54), 0.5, 1.0)
    C.area_light(studio, f"{NAME}_Key", (-1.6, -2.6, 2.6), (0, 0, 0.9), 320, 2.5, (210, 220, 255))
    C.area_light(studio, f"{NAME}_Fill", (2.0, -1.8, 1.4), (0, 0, 0.8), 120, 2.0, (255, 220, 190))
    C.area_light(studio, f"{NAME}_Rim", (0.8, 1.9, 2.2), (0, 0, 1.0), 180, 1.2)
    C.camera(sc, studio, f"{NAME}_StudioCam", (0, -5.0, 1.0), (0, 0, 0.7), lens=50)
    return sc, coll, root
