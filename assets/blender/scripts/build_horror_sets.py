"""The six horror sets (low-poly, fast in EEVEE at 8 samples): haunted_hallway, abandoned_house_exterior (night),
forest_path (night, fog), old_bedroom, elevator, basement.

Look: dark blue/grey palette, cool MOONLIGHT (a sun lamp) + ONE warm practical light per set (bulb, sconce, candle,
lit window, ceiling panel), light volumetric fog (world volume scatter), INK outlines on the props. Each function
builds its own scene with lights and a 1920x1080 camera and returns (scene, spot) where spot is where the host stands
for the preview. Sized for Sam (~1.32 m). Object prefixes: HH_, HX_, FP_, OB_, EL_, BS_ (hide them with "hide").
build_horror_all.py writes assets/blender/sets/<name>.blend (read-only during runs).
"""
import math, random
import bpy
from mathutils import Vector
import common as C

OL = 0.01
D = math.radians
MOON = (170, 190, 255)
WARM = (255, 186, 120)


def _eevee_fog(sc, density, color=(120, 136, 170), anisotropy=0.2):
    """World with a dark sky colour + a light volume scatter fog; volumetric settings kept cheap."""
    w = sc.world
    nt = w.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = C.lin(color)
    vs.inputs["Density"].default_value = density
    if "Anisotropy" in vs.inputs:
        vs.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vs.outputs[0], out.inputs["Volume"])
    ee = sc.eevee
    for k, v in (("volumetric_tile_size", "4"), ("volumetric_samples", 64),   # 16/32 gave blotchy grain at 8 TAA samples ("volumetric_end", 40.0),
                 ("volumetric_start", 0.5), ("use_volumetric_shadows", False), ("taa_render_samples", 8),
                 ("use_gtao", True), ("use_shadows", True)):
        if hasattr(ee, k):
            try:
                setattr(ee, k, v)
            except Exception:
                pass


def _point(coll, name, loc, power, rgb=WARM, radius=0.08):
    d = bpy.data.lights.new(name, "POINT"); d.energy = power; d.color = C.lin(rgb)[:3]; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); coll.objects.link(o); o.location = loc
    return o


def _fill(coll, name, loc, target, power):
    """Soft cool moon-fill from the camera side: Sam always reads as a friendly, lit person, never a silhouette."""
    return C.area_light(coll, name, loc, target, power, 2.5, (176, 192, 255))


def _moon(coll, name, rot, strength=1.4):
    return C.sun_light(coll, name, rot, strength, 4, MOON)


def _base(name, sky=(14, 18, 32), sky_light=0.35):
    sc = C.fresh_scene(name)
    g = C.new_coll(sc, name)
    L = C.new_coll(sc, name + "_Lights")
    C.world(sc, name + "_World", sky, sky_light, 1.0)
    return sc, g, L


def _door(g, pre, x, y, rot_z, m_frame, m_door, m_knob, w=0.9, h=2.05, open_deg=0):
    C.box(f"{pre}_DoorFrame", g, (w + 0.12, 0.08, h + 0.08), m_frame, (x, y, h / 2), rot=(0, 0, D(rot_z)), outline=OL)
    hinge = C.empty(f"{pre}_DoorHinge", g, (x - math.cos(D(rot_z)) * w / 2, y - math.sin(D(rot_z)) * w / 2, 0))
    hinge.rotation_euler = (0, 0, D(rot_z + open_deg))
    C.box(f"{pre}_Door", g, (w, 0.05, h), m_door, (w / 2, -0.03, h / 2), bevel=0.01, outline=OL, parent=hinge)
    C.ellipsoid(f"{pre}_DoorKnob", g, (0.03, 0.03, 0.03), m_knob, (w - 0.1, -0.08, h * 0.48), seg=10, rings=5, parent=hinge)
    return hinge


# ---------------------------------------------------------------- haunted hallway
def haunted_hallway():
    sc, g, L = _base("Set_HauntedHallway", (12, 14, 24), 0.25)
    M = dict(floor=C.brick_mat("HH_Floor", (74, 58, 50), (66, 52, 45), (44, 36, 32), 1.6, 0.01, rough=0.7),
             wall=C.mat("HH_Wallpaper", (62, 70, 96), 0.95),
             trim=C.mat("HH_Trim", (40, 34, 36), 0.6), door=C.mat("HH_Door", (70, 50, 42), 0.7), knob=C.mat("HH_Knob", (180, 150, 90), 0.3, metal=0.6),
             frame=C.mat("HH_Frame", (52, 40, 36), 0.6), glass=C.mat("HH_Window", (120, 150, 210), 0.2, emit=0.8),
             shade=C.mat("HH_Sconce", (255, 200, 140), 0.6, emit=3.0), pic=C.mat("HH_Picture", (36, 40, 52), 0.8),
             runner=C.mat("HH_Runner", (90, 34, 40), 0.95))
    length = 12.0
    C.box("HH_Floor", g, (3.0, length, 0.04), M["floor"], (0, length / 2 - 2, -0.02))
    C.box("HH_Runner", g, (1.1, length - 1, 0.01), M["runner"], (0, length / 2 - 2, 0.005))
    for s in (-1, 1):
        C.box(f"HH_Wall{'LR'[s > 0]}", g, (0.06, length, 2.8), M["wall"], (s * 1.5, length / 2 - 2, 1.4), rot=(0, 0, 0))
        C.box(f"HH_Skirting{'LR'[s > 0]}", g, (0.04, length, 0.14), M["trim"], (s * 1.46, length / 2 - 2, 0.07))
        C.box(f"HH_Rail{'LR'[s > 0]}", g, (0.04, length, 0.05), M["trim"], (s * 1.46, length / 2 - 2, 1.0))
    C.box("HH_Ceiling", g, (3.0, length, 0.05), M["trim"], (0, length / 2 - 2, 2.8))
    C.box("HH_EndWall", g, (3.0, 0.06, 2.8), M["wall"], (0, length - 2, 1.4))
    C.box("HH_EndWindowFrame", g, (0.9, 0.08, 1.2), M["frame"], (0, length - 2.04, 1.5), outline=OL)
    C.box("HH_EndWindow", g, (0.76, 0.02, 1.06), M["glass"], (0, length - 2.09, 1.5))
    C.box("HH_WindowBar", g, (0.04, 0.03, 1.06), M["frame"], (0, length - 2.1, 1.5))
    for k, y in enumerate((1.2, 4.0, 6.8)):
        for s in (-1, 1):
            _door(g, f"HH_{'LR'[s > 0]}{k}", s * 1.45, y, 90 if s < 0 else -90, M["frame"], M["door"], M["knob"],
                  open_deg=(25 if (k == 1 and s > 0) else 0))
    for k, y in enumerate((2.6, 5.4)):
        C.box(f"HH_Picture{k}", g, (0.04, 0.5, 0.65), M["pic"], (-1.46, y, 1.6), outline=OL)
    C.box("HH_SconcePlate", g, (0.04, 0.12, 0.2), M["trim"], (1.46, 2.6, 1.75))
    C.ellipsoid("HH_SconceShade", g, (0.08, 0.08, 0.1), M["shade"], (1.38, 2.6, 1.8), seg=12, rings=6)
    _point(L, "HH_Practical", (1.3, 2.6, 1.8), 45)                         # one warm sconce
    C.area_light(L, "HH_MoonWindow", (0, length - 2.3, 1.6), (0, 0, 0.8), 160, 0.9, MOON)
    _moon(L, "HH_Moon", (60, 0, 160), 0.5)
    _eevee_fog(sc, 0.035, (110, 126, 170))
    _fill(L, "HH_Fill", (0.6, -2.0, 1.9), (0, 1.6, 0.9), 70)
    C.camera(sc, L, "HH_Cam", (0.35, -2.6, 1.45), (0, 3.0, 0.95), lens=26)
    return sc, {"loc": (0.0, 1.4, 0), "rot": 0}


# ---------------------------------------------------------------- abandoned house exterior (night)
def abandoned_house_exterior():
    sc, g, L = _base("Set_AbandonedHouse", (14, 20, 40), 0.4)
    M = dict(grass=C.mat("HX_Grass", (36, 48, 44), 0.95), path=C.mat("HX_Path", (70, 70, 76), 0.9),
             wall=C.mat("HX_Wall", (80, 84, 96), 0.9), roof=C.mat("HX_Roof", (40, 40, 52), 0.85),
             trim=C.mat("HX_Trim", (52, 52, 62), 0.8), dark=C.mat("HX_WindowDark", (14, 16, 26), 0.4),
             lit=C.mat("HX_WindowLit", (255, 190, 120), 0.4, emit=3.0), wood=C.mat("HX_Wood", (66, 56, 52), 0.8),
             tree=C.mat("HX_Tree", (34, 32, 38), 0.9), moon=C.mat("HX_Moon", (230, 236, 255), 0.5, emit=6.0),
             board=C.mat("HX_Board", (92, 76, 62), 0.8))
    C.cylinder("HX_Ground", g, 30, 0.04, M["grass"], (0, 6, -0.02), seg=40)
    C.box("HX_Path", g, (1.2, 6.0, 0.02), M["path"], (0, 1.0, 0.005))
    hx, hy = 0, 6.5
    C.box("HX_House", g, (6.0, 4.0, 3.2), M["wall"], (hx, hy, 1.6), outline=OL)
    from shapes import prism
    prism("HX_Roof", g, [(-3.4, 0), (3.4, 0), (0, 2.0)], 4.6, M["roof"], loc=(hx, hy, 3.2), outline=OL)
    C.box("HX_Chimney", g, (0.5, 0.5, 1.4), M["trim"], (hx + 1.8, hy + 0.6, 4.4), outline=OL)
    C.box("HX_Porch", g, (3.0, 1.2, 0.2), M["wood"], (hx, hy - 2.6, 0.1), outline=OL)
    for s in (-1, 1):
        C.box(f"HX_PorchPost{'LR'[s > 0]}", g, (0.12, 0.12, 2.2), M["wood"], (hx + s * 1.4, hy - 3.1, 1.2), outline=OL)
    C.box("HX_PorchRoof", g, (3.2, 1.4, 0.12), M["roof"], (hx, hy - 2.6, 2.35), rot=(D(-8), 0, 0), outline=OL)
    C.box("HX_Door", g, (0.9, 0.06, 2.0), M["wood"], (hx, hy - 2.02, 1.2), outline=OL)
    for k, (x, z, lit) in enumerate(((-1.9, 1.5, False), (1.9, 1.5, True), (-1.2, 2.6, False), (1.2, 2.6, False))):
        C.box(f"HX_Window{k}", g, (0.8, 0.06, 0.9), M["lit" if lit else "dark"], (hx + x, hy - 2.03, z))
        C.box(f"HX_WindowFrame{k}", g, (0.92, 0.04, 1.02), M["trim"], (hx + x, hy - 2.0, z), outline=OL)
    for k, (x, z, r) in enumerate(((-1.9, 1.5, 30), (-1.2, 2.6, -25))):
        C.box(f"HX_Board{k}", g, (1.0, 0.04, 0.12), M["board"], (hx + x, hy - 2.08, z), rot=(0, D(r), 0), outline=OL)
    _point(L, "HX_Practical", (hx + 1.9, hy - 2.4, 1.5), 60)              # one lit window
    rnd = random.Random(4)
    for k, (x, y, h) in enumerate(((-5.0, 4.0, 4.5), (5.5, 5.0, 5.0), (-6.5, 9.0, 5.5), (4.2, 1.5, 3.5))):
        C.limb(f"HX_TreeTrunk{k}", g, (x, y, 0), (x + 0.2, y, h), 0.14, M["tree"], seg=8, outline=OL)
        for j in range(4):
            a = rnd.uniform(0, 2 * math.pi); z0 = h * rnd.uniform(0.5, 0.9)
            C.limb(f"HX_TreeBranch{k}_{j}", g, (x + 0.1, y, z0), (x + 1.3 * math.cos(a), y + 0.5 * math.sin(a), z0 + rnd.uniform(0.4, 1.2)),
                   0.045, M["tree"], seg=6, outline=OL * 0.6)
    for k in range(14):
        x = -5.2 + k * 0.8
        if abs(x) < 0.7:
            continue
        C.box(f"HX_Fence{k:02}", g, (0.1, 0.05, 0.9 + 0.15 * ((k * 7) % 3)), M["wood"], (x, -1.0, 0.45), rot=(0, D((k * 13) % 9 - 4), 0), outline=OL * 0.6)
    C.ellipsoid("HX_MoonDisc", g, (0.9, 0.2, 0.9), M["moon"], (-6.5, 22, 7.5), seg=24, rings=10)
    _moon(L, "HX_Moon", (62, 0, 200), 1.6)
    _eevee_fog(sc, 0.022, (100, 118, 160))
    _fill(L, "HX_Fill", (1.0, -4.0, 2.4), (0, -0.2, 0.9), 160)
    C.camera(sc, L, "HX_Cam", (1.2, -5.5, 1.4), (0, 4.0, 2.0), lens=26)
    return sc, {"loc": (0.0, -0.2, 0), "rot": 0}


# ---------------------------------------------------------------- forest path (night, fog)
def forest_path():
    sc, g, L = _base("Set_ForestPath", (12, 18, 30), 0.35)
    M = dict(ground=C.mat("FP_Ground", (34, 40, 40), 0.95), path=C.mat("FP_Path", (64, 58, 54), 0.95),
             trunk=C.mat("FP_Trunk", (40, 34, 34), 0.9), leaf=C.mat("FP_Pine", (26, 44, 46), 0.9),
             leaf2=C.mat("FP_Pine2", (22, 36, 42), 0.9), rock=C.mat("FP_Rock", (70, 74, 84), 0.8),
             moon=C.mat("FP_Moon", (230, 236, 255), 0.5, emit=6.0), lamp=C.mat("FP_LampGlass", (255, 200, 130), 0.4, emit=4.0),
             post=C.mat("FP_Post", (46, 40, 40), 0.7))
    C.cylinder("FP_Ground", g, 30, 0.04, M["ground"], (0, 8, -0.02), seg=40)
    pts = [(0.3 * math.sin(k * 0.6), -2 + k * 1.2) for k in range(18)]
    for k, (x, y) in enumerate(pts):
        C.cylinder(f"FP_Path{k:02}", g, 0.85, 0.02, M["path"], (x, y, 0.005), seg=14).scale = (1, 0.9, 1)
    rnd = random.Random(7)
    k = 0
    for row in range(9):
        y = -1.0 + row * 2.2
        for side in (-1, 1):
            for j in range(2):
                x = side * (1.8 + j * 2.0 + rnd.uniform(0, 0.8)); h = rnd.uniform(4.0, 6.5)
                C.cylinder(f"FP_Trunk{k:02}", g, 0.13, h * 0.45, M["trunk"], (x, y + rnd.uniform(-0.5, 0.5), h * 0.22), seg=8, outline=OL * 0.7)
                for t_ in range(3):
                    r = 1.1 - t_ * 0.3
                    C.cylinder(f"FP_Pine{k:02}_{t_}", g, r * rnd.uniform(0.9, 1.1), 1.6, M["leaf" if (k + t_) % 2 else "leaf2"],
                               (x, y, h * 0.35 + t_ * 1.0), seg=8, r2=0.05, outline=OL * 0.7)
                k += 1
    for j, (x, y, s) in enumerate(((1.3, 0.6, 0.35), (-1.4, 2.5, 0.5), (1.6, 4.2, 0.3))):
        C.ellipsoid(f"FP_Rock{j}", g, (s, s * 0.8, s * 0.6), M["rock"], (x, y, s * 0.3), seg=8, rings=5, outline=OL)
    C.cylinder("FP_LampPost", g, 0.04, 1.8, M["post"], (-1.2, 1.6, 0.9), seg=8, outline=OL * 0.6)
    C.box("FP_LampBox", g, (0.18, 0.18, 0.26), M["lamp"], (-1.2, 1.6, 1.9), outline=OL * 0.6)
    _point(L, "FP_Practical", (-1.2, 1.45, 1.9), 40)                       # one old lantern post
    C.ellipsoid("FP_MoonDisc", g, (0.8, 0.2, 0.8), M["moon"], (5, 26, 12), seg=24, rings=10)
    _moon(L, "FP_Moon", (58, 0, 170), 1.2)
    _eevee_fog(sc, 0.06, (100, 116, 150))                                  # denser fog in the woods
    _fill(L, "FP_Fill", (0.8, -3.4, 2.4), (0.1, -0.6, 0.9), 140)
    C.camera(sc, L, "FP_Cam", (0.6, -4.2, 1.3), (0, 3.0, 1.0), lens=30)
    return sc, {"loc": (0.1, -0.6, 0), "rot": 0}


# ---------------------------------------------------------------- old bedroom
def old_bedroom():
    sc, g, L = _base("Set_OldBedroom", (12, 14, 26), 0.25)
    M = dict(floor=C.brick_mat("OB_Floor", (70, 56, 48), (64, 50, 44), (44, 36, 32), 1.4, 0.01, rough=0.7),
             wall=C.mat("OB_Wallpaper", (76, 74, 96), 0.95),
             iron=C.mat("OB_Iron", (40, 40, 46), 0.4, metal=0.6), sheet=C.mat("OB_Sheet", (150, 150, 160), 0.9),
             quilt=C.mat("OB_Quilt", (70, 58, 80), 0.95), wood=C.mat("OB_Wood", (66, 50, 42), 0.7),
             night=C.mat("OB_Night", (40, 60, 110), 0.5, emit=0.8), curtain=C.mat("OB_Curtain", (64, 44, 54), 0.95),
             candle=C.mat("OB_Candle", (236, 226, 200), 0.6), flame=C.mat("OB_Flame", (255, 200, 110), 0.4, emit=8.0),
             rug=C.mat("OB_Rug", (80, 50, 54), 0.95), frame=C.mat("OB_Frame", (110, 90, 60), 0.5, metal=0.3),
             glass=C.mat("OB_Mirror", (140, 150, 170), 0.05, 0.6, metal=0.9))
    C.box("OB_Floor", g, (7, 5.5, 0.04), M["floor"], (0, 0.4, -0.02))
    C.box("OB_BackWall", g, (7, 0.04, 2.9), M["wall"], (0, 1.92, 1.45))
    C.box("OB_LeftWall", g, (0.04, 5, 2.9), M["wall"], (-3.0, -0.5, 1.45))
    C.box("OB_WindowFrame", g, (1.0, 0.07, 1.2), M["wood"], (-1.6, 1.88, 1.6), outline=OL)
    C.box("OB_WindowSky", g, (0.86, 0.02, 1.06), M["night"], (-1.6, 1.85, 1.6))
    C.box("OB_WindowBar", g, (0.03, 0.03, 1.06), M["wood"], (-1.6, 1.84, 1.6))
    for s in (-1, 1):
        C.box(f"OB_Curtain{'LR'[s > 0]}", g, (0.28, 0.05, 1.5), M["curtain"], (-1.6 + s * 0.62, 1.82, 1.5), bevel=0.04, outline=OL)
    bx = 1.3
    C.box("OB_BedFrame", g, (1.2, 2.0, 0.3), M["wood"], (bx, 0.8, 0.3), outline=OL)
    C.box("OB_Mattress", g, (1.12, 1.92, 0.16), M["sheet"], (bx, 0.8, 0.52), bevel=0.04, outline=OL)
    C.box("OB_Quilt", g, (1.18, 1.3, 0.06), M["quilt"], (bx, 0.5, 0.62), bevel=0.03, outline=OL)
    C.ellipsoid("OB_Pillow", g, (0.38, 0.18, 0.08), M["sheet"], (bx, 1.6, 0.66), seg=16, rings=6, outline=OL)
    for s in (-1, 1):
        for yy, hh in ((1.82, 1.2), (-0.22, 0.8)):
            C.cylinder(f"OB_BedPost{'LR'[s > 0]}{int(yy)}", g, 0.03, hh, M["iron"], (bx + s * 0.6, yy, hh / 2), seg=8, outline=OL * 0.5)
    for k in range(5):
        C.cylinder(f"OB_HeadRail{k}", g, 0.012, 0.6, M["iron"], (bx - 0.4 + k * 0.2, 1.82, 0.9), seg=6)
    C.box("OB_Wardrobe", g, (1.0, 0.6, 2.2), M["wood"], (-2.3, 0.6, 1.1), outline=OL)
    C.box("OB_WardrobeGap", g, (0.02, 0.01, 2.0), C.mat("OB_Gap", (8, 8, 12), 0.9), (-2.3, 0.29, 1.1))
    C.box("OB_Nightstand", g, (0.45, 0.4, 0.55), M["wood"], (0.35, 1.5, 0.275), outline=OL)
    C.cylinder("OB_Candle", g, 0.03, 0.16, M["candle"], (0.35, 1.45, 0.63), seg=10, outline=OL * 0.5)
    C.ellipsoid("OB_Flame", g, (0.015, 0.015, 0.035), M["flame"], (0.35, 1.45, 0.75), seg=8, rings=5)
    _point(L, "OB_Practical", (0.35, 1.4, 0.8), 18, radius=0.03)            # one candle
    C.cylinder("OB_Rug", g, 1.0, 0.012, M["rug"], (-0.3, 0.2, 0.006), seg=32, outline=OL * 0.5).scale = (1, 0.6, 1)
    C.box("OB_OldMirrorFrame", g, (0.6, 0.05, 1.0), M["frame"], (-0.4, 1.88, 1.5), outline=OL)
    C.box("OB_OldMirror", g, (0.5, 0.02, 0.9), M["glass"], (-0.4, 1.86, 1.5))
    C.area_light(L, "OB_MoonWindow", (-1.6, 1.5, 1.7), (0.3, -1, 0.6), 120, 0.9, MOON)
    _moon(L, "OB_Moon", (64, 0, 210), 0.4)
    _eevee_fog(sc, 0.025, (100, 110, 150))
    _fill(L, "OB_Fill", (0.6, -3.0, 2.0), (-0.3, 0.2, 0.9), 70)
    C.camera(sc, L, "OB_Cam", (0.3, -3.9, 1.5), (0, 0.9, 0.9), lens=28)
    return sc, {"loc": (-0.3, 0.2, 0), "rot": 0}


# ---------------------------------------------------------------- elevator
def elevator():
    sc, g, L = _base("Set_Elevator", (8, 10, 16), 0.1)
    M = dict(metal=C.mat("EL_Metal", (120, 126, 140), 0.35, 0.5, metal=0.7), floor=C.mat("EL_Floor", (64, 66, 76), 0.6), panel=C.mat("EL_Panel", (40, 42, 50), 0.4, metal=0.4),
             btn=C.mat("EL_Button", (255, 200, 120), 0.3, emit=2.5), btn_off=C.mat("EL_ButtonOff", (90, 90, 100), 0.4),
             light=C.mat("EL_CeilingLight", (220, 230, 255), 0.3, emit=5.0), display=C.mat("EL_Display", (255, 60, 50), 0.3, emit=4.0),
             rail=C.mat("EL_Rail", (170, 170, 180), 0.25, metal=0.8), wall=C.mat("EL_Wall", (78, 82, 96), 0.5, metal=0.3))
    W_, Dp, H_ = 1.8, 1.8, 2.4
    C.box("EL_Floor", g, (W_, Dp, 0.04), M["floor"], (0, 0, -0.02))
    C.box("EL_Ceiling", g, (W_, Dp, 0.04), M["panel"], (0, 0, H_))
    C.box("EL_BackWall", g, (W_, 0.04, H_), M["wall"], (0, Dp / 2, H_ / 2))
    C.box("EL_LeftWall", g, (0.04, Dp, H_), M["wall"], (-W_ / 2, 0, H_ / 2))
    C.box("EL_RightWall", g, (0.04, Dp, H_), M["metal"], (W_ / 2, 0, H_ / 2))
    for s in (-1, 1):                                                     # closed doors on the left wall
        C.box(f"EL_Door{'LR'[s > 0]}", g, (0.02, 0.46, 2.0), M["metal"], (-W_ / 2 + 0.03, s * 0.235, 1.0), outline=OL * 0.6)
    C.box("EL_DoorGap", g, (0.01, 0.01, 2.0), C.mat("EL_Gap", (6, 6, 8), 0.9), (-W_ / 2 + 0.045, 0, 1.0))
    C.box("EL_ButtonPanel", g, (0.02, 0.22, 0.6), M["panel"], (-W_ / 2 + 0.03, 0.62, 1.2), outline=OL * 0.5)
    for k in range(8):
        C.cylinder(f"EL_Btn{k}", g, 0.02, 0.012, M["btn" if k == 6 else "btn_off"], (-W_ / 2 + 0.045, 0.57 + 0.1 * (k % 2), 1.0 + 0.09 * (k // 2)),
                   rot=(0, D(90), 0), seg=10)
    C.box("EL_Display", g, (0.02, 0.18, 0.08), M["display"], (-W_ / 2 + 0.035, 0, 2.15))
    C.box("EL_LightPanel", g, (0.9, 0.9, 0.02), M["light"], (0, 0, H_ - 0.03))
    C.cylinder("EL_Handrail", g, 0.02, Dp - 0.2, M["rail"], (W_ / 2 - 0.08, 0, 0.95), rot=(D(90), 0, 0), seg=8)
    C.area_light(L, "EL_Practical", (0, 0, H_ - 0.08), (0, 0, 0), 90, 0.8, (210, 220, 255))   # the ceiling panel
    _eevee_fog(sc, 0.012, (110, 120, 150))
    C.camera(sc, L, "EL_Cam", (0.72, -0.84, 1.65), (-0.15, 0.3, 0.85), lens=16)
    return sc, {"loc": (-0.05, 0.3, 0), "rot": -15}


# ---------------------------------------------------------------- basement
def basement():
    sc, g, L = _base("Set_Basement", (8, 10, 14), 0.12)
    M = dict(concrete=C.mat("BS_Concrete", (84, 88, 98), 0.95),
             floor=C.mat("BS_Floor", (62, 64, 70), 0.9), wood=C.mat("BS_Wood", (82, 66, 54), 0.8),
             box=C.mat("BS_Box", (120, 96, 70), 0.9), pipe=C.mat("BS_Pipe", (110, 86, 70), 0.4, metal=0.6),
             boiler=C.mat("BS_Boiler", (66, 70, 78), 0.4, metal=0.6), bulb=C.mat("BS_Bulb", (255, 210, 150), 0.3, emit=10.0),
             wire=C.mat("BS_Wire", (20, 20, 22), 0.8), glow=C.mat("BS_BoilerGlow", (255, 120, 60), 0.4, emit=3.0))
    C.box("BS_Floor", g, (7, 6, 0.04), M["floor"], (0, 0.5, -0.02))
    C.box("BS_BackWall", g, (7, 0.1, 2.6), M["concrete"], (0, 2.5, 1.3))
    C.box("BS_LeftWall", g, (0.1, 6, 2.6), M["concrete"], (-3.0, 0.5, 1.3))
    C.box("BS_RightWall", g, (0.1, 6, 2.6), M["concrete"], (3.0, 0.5, 1.3))
    C.box("BS_Ceiling", g, (7, 6, 0.08), M["wood"], (0, 0.5, 2.6))
    for k in range(9):                                                    # stairs up on the right, at the back
        C.box(f"BS_Stair{k}", g, (1.0, 0.28, 0.06), M["wood"], (2.3, 2.35 - k * 0.27, 0.27 + k * 0.27), outline=OL * 0.6)
    C.box("BS_StairRail", g, (0.05, 2.6, 0.05), M["wood"], (1.75, 1.2, 1.6), rot=(D(-44), 0, 0), outline=OL * 0.6)
    for sh in range(3):
        C.box(f"BS_Shelf{sh}", g, (1.6, 0.4, 0.04), M["wood"], (-2.0, 2.2, 0.4 + sh * 0.6), outline=OL * 0.6)
    for k, (x, z, s) in enumerate(((-2.5, 0.58, 0.3), (-1.9, 0.6, 0.34), (-1.4, 1.18, 0.28), (-2.3, 1.78, 0.32))):
        C.box(f"BS_Box{k}", g, (s, s * 0.9, s * 0.8), M["box"], (x, 2.2, z + 0.02), outline=OL * 0.6)
    C.cylinder("BS_Boiler", g, 0.45, 1.6, M["boiler"], (1.9, -0.6, 0.8), seg=16, outline=OL)
    C.box("BS_BoilerGlow", g, (0.2, 0.02, 0.08), M["glow"], (1.9, -1.06, 0.4))
    for k, z in enumerate((2.3, 2.42)):
        C.cylinder(f"BS_Pipe{k}", g, 0.04, 6.0, M["pipe"], (0, 2.3 - k * 0.2, z), rot=(0, D(90), 0), seg=8, outline=OL * 0.5)
    C.limb("BS_Wire", g, (0, 0.8, 2.6), (0, 0.8, 2.15), 0.006, M["wire"], seg=6)
    C.ellipsoid("BS_Bulb", g, (0.05, 0.05, 0.07), M["bulb"], (0, 0.8, 2.1), seg=10, rings=6)
    _point(L, "BS_Practical", (0, 0.8, 2.05), 70, radius=0.04)              # one bare bulb
    C.area_light(L, "BS_StairMoon", (2.3, 0.4, 2.55), (2.3, 1.5, 0), 25, 0.6, MOON)
    _eevee_fog(sc, 0.03, (110, 116, 140))
    _fill(L, "BS_Fill", (-0.4, -2.8, 2.0), (0, 0.4, 0.9), 70)
    C.camera(sc, L, "BS_Cam", (-0.6, -3.4, 1.45), (0.1, 1.0, 0.9), lens=26)
    return sc, {"loc": (0.0, 0.4, 0), "rot": 0}


HORROR_SETS = {"haunted_hallway": haunted_hallway, "abandoned_house_exterior": abandoned_house_exterior,
               "forest_path": forest_path, "old_bedroom": old_bedroom, "elevator": elevator, "basement": basement}
