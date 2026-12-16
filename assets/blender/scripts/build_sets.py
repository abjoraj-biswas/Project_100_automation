"""3D versions of engine/kit.py's bathroom and garden sets (same palette, same props), sized for 3D Bibi
(~1.05 m tall). Each function builds its own scene with lights + a 1920x1080 camera and returns
(scene, spot) where spot is where Bibi stands for the preview. Low-poly, INK outlines on props.
"""
import math
import bpy
import common as C

OL = 0.008


# ---------------- bathroom: kit.bathroom() + counter()/sink() + soap_pump() + towel() + mirror ----------------
def bathroom():
    sc = C.fresh_scene("Set_Bathroom")
    g = C.new_coll(sc, "Set_Bathroom")
    M = dict(
        wall=C.brick_mat("Bath_WallTiles", (196, 234, 244), (190, 230, 242), (176, 220, 234), 4.0, 0.03),
        floor=C.brick_mat("Bath_FloorTiles", (244, 240, 250), (236, 232, 246), (222, 216, 238), 2.0, 0.02),
        white=C.mat("Bath_White", (255, 255, 255), 0.35, 0.4), panel=C.mat("Bath_Panel", (242, 244, 250), 0.4, 0.3),
        basin=C.mat("Bath_Basin", (205, 230, 240), 0.2, 0.5), metal=C.mat("Bath_Tap", (190, 200, 210), 0.25, 0.6, metal=0.3),
        knob=C.mat("Bath_Knob", (120, 180, 230), 0.4, 0.3), soap=C.mat("Bath_Soap", (255, 150, 200), 0.35, 0.4),
        cup=C.mat("Bath_Cup", (255, 200, 90), 0.4, 0.3), brush=C.mat("Bath_Brush", (255, 120, 90), 0.4, 0.3),
        bristle=C.mat("Bath_Bristle", (120, 220, 235), 0.6, 0.2), glass=C.mat("Bath_Mirror", (210, 245, 255), 0.15, 0.3),
        towel=C.mat("Bath_Towel", (255, 200, 90), 0.9, 0.05), stripe=C.mat("Bath_TowelStripe", (255, 255, 255), 0.9, 0.05),
        rug=C.mat("Bath_Rug", (255, 190, 210), 0.95, 0.05))

    # room: walls are boxes rotated upright so the tile texture's XY lies on the wall face
    C.box("Bath_Floor", g, (6, 5, 0.04), M["floor"], (0, 0.2, -0.02))
    C.box("Bath_BackWall", g, (6, 2.8, 0.04), M["wall"], (0, 1.32, 1.4), rot=(math.radians(90), 0, 0))
    C.box("Bath_LeftWall", g, (5, 2.8, 0.04), M["wall"], (-2.6, -0.5, 1.4), rot=(math.radians(90), 0, math.radians(90)))
    C.box("Bath_Skirting", g, (6, 0.04, 0.1), M["white"], (0, 1.29, 0.05))

    # vanity counter (kit: white counter top + light-blue basin + grey tap with blue handle)
    cx, top = 0.95, 0.56
    C.box("Bath_Vanity", g, (1.4, 0.56, top), M["white"], (cx, 1.02, top / 2), bevel=0.02, outline=OL)
    for dx in (-0.33, 0.33):
        C.box(f"Bath_Door{'LR'[dx > 0]}", g, (0.6, 0.02, 0.4), M["panel"], (cx + dx, 0.735, 0.27), bevel=0.015, outline=OL * 0.6)
        C.ellipsoid(f"Bath_DoorKnob{'LR'[dx > 0]}", g, (0.025, 0.02, 0.025), M["knob"], (cx + dx * 0.25, 0.715, 0.36), seg=10, rings=5, outline=OL * 0.6)
    C.ellipsoid("Bath_Bowl", g, (0.3, 0.2, 0.13), M["white"], (cx, 0.98, top), seg=24, rings=8, outline=OL)
    C.ellipsoid("Bath_BowlInside", g, (0.25, 0.155, 0.012), M["basin"], (cx, 0.98, top + 0.118), seg=24, rings=4)
    C.cylinder("Bath_TapPost", g, 0.028, 0.24, M["metal"], (cx, 1.21, top + 0.12), seg=12, outline=OL * 0.75)
    C.box("Bath_TapSpout", g, (0.05, 0.2, 0.045), M["metal"], (cx, 1.12, top + 0.225), bevel=0.012, outline=OL * 0.75)
    C.cylinder("Bath_TapNozzle", g, 0.022, 0.05, M["metal"], (cx, 1.03, top + 0.195), seg=12, outline=OL * 0.75)
    C.ellipsoid("Bath_TapHandle", g, (0.035, 0.035, 0.03), M["knob"], (cx, 1.21, top + 0.265), seg=12, rings=6, outline=OL * 0.75)
    C.box("Bath_TapLever", g, (0.022, 0.1, 0.02), M["knob"], (cx, 1.16, top + 0.285), bevel=0.008, outline=OL * 0.6)
    # soap pump (kit.soap_pump: pink bottle, white label dots, white pump + nozzle)
    sx = cx - 0.48
    C.box("Bath_SoapBottle", g, (0.11, 0.08, 0.17), M["soap"], (sx, 1.06, top + 0.085), bevel=0.03, outline=OL * 0.75)
    C.ellipsoid("Bath_SoapLabel", g, (0.03, 0.006, 0.03), M["white"], (sx, 1.019, top + 0.09), seg=12, rings=4)
    C.cylinder("Bath_SoapStem", g, 0.01, 0.06, M["white"], (sx, 1.06, top + 0.2), seg=8, outline=OL * 0.5)
    C.box("Bath_SoapNozzle", g, (0.03, 0.08, 0.022), M["white"], (sx, 1.03, top + 0.235), bevel=0.008, outline=OL * 0.5)
    # cup + toothbrush (kit: yellow cup on the counter, orange brush with cyan bristles)
    ux = cx + 0.5
    C.cylinder("Bath_Cup", g, 0.05, 0.12, M["cup"], (ux, 1.08, top + 0.06), seg=16, r2=0.056, outline=OL * 0.75)
    C.limb("Bath_ToothbrushHandle", g, (ux - 0.01, 1.08, top + 0.04), (ux + 0.03, 1.07, top + 0.23), 0.008, M["brush"], seg=8, outline=OL * 0.5)
    C.box("Bath_ToothbrushHead", g, (0.02, 0.03, 0.045), M["bristle"], (ux + 0.033, 1.06, top + 0.245), rot=(0, math.radians(12), 0), bevel=0.006, outline=OL * 0.5)
    # round mirror (kit.bathroom(mirror=True): pale glass, white diagonal shines)
    mz = 1.42
    C.cylinder("Bath_MirrorGlass", g, 0.38, 0.02, M["glass"], (cx, 1.29, mz), rot=(math.radians(90), 0, 0), seg=40)
    C.torus("Bath_MirrorFrame", g, 0.39, 0.03, M["white"], (cx, 1.28, mz), rot=(math.radians(90), 0, 0), seg=40, rseg=8, outline=OL)
    for i, (dx, dz, ln) in enumerate(((-0.14, 0.12, 0.16), (-0.08, 0.06, 0.24))):
        C.box(f"Bath_MirrorShine{i}", g, (ln, 0.005, 0.022), M["white"], (cx + dx, 1.275, mz + dz), rot=(0, math.radians(45), 0), bevel=0.008)
    # towel on a rail (kit.towel: yellow with two white stripes)
    tx = -0.95
    C.limb("Bath_TowelRail", g, (tx - 0.34, 1.26, 1.12), (tx + 0.34, 1.26, 1.12), 0.015, M["metal"], seg=10, outline=OL * 0.5)
    for s in (-1, 1):
        C.limb(f"Bath_TowelBracket{'LR'[s > 0]}", g, (tx + s * 0.32, 1.3, 1.12), (tx + s * 0.32, 1.26, 1.12), 0.012, M["metal"], seg=8)
    C.box("Bath_Towel", g, (0.5, 0.035, 0.62), M["towel"], (tx, 1.24, 0.82), bevel=0.03, outline=OL)
    for k, z in enumerate((0.82 + 0.62 * 0.3, 0.82 - 0.62 * 0.3)):
        C.box(f"Bath_TowelStripe{k}", g, (0.47, 0.04, 0.035), M["stripe"], (tx, 1.237, z), bevel=0.01)
    C.cylinder("Bath_Rug", g, 0.62, 0.015, M["rug"], (0.55, 0.25, 0.008), seg=32, outline=OL * 0.6).scale = (1.0, 0.6, 1.0)

    # soft lighting
    L = C.new_coll(sc, "Set_Bathroom_Lights")
    C.world(sc, "Bath_World", (235, 246, 250), 0.15, 1.0)
    C.area_light(L, "Bath_Key", (-1.6, -2.6, 2.4), (0.4, 0.8, 0.6), 130, 3.0, (255, 246, 232))
    C.area_light(L, "Bath_Fill", (2.6, -1.8, 1.5), (0.5, 0.8, 0.6), 45, 2.5, (232, 240, 255))
    C.area_light(L, "Bath_Top", (0.3, 0.3, 2.6), (0.3, 0.6, 0), 55, 3.0)
    C.camera(sc, L, "Bath_Cam", (0.35, -3.5, 1.0), (0.35, 0.6, 0.72), lens=32)
    return sc, {"loc": (0.15, 0.3, 0), "rot": 0}


# ---------------- garden: kit.garden() + sun() + puddle() ----------------
def garden():
    sc = C.fresh_scene("Set_Garden")
    g = C.new_coll(sc, "Set_Garden")
    M = dict(grass=C.mat("Garden_Grass", (140, 214, 120), 0.95, 0.05), hill=C.mat("Garden_Hill", (132, 206, 120), 0.95, 0.05),
             hill2=C.mat("Garden_Hill2", (110, 186, 104), 0.95, 0.05), fence=C.mat("Garden_Fence", (255, 246, 230), 0.7, 0.1),
             stem=C.mat("Garden_Stem", (90, 170, 80), 0.8, 0.1), centre=C.mat("Garden_FlowerCentre", (255, 230, 120), 0.6, 0.1),
             mud=C.mat("Garden_Mud", (150, 104, 70), 0.5, 0.25), mud2=C.mat("Garden_MudShine", (175, 130, 95), 0.3, 0.4),
             bush=C.mat("Garden_Bush", (110, 186, 95), 0.9, 0.05),
             sun=C.mat("Garden_Sun", (255, 214, 80), 0.5, 0.1, emit=1.2), rim=C.mat("Garden_SunRim", (240, 170, 40), 0.5, 0.1, emit=1.0),
             ray=C.mat("Garden_SunRay", (255, 196, 60), 0.5, 0.1, emit=1.0), ink=C.mat("Garden_Ink", C.INK, 0.9, 0.0),
             cloud=C.mat("Garden_Cloud", (255, 255, 255), 0.9, 0.0, emit=0.4))
    petals = [C.mat("Garden_PetalPink", (255, 140, 170), 0.6, 0.1), C.mat("Garden_PetalYellow", (255, 210, 80), 0.6, 0.1),
              C.mat("Garden_PetalPurple", (190, 150, 255), 0.6, 0.1)]

    C.cylinder("Garden_Ground", g, 30, 0.04, M["grass"], (0, 0, -0.02), seg=48)
    for i, (x, y, rx, rz, m) in enumerate(((-6, 12, 9, 2.2, "hill"), (7, 14, 10, 2.8, "hill2"), (0, 18, 12, 3.2, "hill2"))):
        C.ellipsoid(f"Garden_Hill{i}", g, (rx, 3, rz), M[m], (x, y, -0.3), seg=32, rings=10)
    # picket fence (kit: cream pickets with rounded tops + a rail)
    fy = 1.7
    for i, x in enumerate([-4.4 + 0.32 * k for k in range(28)]):
        C.box(f"Garden_Picket{i:02}", g, (0.17, 0.04, 0.78), M["fence"], (x, fy, 0.39), bevel=0.05, bevel_seg=3, outline=OL)
    for i, z in enumerate((0.24, 0.56)):
        C.box(f"Garden_Rail{i}", g, (9.0, 0.03, 0.07), M["fence"], (0, fy + 0.04, z), bevel=0.01, outline=OL * 0.75)
    for i, (x, s) in enumerate(((-2.6, 1.0), (-1.9, 0.8), (1.6, 0.9), (2.5, 1.1), (3.3, 0.8))):
        for j, (dx, dz, r) in enumerate(((0, 0.25, 0.3), (0.28, 0.18, 0.22), (-0.26, 0.17, 0.2))):
            C.ellipsoid(f"Garden_Bush{i}_{j}", g, (r * s, 0.25 * s, r * s), M["bush"], (x + dx * s, fy - 0.25, dz * s), seg=12, rings=6, outline=OL)
    # flowers (kit: green stems, 5 round petals in pink/yellow/purple, yellow centre)
    for k, (x, y) in enumerate(((-2.3, -0.2), (-1.5, 0.5), (1.9, 0.2), (2.6, -0.4), (1.1, 0.9), (-0.9, 1.1))):
        h = 0.3 + 0.05 * (k % 2)
        C.cylinder(f"Garden_Stem{k}", g, 0.012, h, M["stem"], (x, y, h / 2), seg=8, outline=OL * 0.5)
        C.ellipsoid(f"Garden_Leaf{k}", g, (0.06, 0.015, 0.025), M["stem"], (x + 0.05, y, h * 0.4), rot=(0, math.radians(-30), 0), seg=8, rings=4, outline=OL * 0.5)
        for a in range(5):
            ang = math.radians(a * 72 + 18)
            C.ellipsoid(f"Garden_Petal{k}_{a}", g, (0.042, 0.02, 0.042), petals[k % 3],
                        (x + 0.055 * math.cos(ang), y, h + 0.055 * math.sin(ang)), seg=10, rings=5, outline=OL * 0.5)
        C.ellipsoid(f"Garden_FlowerCentre{k}", g, (0.034, 0.028, 0.034), M["centre"], (x, y - 0.012, h), seg=10, rings=5, outline=OL * 0.5)
    # mud puddle (kit.puddle)
    C.ellipsoid("Garden_Puddle", g, (0.62, 0.32, 0.018), M["mud"], (1.15, -0.45, 0.0), seg=24, rings=6, outline=OL)
    C.ellipsoid("Garden_PuddleShine", g, (0.2, 0.08, 0.01), M["mud2"], (1.0, -0.5, 0.012), seg=16, rings=4)
    # smiling sun (kit.sun) as a card in the sky, and puffy clouds
    sx, sy, sz, sr = 3.2, 10.0, 4.3, 0.62
    up = (math.radians(90), 0, 0)
    C.cylinder("Garden_SunRim", g, sr + 0.05, 0.02, M["rim"], (sx, sy + 0.02, sz), rot=up, seg=32)
    C.cylinder("Garden_Sun", g, sr, 0.03, M["sun"], (sx, sy, sz), rot=up, seg=32)
    for i in range(12):
        a = math.radians(i * 30)
        C.box(f"Garden_SunRay{i:02}", g, (0.09, 0.02, 0.3), M["ray"], (sx + (sr + 0.28) * math.cos(a), sy + 0.01, sz + (sr + 0.28) * math.sin(a)),
              rot=(0, -a + math.radians(90), 0), bevel=0.04, bevel_seg=2)
    for s in (-1, 1):
        C.ellipsoid(f"Garden_SunEye{'LR'[s > 0]}", g, (0.065, 0.01, 0.08), M["ink"], (sx + s * 0.19, sy - 0.03, sz + 0.1), seg=10, rings=5)
    C.curve_line("Garden_SunSmile", g, [(sx + 0.21 * math.cos(math.radians(a)), sy - 0.03, sz - 0.05 - 0.16 * math.sin(math.radians(a)))
                                        for a in range(20, 161, 20)], M["ink"], depth=0.022)
    for i, (x, y, z, s) in enumerate(((-2.8, 11, 4.0, 1.0), (0.6, 12, 4.9, 0.8), (-6.0, 13, 3.6, 0.9))):
        for j, (dx, dz, rx, rz) in enumerate(((0, 0, 0.9, 0.38), (0.5, 0.25, 0.55, 0.42), (-0.5, 0.12, 0.5, 0.3))):
            C.ellipsoid(f"Garden_Cloud{i}_{j}", g, (rx * s, 0.3 * s, rz * s), M["cloud"], (x + dx * s, y, z + dz * s), seg=14, rings=7)

    for o in g.objects:  # sky props must not throw shadows onto the hills
        if o.name.startswith(("Garden_Sun", "Garden_Cloud")):
            o.visible_shadow = False
    L = C.new_coll(sc, "Set_Garden_Lights")
    C.world(sc, "Garden_World", (170, 222, 255), 0.55, 1.0)
    C.sun_light(L, "Garden_SunLight", (48, 0, -28), 3.2, 8, (255, 244, 220))
    C.area_light(L, "Garden_Fill", (2.5, -3.0, 1.6), (0, 0.5, 0.5), 140, 3.0, (230, 240, 255))
    C.camera(sc, L, "Garden_Cam", (0.0, -4.4, 1.05), (0.0, 1.0, 0.75), lens=32)
    return sc, {"loc": (-0.35, 0.15, 0), "rot": 0}


# ================= sets for the other channel hosts (hosts are ~0.85 m tall, same scale as Bibi) =================
import shapes as S  # noqa: E402
from mathutils import Vector  # noqa: E402

D = math.radians
UP = (D(90), 0, 0)  # rotate a Z-axis cylinder/flat disc to face the camera (-Y)


def _sky(g, P, sun=(3.2, 10.0, 4.3), clouds=((-2.8, 11, 4.0, 1.0), (0.6, 12, 4.9, 0.8), (-6.0, 13, 3.6, 0.9))):
    """kit.sun() smiling sun card + puffy clouds, like the garden (P = name prefix)."""
    M = dict(sun=C.mat(f"{P}_Sun", (255, 214, 80), 0.5, 0.1, emit=1.2), rim=C.mat(f"{P}_SunRim", (240, 170, 40), 0.5, 0.1, emit=1.0),
             ray=C.mat(f"{P}_SunRay", (255, 196, 60), 0.5, 0.1, emit=1.0), ink=C.mat(f"{P}_Ink", C.INK, 0.9, 0.0),
             cloud=C.mat(f"{P}_Cloud", (255, 255, 255), 0.9, 0.0, emit=0.4))
    sx, sy, sz = sun; sr = 0.62
    C.cylinder(f"{P}_SunRim", g, sr + 0.05, 0.02, M["rim"], (sx, sy + 0.02, sz), rot=UP, seg=32)
    C.cylinder(f"{P}_Sun", g, sr, 0.03, M["sun"], (sx, sy, sz), rot=UP, seg=32)
    for i in range(12):
        a = D(i * 30)
        C.box(f"{P}_SunRay{i:02}", g, (0.09, 0.02, 0.3), M["ray"], (sx + (sr + 0.28) * math.cos(a), sy + 0.01, sz + (sr + 0.28) * math.sin(a)),
              rot=(0, -a + D(90), 0), bevel=0.04, bevel_seg=2)
    for s in (-1, 1):
        C.ellipsoid(f"{P}_SunEye{'LR'[s > 0]}", g, (0.065, 0.01, 0.08), M["ink"], (sx + s * 0.19, sy - 0.03, sz + 0.1), seg=10, rings=5)
    C.curve_line(f"{P}_SunSmile", g, [(sx + 0.21 * math.cos(D(a)), sy - 0.03, sz - 0.05 - 0.16 * math.sin(D(a))) for a in range(20, 161, 20)],
                 M["ink"], depth=0.022)
    for i, (x, y, z, s) in enumerate(clouds):
        for j, (dx, dz, rx, rz) in enumerate(((0, 0, 0.9, 0.38), (0.5, 0.25, 0.55, 0.42), (-0.5, 0.12, 0.5, 0.3))):
            C.ellipsoid(f"{P}_Cloud{i}_{j}", g, (rx * s, 0.3 * s, rz * s), M["cloud"], (x + dx * s, y, z + dz * s), seg=14, rings=7)
    for o in g.objects:
        if o.name.startswith((f"{P}_Sun", f"{P}_Cloud")):
            o.visible_shadow = False


def _tree(g, P, i, x, y, s, trunk, leaf, leaf2):
    C.cylinder(f"{P}_TreeTrunk{i}", g, 0.11 * s, 1.3 * s, trunk, (x, y, 0.65 * s), seg=10, r2=0.08 * s, outline=OL)
    for j, (dx, dz, r) in enumerate(((0, 1.55, 0.62), (-0.42, 1.25, 0.45), (0.45, 1.3, 0.47), (0.05, 2.0, 0.42))):
        C.ellipsoid(f"{P}_TreeTop{i}_{j}", g, (r * s, r * s * 0.9, r * s), leaf if j % 2 == 0 else leaf2, (x + dx * s, y, dz * s), seg=14, rings=7, outline=OL)


# ---------------- classroom (kids-education, Professor Hoot) ----------------
def classroom():
    sc = C.fresh_scene("Set_Classroom")
    g = C.new_coll(sc, "Set_Classroom")
    M = dict(floor=C.brick_mat("Class_Floor", (236, 206, 160), (228, 196, 150), (206, 172, 128), 1.2, 0.012, rough=0.6),
             wall=C.mat("Class_Wall", (255, 242, 204), 0.9, 0.05), dado=C.mat("Class_Dado", (196, 232, 210), 0.85, 0.05),
             trim=C.mat("Class_Trim", (255, 255, 255), 0.5, 0.2), wood=C.mat("Class_Wood", (196, 146, 100), 0.6, 0.15),
             wood2=C.mat("Class_WoodLight", (226, 184, 136), 0.6, 0.15), board=C.mat("Class_Board", (72, 132, 104), 0.8, 0.05),
             chalk=C.mat("Class_Chalk", (255, 255, 255), 0.9, 0.0, emit=0.15), chalk_y=C.mat("Class_ChalkYellow", (255, 230, 120), 0.9, 0.0, emit=0.15),
             chalk_p=C.mat("Class_ChalkPink", (255, 170, 200), 0.9, 0.0, emit=0.15), apple=C.mat("Class_Apple", (232, 70, 70), 0.35, 0.4),
             leaf=C.mat("Class_Leaf", (110, 186, 95), 0.7, 0.1), globe=C.mat("Class_GlobeSea", (110, 180, 240), 0.4, 0.3),
             land=C.mat("Class_GlobeLand", (130, 205, 110), 0.6, 0.1), metal=C.mat("Class_Metal", (200, 200, 214), 0.3, 0.6, metal=0.4),
             sky=C.mat("Class_WindowSky", (170, 222, 255), 0.5, 0.0, emit=0.9), rug_a=C.mat("Class_RugA", (255, 196, 120), 0.95, 0.05),
             rug_b=C.mat("Class_RugB", (170, 210, 255), 0.95, 0.05), rug_c=C.mat("Class_RugC", (255, 170, 200), 0.95, 0.05),
             string=C.mat("Class_String", (150, 120, 100), 0.9, 0.0))
    bright = [C.mat(f"Class_Color{i}", c, 0.5, 0.2) for i, c in enumerate(((240, 96, 96), (255, 200, 70), (100, 170, 240), (120, 200, 110),
                                                                           (190, 140, 230), (255, 150, 90)))]
    C.box("Class_Floor", g, (7, 5.5, 0.04), M["floor"], (0, 0.4, -0.02))
    C.box("Class_BackWall", g, (7, 0.04, 2.9), M["wall"], (0, 1.62, 1.45))
    C.box("Class_LeftWall", g, (0.04, 5, 2.9), M["wall"], (-2.9, -0.5, 1.45))
    C.box("Class_BackDado", g, (7, 0.03, 0.62), M["dado"], (0, 1.59, 0.31))
    C.box("Class_LeftDado", g, (0.03, 5, 0.62), M["dado"], (-2.87, -0.5, 0.31))
    C.box("Class_DadoRail", g, (7, 0.05, 0.04), M["trim"], (0, 1.57, 0.63), bevel=0.01)
    # chalkboard with friendly chalk shapes (no words: small children can't read)
    C.box("Class_BoardFrame", g, (2.1, 0.06, 1.12), M["wood"], (0, 1.57, 1.5), bevel=0.02, outline=OL)
    C.box("Class_Board", g, (1.96, 0.02, 0.98), M["board"], (0, 1.535, 1.5))
    C.box("Class_ChalkTray", g, (1.9, 0.09, 0.03), M["wood"], (0, 1.5, 0.95), bevel=0.008, outline=OL * 0.6)
    for i, (x, m) in enumerate(((-0.6, "chalk"), (-0.5, "chalk_y"), (0.55, "chalk_p"))):
        C.cylinder(f"Class_ChalkStick{i}", g, 0.008, 0.07, M[m], (x, 1.48, 0.975), rot=(0, D(90), 0), seg=8)
    by = 1.522
    C.curve_line("Class_ChalkSun", g, [(-0.55 + 0.17 * math.cos(D(a)), by, 1.62 + 0.17 * math.sin(D(a))) for a in range(0, 361, 20)], M["chalk_y"], depth=0.007)
    for i in range(8):
        a = D(i * 45)
        C.curve_line(f"Class_ChalkRay{i}", g, [(-0.55 + 0.23 * math.cos(a), by, 1.62 + 0.23 * math.sin(a)), (-0.55 + 0.31 * math.cos(a), by, 1.62 + 0.31 * math.sin(a))],
                     M["chalk_y"], depth=0.007)
    C.curve_line("Class_ChalkTriangle", g, [(-0.08, by, 1.28), (0.24, by, 1.28), (0.08, by, 1.62), (-0.08, by, 1.28)], M["chalk"], depth=0.007)
    C.curve_line("Class_ChalkSquare", g, [(0.42, by, 1.6), (0.72, by, 1.6), (0.72, by, 1.3), (0.42, by, 1.3), (0.42, by, 1.6)], M["chalk_p"], depth=0.007)
    for i, x in enumerate((-0.7, -0.55, -0.4)):  # three chalk dots: counting
        C.cylinder(f"Class_ChalkDot{i}", g, 0.035, 0.006, M["chalk"], (x, by, 1.2), rot=UP, seg=12)
    # bunting along the top of the back wall
    pts = [(-2.8 + 0.4 * k, 1.56, 2.3 - 0.07 * math.sin(math.pi * ((k % 7) / 6))) for k in range(15)]
    C.curve_line("Class_BuntingString", g, pts, M["string"], depth=0.006)
    for k in range(14):
        x = -2.6 + 0.4 * k; z = (pts[k][2] + pts[k + 1][2]) / 2
        C.cylinder(f"Class_Flag{k:02}", g, 0.12, 0.015, bright[k % 6], (x, 1.55, z - 0.06), rot=(D(90), D(180), 0), seg=3, outline=OL * 0.5)
    # teacher's desk with apple, books and a globe
    dx, dy, top = 1.55, 0.75, 0.68
    C.box("Class_DeskTop", g, (1.2, 0.62, 0.05), M["wood2"], (dx, dy, top), bevel=0.012, outline=OL)
    C.box("Class_DeskFront", g, (1.12, 0.03, 0.5), M["wood"], (dx, dy - 0.27, top - 0.3), bevel=0.01, outline=OL * 0.75)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        C.cylinder(f"Class_DeskLeg{i}", g, 0.03, top, M["wood"], (dx + sx * 0.54, dy + sy * 0.26, top / 2), seg=8, outline=OL * 0.6)
    C.ellipsoid("Class_Apple", g, (0.065, 0.065, 0.06), M["apple"], (dx - 0.35, dy - 0.1, top + 0.085), seg=14, rings=8, outline=OL * 0.6)
    C.cylinder("Class_AppleStem", g, 0.006, 0.04, M["wood"], (dx - 0.35, dy - 0.1, top + 0.155), seg=6)
    C.ellipsoid("Class_AppleLeaf", g, (0.03, 0.008, 0.015), M["leaf"], (dx - 0.325, dy - 0.1, top + 0.165), rot=(0, D(-30), 0), seg=8, rings=4)
    for i, (h, w) in enumerate(((0.05, 0.3), (0.045, 0.27), (0.05, 0.29))):
        C.box(f"Class_DeskBook{i}", g, (w, 0.21, h), bright[(i + 2) % 6], (dx + 0.05, dy + 0.05, top + 0.025 + sum(x[0] for x in ((0.05, 0), (0.045, 0), (0.05, 0))[:i]) + h / 2),
              rot=(0, 0, D(8 * (i - 1))), bevel=0.008, outline=OL * 0.6)
    gx = dx + 0.4
    C.cylinder("Class_GlobeBase", g, 0.08, 0.025, M["wood"], (gx, dy + 0.1, top + 0.04), seg=16, outline=OL * 0.6)
    C.cylinder("Class_GlobePost", g, 0.01, 0.12, M["metal"], (gx, dy + 0.1, top + 0.11), seg=8)
    C.ellipsoid("Class_Globe", g, (0.14, 0.14, 0.14), M["globe"], (gx, dy + 0.1, top + 0.3), seg=20, rings=10, outline=OL * 0.75)
    for i, (a, b, r) in enumerate(((30, 20, 0.07), (150, -10, 0.06), (260, 30, 0.05), (220, -35, 0.045))):
        n = Vector((math.cos(D(a)) * math.cos(D(b)), math.sin(D(a)) * math.cos(D(b)), math.sin(D(b))))
        C.ellipsoid(f"Class_GlobeLand{i}", g, (r, 0.012, r * 0.75), M["land"], Vector((gx, dy + 0.1, top + 0.3)) + n * 0.135, S.facing(n), seg=10, rings=5)
    C.torus("Class_GlobeRing", g, 0.165, 0.008, M["metal"], (gx, dy + 0.1, top + 0.3), rot=(D(90), D(20), 0), seg=28, rseg=6)
    # bookshelf with colourful books
    bx, byy = -2.1, 1.38
    C.box("Class_ShelfBack", g, (0.95, 0.04, 1.35), M["wood"], (bx, byy + 0.13, 0.675), outline=OL)
    for s in (-1, 1):
        C.box(f"Class_ShelfSide{'LR'[s > 0]}", g, (0.04, 0.32, 1.35), M["wood"], (bx + s * 0.455, byy, 0.675), bevel=0.008, outline=OL)
    for i, z in enumerate((0.04, 0.47, 0.9, 1.33)):
        C.box(f"Class_Shelf{i}", g, (0.95, 0.32, 0.03), M["wood2"], (bx, byy, z), bevel=0.006, outline=OL * 0.6)
    k = 0
    for row, z in enumerate((0.055, 0.485, 0.915)):
        x = bx - 0.4
        while x < bx + 0.38:
            w = 0.06 + 0.03 * ((k * 7) % 3) / 2; h = 0.26 + 0.1 * ((k * 5) % 4) / 3
            C.box(f"Class_Book{k:02}", g, (w, 0.22, h), bright[k % 6], (x + w / 2, byy - 0.02, z + h / 2), rot=(0, D(4 if k % 5 == 0 else 0), 0),
                  bevel=0.006, outline=OL * 0.5)
            x += w + 0.008; k += 1
    # ABC blocks (blank faces, bright colours)
    for i, (x, y, z, r) in enumerate(((-1.25, 0.55, 0.075, 8), (-1.08, 0.58, 0.075, -6), (-1.165, 0.57, 0.225, 14), (-0.95, 0.4, 0.075, 30))):
        C.box(f"Class_Block{i}", g, (0.15, 0.15, 0.15), bright[i], (x, y, z), rot=(0, 0, D(r)), bevel=0.015, outline=OL * 0.75)
        C.box(f"Class_BlockFace{i}", g, (0.1, 0.005, 0.1), M["trim"], (x, y, z), rot=(0, 0, D(r)), bevel=0.01).location = \
            Vector((x, y, z)) + Vector((math.sin(D(-r)) * -0.077, -0.077 * math.cos(D(r)), 0))
    # window on the left wall
    C.box("Class_WindowFrame", g, (0.06, 1.0, 0.85), M["trim"], (-2.86, 0.1, 1.55), bevel=0.02, outline=OL)
    C.box("Class_WindowSky", g, (0.02, 0.86, 0.71), M["sky"], (-2.83, 0.1, 1.55))
    C.box("Class_WindowBarV", g, (0.03, 0.03, 0.72), M["trim"], (-2.82, 0.1, 1.55))
    C.box("Class_WindowBarH", g, (0.03, 0.86, 0.03), M["trim"], (-2.82, 0.1, 1.55))
    # round rainbow rug
    for i, (r, m) in enumerate(((1.05, "rug_b"), (0.78, "rug_a"), (0.5, "rug_c"))):
        C.cylinder(f"Class_Rug{i}", g, r, 0.012, M[m], (0.05, 0.15, 0.006 + i * 0.002), seg=40, outline=OL * 0.5 if i == 0 else 0).scale = (1, 0.62, 1)
    L = C.new_coll(sc, "Set_Classroom_Lights")
    C.world(sc, "Class_World", (250, 244, 230), 0.2, 1.0)
    C.area_light(L, "Class_Key", (-1.4, -2.6, 2.5), (0.2, 0.8, 0.6), 150, 3.0, (255, 246, 232))
    C.area_light(L, "Class_Fill", (2.6, -1.8, 1.6), (0.4, 0.8, 0.6), 60, 2.5, (232, 240, 255))
    C.area_light(L, "Class_Top", (0.0, 0.4, 2.7), (0.0, 0.6, 0), 70, 3.0)
    C.camera(sc, L, "Class_Cam", (0.1, -3.6, 1.05), (0.1, 0.8, 0.8), lens=32)
    return sc, {"loc": (-0.55, 0.65, 0), "rot": 0}


# ---------------- bedroom (bedtime-stories, Luna) ----------------
def bedroom():
    sc = C.fresh_scene("Set_Bedroom")
    g = C.new_coll(sc, "Set_Bedroom")
    M = dict(floor=C.brick_mat("Bed_Floor", (214, 172, 134), (206, 164, 126), (184, 142, 108), 1.2, 0.012, rough=0.6),
             wall=C.mat("Bed_Wall", (168, 168, 222), 0.9, 0.05), wall_star=C.mat("Bed_WallStar", (255, 236, 150), 0.8, 0.05, emit=0.25),
             trim=C.mat("Bed_Trim", (240, 238, 255), 0.5, 0.2), night=C.mat("Bed_NightSky", (44, 54, 120), 0.6, 0.0, emit=0.7),
             moon=C.mat("Bed_Moon", (255, 240, 170), 0.5, 0.0, emit=2.0), star=C.mat("Bed_Star", (255, 246, 200), 0.5, 0.0, emit=2.0),
             curtain=C.mat("Bed_Curtain", (210, 180, 240), 0.95, 0.05), head=C.mat("Bed_Headboard", (255, 206, 216), 0.7, 0.1),
             frame=C.mat("Bed_Frame", (240, 196, 206), 0.7, 0.1), mattress=C.mat("Bed_Mattress", (255, 255, 255), 0.85, 0.05),
             quilt=C.mat("Bed_Quilt", (126, 120, 196), 0.95, 0.05), quilt2=C.mat("Bed_QuiltStripe", (108, 102, 178), 0.95, 0.05),
             pillow=C.mat("Bed_Pillow", (250, 250, 255), 0.9, 0.05), wood=C.mat("Bed_Wood", (200, 150, 110), 0.6, 0.15),
             shade=C.mat("Bed_LampShade", (255, 226, 160), 0.8, 0.0, emit=1.6), lampbase=C.mat("Bed_LampBase", (150, 200, 240), 0.4, 0.3),
             rug=C.mat("Bed_Rug", (200, 190, 240), 0.95, 0.05), rug2=C.mat("Bed_Rug2", (230, 222, 255), 0.95, 0.05),
             ball=C.mat("Bed_Ball", (255, 170, 190), 0.5, 0.2), book=C.mat("Bed_Book", (120, 200, 170), 0.6, 0.1))
    C.box("Bed_Floor", g, (7, 5.5, 0.04), M["floor"], (0, 0.4, -0.02))
    C.box("Bed_BackWall", g, (7, 0.04, 2.9), M["wall"], (0, 1.62, 1.45))
    C.box("Bed_LeftWall", g, (0.04, 5, 2.9), M["wall"], (-2.9, -0.5, 1.45))
    C.box("Bed_Skirting", g, (7, 0.04, 0.1), M["trim"], (0, 1.59, 0.05))
    for i, (x, z, r) in enumerate(((-2.3, 2.3, 0.07), (-1.75, 2.55, 0.05), (0.25, 2.45, 0.06), (0.75, 2.2, 0.045), (2.1, 2.5, 0.07),
                                   (2.6, 1.9, 0.05), (-0.35, 2.05, 0.04), (1.55, 2.65, 0.05))):
        S.star(f"Bed_WallStar{i}", g, r, 0.008, M["wall_star"], inner=0.5, loc=(x, 1.595, z), rot=(0, D(i * 17), 0))
    # window: night sky, crescent moon, twinkly stars, curtains
    wx, wz = -1.25, 1.55
    C.box("Bed_WindowFrame", g, (1.0, 0.07, 0.95), M["trim"], (wx, 1.585, wz), bevel=0.02, outline=OL)
    C.box("Bed_WindowSky", g, (0.86, 0.02, 0.81), M["night"], (wx, 1.55, wz))
    mx, mz = wx + 0.18, wz + 0.15
    arc = [(mx + 0.12 * math.cos(D(a)), 1.535, mz + 0.12 * math.sin(D(a))) for a in range(70, 311, 15)]
    S.tube("Bed_Moon", g, arc, [0.06 * math.sin(math.pi * k / (len(arc) - 1)) + 0.004 for k in range(len(arc))], M["moon"], seg=12, yscale=0.15)
    for i, (dx, dz, r) in enumerate(((-0.25, 0.25, 0.035), (-0.1, -0.15, 0.028), (0.25, -0.2, 0.03), (-0.3, -0.25, 0.022), (0.05, 0.3, 0.022))):
        S.star(f"Bed_SkyStar{i}", g, r, 0.008, M["star"], inner=0.45, loc=(wx + dx, 1.535, wz + dz))
    C.box("Bed_WindowBar", g, (0.03, 0.03, 0.82), M["trim"], (wx, 1.54, wz))
    for s in (-1, 1):
        C.box(f"Bed_Curtain{'LR'[s > 0]}", g, (0.24, 0.05, 1.15), M["curtain"], (wx + s * 0.6, 1.52, wz - 0.05), bevel=0.04, outline=OL)
    C.limb("Bed_CurtainRod", g, (wx - 0.8, 1.52, wz + 0.58), (wx + 0.8, 1.52, wz + 0.58), 0.015, M["wood"], seg=8, outline=OL * 0.5)
    # bed: headboard at the back wall, foot towards the camera
    bx, by0, by1 = 1.25, -0.35, 1.55
    ly, cy = by1 - by0, (by0 + by1) / 2
    C.box("Bed_Headboard", g, (1.15, 0.08, 0.95), M["head"], (bx, by1 - 0.02, 0.475), bevel=0.06, bevel_seg=3, outline=OL)
    C.box("Bed_Footboard", g, (1.15, 0.07, 0.48), M["head"], (bx, by0, 0.24), bevel=0.04, bevel_seg=3, outline=OL)
    C.box("Bed_Frame", g, (1.08, ly, 0.22), M["frame"], (bx, cy, 0.2), bevel=0.02, outline=OL)
    C.box("Bed_Mattress", g, (1.02, ly - 0.1, 0.14), M["mattress"], (bx, cy, 0.37), bevel=0.04, outline=OL * 0.75)
    C.ellipsoid("Bed_Pillow", g, (0.36, 0.17, 0.08), M["pillow"], (bx, by1 - 0.22, 0.5), seg=20, rings=8, outline=OL * 0.75)
    qy0, qy1 = by0 + 0.05, by1 - 0.5
    C.box("Bed_Quilt", g, (1.1, qy1 - qy0, 0.07), M["quilt"], (bx, (qy0 + qy1) / 2, 0.475), bevel=0.03, outline=OL)
    C.box("Bed_QuiltFold", g, (1.12, 0.12, 0.08), M["quilt2"], (bx, qy1 - 0.04, 0.485), bevel=0.035, outline=OL * 0.75)
    for k in range(1, 4):
        C.box(f"Bed_QuiltStripe{k}", g, (0.035, qy1 - qy0 - 0.16, 0.005), M["quilt2"], (bx - 0.55 + k * 0.275, (qy0 + qy1) / 2 - 0.04, 0.511))
    C.box("Bed_QuiltDrape", g, (0.05, qy1 - qy0, 0.28), M["quilt"], (bx - 0.565, (qy0 + qy1) / 2, 0.36), bevel=0.02, outline=OL * 0.75)
    # nightstand + warm lamp + bedtime book
    nx, ny = 0.3, 1.3
    C.box("Bed_Nightstand", g, (0.48, 0.4, 0.5), M["wood"], (nx, ny, 0.25), bevel=0.02, outline=OL)
    C.box("Bed_NightstandDrawer", g, (0.38, 0.02, 0.16), M["trim"], (nx, ny - 0.205, 0.32), bevel=0.01, outline=OL * 0.5)
    C.ellipsoid("Bed_DrawerKnob", g, (0.02, 0.02, 0.02), M["wood"], (nx, ny - 0.22, 0.32), seg=8, rings=4)
    C.ellipsoid("Bed_LampBase", g, (0.09, 0.09, 0.11), M["lampbase"], (nx - 0.06, ny + 0.03, 0.6), seg=16, rings=8, outline=OL * 0.75)
    C.cylinder("Bed_LampShade", g, 0.17, 0.2, M["shade"], (nx - 0.06, ny + 0.03, 0.82), seg=20, r2=0.11, outline=OL * 0.75)
    C.box("Bed_StoryBook", g, (0.2, 0.15, 0.035), M["book"], (nx + 0.12, ny - 0.06, 0.518), rot=(0, 0, D(-12)), bevel=0.006, outline=OL * 0.5)
    # rug + a soft ball
    C.cylinder("Bed_Rug", g, 1.0, 0.012, M["rug"], (-0.45, 0.3, 0.006), seg=40, outline=OL * 0.5).scale = (1, 0.6, 1)
    C.cylinder("Bed_RugInner", g, 0.72, 0.012, M["rug2"], (-0.45, 0.3, 0.008), seg=40).scale = (1, 0.6, 1)
    C.ellipsoid("Bed_Ball", g, (0.11, 0.11, 0.11), M["ball"], (-1.7, 0.55, 0.11), seg=16, rings=8, outline=OL * 0.75)
    L = C.new_coll(sc, "Set_Bedroom_Lights")
    C.world(sc, "Bed_World", (90, 96, 160), 0.25, 1.0)
    C.area_light(L, "Bed_Key", (-1.2, -2.6, 2.4), (0.2, 0.8, 0.6), 120, 3.0, (255, 232, 206))
    C.area_light(L, "Bed_Fill", (2.6, -1.8, 1.6), (0.4, 0.8, 0.6), 45, 2.5, (200, 210, 255))
    d = bpy.data.lights.new("Bed_LampLight", "POINT"); d.energy = 60; d.color = (1.0, 0.8, 0.55); d.shadow_soft_size = 0.15
    o = bpy.data.objects.new("Bed_LampLight", d); L.objects.link(o); o.location = (nx - 0.06, ny - 0.05, 0.82)
    C.camera(sc, L, "Bed_Cam", (0.1, -3.6, 1.05), (0.1, 0.8, 0.75), lens=32)
    return sc, {"loc": (-0.3, 0.35, 0), "rot": 0}


# ---------------- pond (nursery-rhymes-songs, Pip) ----------------
def pond():
    sc = C.fresh_scene("Set_Pond")
    g = C.new_coll(sc, "Set_Pond")
    M = dict(grass=C.mat("Pond_Grass", (140, 214, 120), 0.95, 0.05), hill=C.mat("Pond_Hill", (132, 206, 120), 0.95, 0.05),
             hill2=C.mat("Pond_Hill2", (110, 186, 104), 0.95, 0.05), water=C.mat("Pond_Water", (120, 196, 240), 0.08, 0.6),
             rim=C.mat("Pond_Rim", (170, 150, 120), 0.8, 0.1), stone=C.mat("Pond_Stone", (190, 190, 205), 0.7, 0.1),
             pad=C.mat("Pond_LilyPad", (100, 190, 100), 0.6, 0.15), petal=C.mat("Pond_LilyFlower", (255, 170, 200), 0.6, 0.1),
             reed=C.mat("Pond_Reed", (110, 170, 80), 0.7, 0.1), cattail=C.mat("Pond_Cattail", (150, 100, 70), 0.8, 0.05),
             barn=C.mat("Pond_Barn", (222, 92, 84), 0.7, 0.1), roof=C.mat("Pond_BarnRoof", (150, 80, 80), 0.7, 0.1),
             white=C.mat("Pond_White", (255, 250, 240), 0.6, 0.1), fence=C.mat("Pond_Fence", (255, 246, 230), 0.7, 0.1),
             trunk=C.mat("Pond_Trunk", (170, 120, 85), 0.8, 0.05), leaf=C.mat("Pond_Leaf", (110, 186, 95), 0.9, 0.05),
             leaf2=C.mat("Pond_Leaf2", (130, 200, 105), 0.9, 0.05), centre=C.mat("Pond_FlowerCentre", (255, 230, 120), 0.6, 0.1),
             yellow=C.mat("Pond_Petal", (255, 210, 80), 0.6, 0.1))
    C.cylinder("Pond_Ground", g, 30, 0.04, M["grass"], (0, 0, -0.02), seg=48)
    for i, (x, y, rx, rz, m) in enumerate(((-6, 12, 9, 2.2, "hill"), (7, 14, 10, 2.8, "hill2"), (0, 18, 12, 3.2, "hill2"))):
        C.ellipsoid(f"Pond_Hill{i}", g, (rx, 3, rz), M[m], (x, y, -0.3), seg=32, rings=10)
    # the pond: water + muddy rim + stones, lily pads, a lily flower, reeds and cattails
    px, py = 1.0, 0.75
    C.cylinder("Pond_Rim", g, 1.0, 0.03, M["rim"], (px, py, 0.0), seg=40, outline=OL).scale = (1.55, 0.78, 1)
    C.cylinder("Pond_Water", g, 0.94, 0.03, M["water"], (px, py, 0.012), seg=40).scale = (1.55, 0.78, 1)
    for i, a in enumerate(range(200, 541, 26)):
        x = px + 1.52 * math.cos(D(a)); y = py + 0.76 * math.sin(D(a)); r = 0.07 + 0.03 * ((i * 7) % 3) / 2
        C.ellipsoid(f"Pond_Stone{i:02}", g, (r, r * 0.9, r * 0.6), M["stone"], (x, y, r * 0.3), rot=(0, 0, D(i * 37)), seg=10, rings=5, outline=OL * 0.6)
    for i, (dx, dy, r) in enumerate(((-0.6, 0.1, 0.17), (0.3, 0.28, 0.14), (0.75, -0.15, 0.15), (-0.1, -0.3, 0.12))):
        C.cylinder(f"Pond_LilyPad{i}", g, r, 0.012, M["pad"], (px + dx, py + dy, 0.034), seg=18, outline=OL * 0.5)
    for k in range(6):
        a = D(k * 60)
        C.ellipsoid(f"Pond_LilyPetal{k}", g, (0.045, 0.02, 0.03), M["petal"], (px + 0.3 + 0.035 * math.cos(a), py + 0.28 + 0.035 * math.sin(a), 0.06),
                    rot=(0, 0, a), seg=10, rings=5, outline=OL * 0.4)
    C.ellipsoid("Pond_LilyCentre", g, (0.025, 0.025, 0.02), M["centre"], (px + 0.3, py + 0.28, 0.07), seg=10, rings=5)
    for i, x in enumerate((-0.35, -0.22, -0.1, 0.05, 0.18, 1.95, 2.08, 2.2)):
        h = 0.55 + 0.15 * ((i * 5) % 3) / 2; y = py + 0.6 + 0.05 * (i % 2)
        C.cylinder(f"Pond_Reed{i}", g, 0.008, h, M["reed"], (px + x - 0.15, y, h / 2), rot=(0, D(3 * (i % 3 - 1)), 0), seg=6)
        if i % 2 == 0:
            C.ellipsoid(f"Pond_Cattail{i}", g, (0.022, 0.022, 0.07), M["cattail"], (px + x - 0.15, y, h - 0.05), seg=8, rings=5, outline=OL * 0.4)
    # red barn, fence and trees in the background
    bx, by = -2.6, 5.0
    C.box("Pond_Barn", g, (1.6, 1.2, 1.2), M["barn"], (bx, by, 0.6), bevel=0.02, outline=OL)
    S.prism("Pond_BarnGable", g, [(-0.8, 0), (0.8, 0), (0, 0.56)], 1.2, M["barn"], (bx, by, 1.2), outline=OL)
    for s in (-1, 1):
        C.box(f"Pond_BarnRoof{'LR'[s > 0]}", g, (1.06, 1.35, 0.06), M["roof"], (bx + s * 0.41, by, 1.5), rot=(0, D(s * 35), 0), bevel=0.01, outline=OL)
    C.box("Pond_BarnDoor", g, (0.6, 0.02, 0.75), M["white"], (bx, by - 0.61, 0.38), bevel=0.01, outline=OL * 0.6)
    for s in (-1, 1):
        C.box(f"Pond_BarnDoorX{'LR'[s > 0]}", g, (0.06, 0.02, 0.9), M["white"], (bx, by - 0.625, 0.38), rot=(0, D(s * 38), 0), bevel=0.008)
    C.cylinder("Pond_BarnWindow", g, 0.11, 0.02, M["white"], (bx, by - 0.61, 1.38), rot=UP, seg=20, outline=OL * 0.6)
    fy = 2.6
    for i, x in enumerate([-4.6 + 0.34 * k for k in range(28)]):
        if -3.4 < x < -1.8:
            continue
        C.box(f"Pond_Picket{i:02}", g, (0.17, 0.04, 0.7), M["fence"], (x, fy, 0.35), bevel=0.05, bevel_seg=3, outline=OL)
    for i, z in enumerate((0.22, 0.5)):
        C.box(f"Pond_Rail{i}", g, (9.4, 0.03, 0.06), M["fence"], (0, fy + 0.04, z), bevel=0.01, outline=OL * 0.75)
    for i, (x, y, s) in enumerate(((2.9, 4.2, 1.1), (4.0, 5.5, 1.3), (-4.6, 4.5, 1.2))):
        _tree(g, "Pond", i, x, y, s, M["trunk"], M["leaf"], M["leaf2"])
    for k, (x, y) in enumerate(((-2.2, -0.3), (-1.6, 0.9), (2.9, 0.2), (-2.8, 1.4))):  # a few flowers in the grass
        h = 0.28
        C.cylinder(f"Pond_Stem{k}", g, 0.012, h, M["reed"], (x, y, h / 2), seg=8, outline=OL * 0.5)
        for a in range(5):
            ang = D(a * 72 + 18)
            C.ellipsoid(f"Pond_Petal{k}_{a}", g, (0.04, 0.02, 0.04), M["yellow"] if k % 2 else M["petal"],
                        (x + 0.052 * math.cos(ang), y, h + 0.052 * math.sin(ang)), seg=10, rings=5, outline=OL * 0.5)
        C.ellipsoid(f"Pond_FlowerCentre{k}", g, (0.032, 0.026, 0.032), M["centre"], (x, y - 0.012, h), seg=10, rings=5, outline=OL * 0.5)
    _sky(g, "Pond", sun=(3.4, 10.0, 4.4))
    L = C.new_coll(sc, "Set_Pond_Lights")
    C.world(sc, "Pond_World", (170, 222, 255), 0.55, 1.0)
    C.sun_light(L, "Pond_SunLight", (48, 0, -28), 3.2, 8, (255, 244, 220))
    C.area_light(L, "Pond_Fill", (2.5, -3.0, 1.6), (0, 0.5, 0.5), 140, 3.0, (230, 240, 255))
    C.camera(sc, L, "Pond_Cam", (0.0, -4.4, 1.05), (0.0, 1.0, 0.75), lens=32)
    return sc, {"loc": (-0.55, 0.0, 0), "rot": 0}


# ---------------- beach (animal-nature-facts, Tilly) ----------------
def beach():
    sc = C.fresh_scene("Set_Beach")
    g = C.new_coll(sc, "Set_Beach")
    M = dict(sand=C.mat("Beach_Sand", (246, 224, 172), 0.95, 0.05), wet=C.mat("Beach_WetSand", (226, 200, 150), 0.6, 0.2),
             sea=C.mat("Beach_Sea", (80, 196, 220), 0.1, 0.5), shallow=C.mat("Beach_Shallow", (140, 222, 226), 0.1, 0.5),
             foam=C.mat("Beach_Foam", (255, 255, 255), 0.6, 0.1), trunk=C.mat("Beach_PalmTrunk", (196, 150, 100), 0.8, 0.05),
             ring=C.mat("Beach_PalmRing", (170, 124, 80), 0.8, 0.05), frond=C.mat("Beach_Frond", (100, 190, 95), 0.8, 0.1),
             frond2=C.mat("Beach_Frond2", (80, 170, 85), 0.8, 0.1), coconut=C.mat("Beach_Coconut", (140, 96, 64), 0.7, 0.1),
             rock=C.mat("Beach_Rock", (170, 176, 196), 0.75, 0.1), rock2=C.mat("Beach_Rock2", (150, 156, 180), 0.75, 0.1),
             shell=C.mat("Beach_Shell", (255, 190, 200), 0.5, 0.2), starfish=C.mat("Beach_Starfish", (255, 150, 90), 0.6, 0.1),
             bucket=C.mat("Beach_Bucket", (240, 90, 90), 0.4, 0.3), spade=C.mat("Beach_Spade", (255, 210, 80), 0.4, 0.3),
             island=C.mat("Beach_Island", (120, 196, 110), 0.9, 0.05), boat=C.mat("Beach_Sail", (255, 255, 255), 0.6, 0.05))
    C.cylinder("Beach_Sand", g, 30, 0.04, M["sand"], (0, 0, -0.02), seg=48)
    C.box("Beach_WetSand", g, (60, 0.8, 0.02), M["wet"], (0, 1.75, -0.005))
    C.box("Beach_Shallow", g, (60, 1.2, 0.02), M["shallow"], (0, 2.6, 0.0))
    C.box("Beach_Sea", g, (60, 40, 0.02), M["sea"], (0, 23.2, 0.005))
    for i in range(14):  # wavy foam line along the shore
        x = -6.5 + i
        C.ellipsoid(f"Beach_Foam{i:02}", g, (0.55, 0.06, 0.02), M["foam"], (x, 2.05 + 0.08 * math.sin(i * 1.7), 0.012), rot=(0, 0, D(6 * math.sin(i))),
                    seg=16, rings=4)
    C.ellipsoid("Beach_Island", g, (2.4, 1.0, 0.7), M["island"], (6.5, 18, -0.15), seg=24, rings=8)
    # palm tree: curved ringed trunk, drooping fronds, coconuts
    tx, ty = -2.1, 0.95
    path = [(tx + 0.25 * (k / 8) ** 2, ty, 0.25 * k) for k in range(9)]
    S.tube("Beach_PalmTrunk", g, path, [0.13 - 0.006 * k for k in range(9)], M["trunk"], seg=12, outline=OL)
    for k in range(1, 8):
        x, y, z = path[k]
        C.torus(f"Beach_PalmRing{k}", g, 0.125 - 0.006 * k, 0.012, M["ring"], (x, y, z), seg=16, rseg=6)
    top = Vector(path[-1]) + Vector((0, 0, 0.05))
    for k in range(7):
        a = D(k * 360 / 7 + 10)
        d = Vector((math.cos(a), math.sin(a), 0))
        mid = top + d * 0.45 + Vector((0, 0, 0.12)); tip = top + d * 0.95 + Vector((0, 0, -0.25))
        S.tube(f"Beach_Frond{k}", g, [top, mid, tip], [0.03, 0.11, 0.01], M["frond"] if k % 2 else M["frond2"], seg=10, yscale=0.25, outline=OL * 0.75)
    for k in range(3):
        a = D(k * 120 + 40)
        C.ellipsoid(f"Beach_Coconut{k}", g, (0.07, 0.07, 0.07), M["coconut"], top + Vector((0.09 * math.cos(a), 0.09 * math.sin(a), -0.08)),
                    seg=12, rings=6, outline=OL * 0.6)
    # rocks on the right
    for i, (x, y, r, m) in enumerate(((2.2, 1.1, 0.42, "rock"), (2.7, 1.3, 0.3, "rock2"), (1.85, 1.35, 0.25, "rock2"), (2.95, 0.85, 0.18, "rock"))):
        C.ellipsoid(f"Beach_Rock{i}", g, (r, r * 0.8, r * 0.7), M[m], (x, y, r * 0.35), rot=(0, 0, D(i * 33)), seg=14, rings=7, outline=OL)
    # shells, a starfish, bucket and spade
    for i, (x, y, a) in enumerate(((-0.9, -0.4, 20), (1.2, -0.6, -40), (0.55, 0.55, 70))):
        S.along(f"Beach_Shell{i}", g, (x, y, 0.02), (x + 0.09 * math.cos(D(a)), y + 0.09 * math.sin(D(a)), 0.03), 0.045, M["shell"], kind="cone", r2=0.006,
                outline=OL * 0.5, seg=10)
    S.star("Beach_Starfish", g, 0.11, 0.025, M["starfish"], inner=0.4, loc=(-1.25, 0.1, 0.015), rot=(D(90), 0, D(15)), outline=OL * 0.5, bevel=0.008)
    C.cylinder("Beach_Bucket", g, 0.12, 0.2, M["bucket"], (1.45, 0.1, 0.1), seg=18, r2=0.14, outline=OL * 0.75)
    C.torus("Beach_BucketHandle", g, 0.13, 0.008, M["spade"], (1.45, 0.1, 0.2), rot=(D(90), 0, 0), seg=20, rseg=6)
    C.limb("Beach_SpadeHandle", g, (1.75, 0.2, 0.02), (1.9, 0.45, 0.34), 0.012, M["spade"], seg=8, outline=OL * 0.5)
    C.box("Beach_SpadeBlade", g, (0.12, 0.02, 0.14), M["spade"], (1.72, 0.15, 0.02), rot=(D(80), 0, D(-30)), bevel=0.02, outline=OL * 0.5)
    _sky(g, "Beach", sun=(3.0, 11.0, 4.2), clouds=((-3.0, 12, 4.1, 1.0), (1.0, 13, 5.0, 0.8), (-6.5, 14, 3.4, 0.9)))
    L = C.new_coll(sc, "Set_Beach_Lights")
    C.world(sc, "Beach_World", (165, 220, 255), 0.55, 1.0)
    C.sun_light(L, "Beach_SunLight", (50, 0, -30), 3.4, 8, (255, 244, 220))
    C.area_light(L, "Beach_Fill", (2.5, -3.0, 1.6), (0, 0.5, 0.5), 140, 3.0, (230, 240, 255))
    C.camera(sc, L, "Beach_Cam", (0.0, -4.4, 1.05), (0.0, 1.0, 0.75), lens=32)
    return sc, {"loc": (-0.4, 0.0, 0), "rot": 0}


NEW_SETS = {"classroom": (classroom, "hoot"), "bedroom": (bedroom, "luna"), "pond": (pond, "pip"), "beach": (beach, "tilly")}


# ================= STORY_ADVENTURE sets (kids-cartoon + kids-education, docs/style-guide.md) =================
# Bright, low-poly, same palette and INK outlines as the other kid sets. Built by build_all.story_sets(), which
# writes ONLY sets/kitchen.blend and sets/park.blend (never touches the existing sets).

def kitchen():
    sc = C.fresh_scene("Set_Kitchen")
    g = C.new_coll(sc, "Set_Kitchen")
    M = dict(floor=C.brick_mat("Kit_Floor", (250, 236, 210), (244, 226, 196), (222, 200, 170), 1.6, 0.02, rough=0.5),
             wall=C.mat("Kit_Wall", (255, 228, 204), 0.9, 0.05), tile=C.brick_mat("Kit_Tiles", (255, 255, 255), (246, 250, 255), (200, 222, 236), 5.0, 0.03),
             trim=C.mat("Kit_Trim", (255, 255, 255), 0.5, 0.2), cab=C.mat("Kit_Cabinet", (140, 206, 190), 0.6, 0.15),
             top=C.mat("Kit_Worktop", (250, 246, 236), 0.4, 0.3), knob=C.mat("Kit_Knob", (255, 200, 90), 0.4, 0.3),
             fridge=C.mat("Kit_Fridge", (250, 250, 255), 0.3, 0.4), fridge2=C.mat("Kit_FridgeLine", (200, 210, 225), 0.4, 0.3),
             wood=C.mat("Kit_Wood", (214, 164, 112), 0.6, 0.15), cloth=C.mat("Kit_Cloth", (255, 214, 120), 0.9, 0.05),
             dot=C.mat("Kit_ClothDot", (255, 255, 255), 0.9, 0.05), sky=C.mat("Kit_WindowSky", (170, 222, 255), 0.6, 0.0, emit=0.8),
             jar=C.mat("Kit_Jar", (190, 230, 245), 0.15, 0.5), lid=C.mat("Kit_JarLid", (240, 120, 130), 0.4, 0.3),
             cookie=C.mat("Kit_Cookie", (214, 160, 96), 0.8, 0.05), choc=C.mat("Kit_Choc", (110, 70, 50), 0.6, 0.1),
             apple=C.mat("Kit_Apple", (232, 70, 70), 0.35, 0.4), banana=C.mat("Kit_Banana", (255, 214, 90), 0.5, 0.2),
             bowl=C.mat("Kit_Bowl", (120, 175, 240), 0.4, 0.3), leaf=C.mat("Kit_Leaf", (110, 186, 95), 0.7, 0.1),
             pot=C.mat("Kit_Pot", (240, 130, 100), 0.6, 0.1), magnet=C.mat("Kit_Magnet", (200, 155, 240), 0.5, 0.2),
             rug=C.mat("Kit_Rug", (255, 190, 170), 0.95, 0.05))
    C.box("Kit_Floor", g, (7, 5.5, 0.04), M["floor"], (0, 0.4, -0.02))
    C.box("Kit_BackWall", g, (7, 0.04, 2.9), M["wall"], (0, 1.62, 1.45))
    C.box("Kit_LeftWall", g, (0.04, 5, 2.9), M["wall"], (-2.9, -0.5, 1.45))
    C.box("Kit_Skirting", g, (7, 0.04, 0.1), M["trim"], (0, 1.59, 0.05))
    C.box("Kit_TileBand", g, (2.8, 0.03, 0.42), M["tile"], (-1.275, 1.6, 1.06))
    # worktop + low cabinets along the back wall (left), wall cabinets above
    for i, x in enumerate((-2.25, -1.6, -0.95, -0.3)):
        C.box(f"Kit_Cabinet{i}", g, (0.62, 0.58, 0.78), M["cab"], (x, 1.3, 0.39), bevel=0.02, outline=OL)
        C.ellipsoid(f"Kit_Knob{i}", g, (0.03, 0.02, 0.03), M["knob"], (x + 0.2, 1.0, 0.62), seg=10, rings=5, outline=OL * 0.5)
        C.box(f"Kit_WallCab{i}", g, (0.62, 0.34, 0.6), M["cab"], (x, 1.42, 2.05), bevel=0.02, outline=OL)
        C.ellipsoid(f"Kit_WallKnob{i}", g, (0.025, 0.02, 0.025), M["knob"], (x + 0.2, 1.24, 1.85), seg=10, rings=5)
    C.box("Kit_Worktop", g, (2.7, 0.66, 0.06), M["top"], (-1.275, 1.28, 0.81), bevel=0.01, outline=OL)
    # cookie jar (the classic "missing cookie" prop), fruit bowl, plant pot on the worktop
    C.cylinder("Kit_Jar", g, 0.13, 0.26, M["jar"], (-1.75, 1.25, 0.97), seg=20, outline=OL * 0.75)
    C.cylinder("Kit_JarLid", g, 0.14, 0.05, M["lid"], (-1.75, 1.25, 1.12), seg=20, outline=OL * 0.75)
    C.ellipsoid("Kit_JarKnob", g, (0.04, 0.04, 0.035), M["lid"], (-1.75, 1.25, 1.17), seg=10, rings=5, outline=OL * 0.5)
    for i, (dx, dz) in enumerate(((-0.04, 0.9), (0.05, 0.96), (-0.03, 1.02))):
        C.cylinder(f"Kit_Cookie{i}", g, 0.07, 0.025, M["cookie"], (-1.75 + dx, 1.17, dz), rot=UP, seg=16)
        for j in range(3):
            C.ellipsoid(f"Kit_CookieChip{i}_{j}", g, (0.012, 0.006, 0.012), M["choc"],
                        (-1.75 + dx + 0.03 * math.cos(j * 2.1), 1.155, dz + 0.03 * math.sin(j * 2.1)), seg=6, rings=3)
    C.ellipsoid("Kit_Bowl", g, (0.2, 0.15, 0.07), M["bowl"], (-0.9, 1.25, 0.86), seg=20, rings=6, outline=OL * 0.75)
    for i, (dx, dz) in enumerate(((-0.07, 0.94), (0.07, 0.95))):
        C.ellipsoid(f"Kit_Apple{i}", g, (0.065, 0.065, 0.06), M["apple"], (-0.9 + dx, 1.24, dz), seg=14, rings=7, outline=OL * 0.5)
    S.tube("Kit_Banana", g, [(-0.98, 1.3, 0.96), (-0.9, 1.3, 0.93), (-0.8, 1.3, 0.97)], [0.025, 0.035, 0.02], M["banana"], seg=10, outline=OL * 0.5)
    C.cylinder("Kit_Pot", g, 0.09, 0.14, M["pot"], (-0.25, 1.3, 0.91), seg=16, r2=0.11, outline=OL * 0.75)
    for i, a in enumerate((-30, 0, 30)):
        C.ellipsoid(f"Kit_PotLeaf{i}", g, (0.05, 0.02, 0.12), M["leaf"], (-0.25 + 0.06 * math.sin(D(a)), 1.3, 1.08), rot=(0, D(a), 0), seg=10, rings=5, outline=OL * 0.4)
    # window with blue sky (right of the cabinets)
    wx, wz = 0.85, 1.6
    C.box("Kit_WindowFrame", g, (1.0, 0.07, 0.85), M["trim"], (wx, 1.585, wz), bevel=0.02, outline=OL)
    C.box("Kit_WindowSky", g, (0.86, 0.02, 0.71), M["sky"], (wx, 1.55, wz))
    C.box("Kit_WindowBar", g, (0.03, 0.03, 0.72), M["trim"], (wx, 1.54, wz))
    # tall fridge (right) with magnets
    fx = 2.1
    C.box("Kit_Fridge", g, (0.8, 0.7, 1.9), M["fridge"], (fx, 1.2, 0.95), bevel=0.06, bevel_seg=3, outline=OL)
    C.box("Kit_FridgeLine", g, (0.8, 0.02, 0.02), M["fridge2"], (fx, 0.845, 1.25))
    for i, z in enumerate((1.0, 1.5)):
        C.box(f"Kit_FridgeHandle{i}", g, (0.04, 0.05, 0.3), M["fridge2"], (fx - 0.3, 0.83, z), bevel=0.015, outline=OL * 0.5)
    for i, (dx, dz, m) in enumerate(((0.05, 1.6, "magnet"), (0.2, 1.45, "knob"), (0.1, 1.05, "apple"))):
        S.star(f"Kit_Magnet{i}", g, 0.05, 0.015, M[m], inner=0.5, loc=(fx + dx, 0.84, dz), rot=(D(90), 0, D(i * 20)))
    # round kitchen table with a dotted cloth + two stools (front right)
    tx, ty = 0.75, 0.55
    C.cylinder("Kit_TableLeg", g, 0.05, 0.6, M["wood"], (tx, ty, 0.3), seg=12, outline=OL * 0.75)
    C.cylinder("Kit_TableTop", g, 0.55, 0.05, M["wood"], (tx, ty, 0.62), seg=32, outline=OL)
    C.cylinder("Kit_Cloth", g, 0.5, 0.012, M["cloth"], (tx, ty, 0.652), seg=32)
    for k in range(7):
        a = D(k * 51)
        C.cylinder(f"Kit_ClothDot{k}", g, 0.035, 0.004, M["dot"], (tx + 0.3 * math.cos(a), ty + 0.3 * math.sin(a), 0.66), seg=10)
    for i, dx in enumerate((-0.75, 0.75)):
        C.cylinder(f"Kit_Stool{i}", g, 0.2, 0.05, M["cab"], (tx + dx, ty + 0.1, 0.42), seg=20, outline=OL * 0.75)
        C.cylinder(f"Kit_StoolLeg{i}", g, 0.035, 0.4, M["wood"], (tx + dx, ty + 0.1, 0.2), seg=10, outline=OL * 0.5)
    C.cylinder("Kit_Rug", g, 0.9, 0.012, M["rug"], (-0.3, 0.15, 0.006), seg=40, outline=OL * 0.5).scale = (1, 0.55, 1)
    L = C.new_coll(sc, "Set_Kitchen_Lights")
    C.world(sc, "Kit_World", (255, 236, 214), 0.45, 1.0)
    C.area_light(L, "Kit_Key", (-1.4, -2.6, 2.6), (0.0, 0.8, 0.6), 190, 3.2, (255, 244, 226))
    C.area_light(L, "Kit_Fill", (2.6, -2.0, 1.8), (0.3, 0.8, 0.6), 80, 2.6, (226, 238, 255))
    C.area_light(L, "Kit_Window", (wx, 1.2, 1.6), (wx, -0.5, 0.6), 40, 0.9, (220, 238, 255))
    C.camera(sc, L, "Kit_Cam", (0.1, -3.6, 1.05), (0.1, 0.8, 0.75), lens=30)
    return sc, {"loc": (-0.2, 0.25, 0), "rot": 0}


def park():
    sc = C.fresh_scene("Set_Park")
    g = C.new_coll(sc, "Set_Park")
    M = dict(grass=C.mat("Park_Grass", (140, 214, 120), 0.95, 0.05), hill=C.mat("Park_Hill", (132, 206, 120), 0.95, 0.05),
             hill2=C.mat("Park_Hill2", (110, 186, 104), 0.95, 0.05), path=C.mat("Park_Path", (236, 214, 170), 0.9, 0.05),
             frame=C.mat("Park_Frame", (110, 170, 235), 0.4, 0.3), chute=C.mat("Park_Chute", (255, 206, 90), 0.35, 0.35),
             rail=C.mat("Park_Rail", (240, 120, 130), 0.4, 0.3), seat=C.mat("Park_SwingSeat", (240, 120, 130), 0.5, 0.2),
             rope=C.mat("Park_Rope", (90, 90, 110), 0.6, 0.2), wood=C.mat("Park_Bench", (200, 140, 96), 0.6, 0.15),
             sand=C.mat("Park_Sand", (246, 224, 172), 0.95, 0.05), edge=C.mat("Park_SandEdge", (255, 170, 120), 0.6, 0.1),
             trunk=C.mat("Park_Trunk", (170, 120, 85), 0.8, 0.05), leaf=C.mat("Park_Leaf", (110, 186, 95), 0.9, 0.05),
             leaf2=C.mat("Park_Leaf2", (130, 200, 105), 0.9, 0.05), bush=C.mat("Park_Bush", (110, 186, 95), 0.9, 0.05),
             pail=C.mat("Park_Pail", (120, 175, 240), 0.4, 0.3), petal=C.mat("Park_Petal", (255, 140, 170), 0.6, 0.1),
             centre=C.mat("Park_FlowerCentre", (255, 230, 120), 0.6, 0.1), stem=C.mat("Park_Stem", (90, 170, 80), 0.8, 0.1))
    C.cylinder("Park_Ground", g, 30, 0.04, M["grass"], (0, 0, -0.02), seg=48)
    for i, (x, y, rx, rz, m) in enumerate(((-6, 12, 9, 2.2, "hill"), (7, 14, 10, 2.8, "hill2"), (0, 18, 12, 3.2, "hill2"))):
        C.ellipsoid(f"Park_Hill{i}", g, (rx, 3, rz), M[m], (x, y, -0.3), seg=32, rings=10)
    # winding path from the front to the back
    for i in range(9):
        y = -1.2 + i * 0.55; x = 0.25 * math.sin(i * 0.8)
        C.cylinder(f"Park_Path{i}", g, 0.45, 0.012, M["path"], (x, y, 0.004 + 0.0005 * i), seg=24).scale = (1.2, 0.8, 1)
    # slide (left): ladder, platform, yellow chute down towards the camera-left
    sx, sy = -1.85, 0.75
    for dx in (-0.18, 0.18):
        C.limb(f"Park_SlideLadder{'LR'[dx > 0]}", g, (sx + dx, sy + 0.35, 0.0), (sx + dx, sy + 0.05, 1.05), 0.03, M["frame"], seg=8, outline=OL)
    for k in range(1, 5):
        z = 0.22 * k; yy = sy + 0.35 - 0.3 * z / 1.05
        C.limb(f"Park_SlideRung{k}", g, (sx - 0.18, yy, z), (sx + 0.18, yy, z), 0.02, M["rail"], seg=6, outline=OL * 0.5)
    C.box("Park_SlideDeck", g, (0.5, 0.4, 0.06), M["frame"], (sx, sy - 0.12, 1.05), bevel=0.02, outline=OL)
    for dx in (-0.22, 0.22):
        C.limb(f"Park_SlideLeg{'LR'[dx > 0]}", g, (sx + dx, sy - 0.25, 0.0), (sx + dx, sy - 0.25, 1.05), 0.03, M["frame"], seg=8, outline=OL)
    C.box("Park_SlideChute", g, (0.42, 1.55, 0.04), M["chute"], (sx + 0.55, sy - 0.85, 0.56), rot=(D(-40), 0, D(-35)), bevel=0.015, outline=OL)
    for dx in (-0.22, 0.22):
        C.box(f"Park_SlideRail{'LR'[dx > 0]}", g, (0.04, 1.55, 0.09), M["rail"], (sx + 0.55 + dx * 0.82, sy - 0.85 + dx * 0.57, 0.6),
              rot=(D(-40), 0, D(-35)), bevel=0.012, outline=OL * 0.6)
    # swing set (right): A-frame, top bar, two swings
    wx, wy = 1.6, 1.25
    for s in (-1, 1):
        for d in (-1, 1):
            C.limb(f"Park_SwingLeg{'LR'[s > 0]}{'FB'[d > 0]}", g, (wx + s * 0.85, wy + d * 0.35, 0.0), (wx + s * 0.8, wy, 1.6), 0.035, M["frame"], seg=8, outline=OL)
    C.limb("Park_SwingBar", g, (wx - 0.85, wy, 1.6), (wx + 0.85, wy, 1.6), 0.035, M["rail"], seg=8, outline=OL)
    for i, dx in enumerate((-0.35, 0.35)):
        for r in (-0.17, 0.17):
            C.limb(f"Park_SwingRope{i}{'LR'[r > 0]}", g, (wx + dx + r, wy, 1.58), (wx + dx + r, wy, 0.42), 0.008, M["rope"], seg=6)
        C.box(f"Park_SwingSeat{i}", g, (0.4, 0.16, 0.04), M["seat"], (wx + dx, wy, 0.42), bevel=0.015, outline=OL * 0.75)
    # bench (back centre) + bushes + trees
    bx, by = 0.35, 1.75
    C.box("Park_BenchSeat", g, (1.1, 0.32, 0.05), M["wood"], (bx, by, 0.42), bevel=0.015, outline=OL)
    C.box("Park_BenchBack", g, (1.1, 0.05, 0.3), M["wood"], (bx, by + 0.16, 0.65), bevel=0.015, outline=OL)
    for dx in (-0.45, 0.45):
        C.box(f"Park_BenchLeg{'LR'[dx > 0]}", g, (0.06, 0.3, 0.42), M["frame"], (bx + dx, by, 0.21), bevel=0.01, outline=OL * 0.6)
    for i, (x, y, s) in enumerate(((-3.2, 3.2, 1.3), (3.4, 3.6, 1.4), (-0.9, 5.0, 1.2), (2.0, 6.0, 1.1))):
        _tree(g, "Park", i, x, y, s, M["trunk"], M["leaf"], M["leaf2"])
    for i, (x, y, s) in enumerate(((-0.9, 2.2, 1.0), (1.3, 2.4, 0.9), (-2.8, 1.6, 0.8))):
        for j, (dx, dz, r) in enumerate(((0, 0.25, 0.3), (0.28, 0.18, 0.22), (-0.26, 0.17, 0.2))):
            C.ellipsoid(f"Park_Bush{i}_{j}", g, (r * s, 0.25 * s, r * s), M["bush"], (x + dx * s, y, dz * s), seg=12, rings=6, outline=OL)
    # sandbox (front right) with a little pail
    kx, ky = 1.1, -0.55
    C.box("Park_SandEdge", g, (1.0, 0.8, 0.12), M["edge"], (kx, ky, 0.06), bevel=0.02, outline=OL)
    C.box("Park_Sand", g, (0.86, 0.66, 0.02), M["sand"], (kx, ky, 0.115))
    C.cylinder("Park_Pail", g, 0.07, 0.12, M["pail"], (kx + 0.22, ky - 0.1, 0.18), seg=14, r2=0.085, outline=OL * 0.6)
    for k, (x, y) in enumerate(((-2.4, -0.3), (-0.9, 0.9), (2.6, 0.3), (-1.3, -0.9))):
        h = 0.26
        C.cylinder(f"Park_Stem{k}", g, 0.012, h, M["stem"], (x, y, h / 2), seg=8, outline=OL * 0.5)
        for a in range(5):
            ang = D(a * 72 + 18)
            C.ellipsoid(f"Park_Petal{k}_{a}", g, (0.04, 0.02, 0.04), M["petal"], (x + 0.052 * math.cos(ang), y, h + 0.052 * math.sin(ang)),
                        seg=10, rings=5, outline=OL * 0.5)
        C.ellipsoid(f"Park_FlowerCentre{k}", g, (0.032, 0.026, 0.032), M["centre"], (x, y - 0.012, h), seg=10, rings=5, outline=OL * 0.5)
    _sky(g, "Park", sun=(-3.0, 10.5, 4.4), clouds=((2.4, 11, 4.2, 1.0), (-0.8, 12, 5.0, 0.8), (5.8, 13, 3.6, 0.9)))
    L = C.new_coll(sc, "Set_Park_Lights")
    C.world(sc, "Park_World", (170, 222, 255), 0.55, 1.0)
    C.sun_light(L, "Park_SunLight", (48, 0, 28), 3.2, 8, (255, 244, 220))
    C.area_light(L, "Park_Fill", (-2.5, -3.0, 1.6), (0, 0.5, 0.5), 140, 3.0, (230, 240, 255))
    C.camera(sc, L, "Park_Cam", (0.0, -4.4, 1.05), (0.0, 1.0, 0.75), lens=30)
    return sc, {"loc": (-0.2, 0.0, 0), "rot": 0}


STORY_SETS = {"kitchen": (kitchen, "bibi"), "park": (park, "bibi")}


# ---- more STORY_ADVENTURE locations (variety rules: rotate sets between videos) ----
def _room(g, P, wall_rgb, floor_c=((236, 206, 160), (228, 196, 150), (206, 172, 128))):
    M = dict(floor=C.brick_mat(f"{P}_Floor", *floor_c, 1.4, 0.014, rough=0.6), wall=C.mat(f"{P}_Wall", wall_rgb, 0.9, 0.05),
             trim=C.mat(f"{P}_Trim", (255, 255, 255), 0.5, 0.2))
    C.box(f"{P}_Floor", g, (7, 5.5, 0.04), M["floor"], (0, 0.4, -0.02))
    C.box(f"{P}_BackWall", g, (7, 0.04, 2.9), M["wall"], (0, 1.62, 1.45))
    C.box(f"{P}_LeftWall", g, (0.04, 5, 2.9), M["wall"], (-2.9, -0.5, 1.45))
    C.box(f"{P}_Skirting", g, (7, 0.04, 0.1), M["trim"], (0, 1.59, 0.05))
    return M


def _room_lights(sc, P, world_rgb):
    L = C.new_coll(sc, f"Set_{P}_Lights")
    C.world(sc, f"{P}_World", world_rgb, 0.45, 1.0)
    C.area_light(L, f"{P}_Key", (-1.4, -2.6, 2.6), (0.0, 0.8, 0.6), 190, 3.2, (255, 244, 226))
    C.area_light(L, f"{P}_Fill", (2.6, -2.0, 1.8), (0.3, 0.8, 0.6), 80, 2.6, (226, 238, 255))
    C.camera(sc, L, f"{P}_Cam", (0.1, -3.6, 1.05), (0.1, 0.8, 0.75), lens=30)


def bakery():
    sc = C.fresh_scene("Set_Bakery"); g = C.new_coll(sc, "Set_Bakery"); P = "Bak"
    M = _room(g, P, (255, 222, 230), ((240, 226, 206), (232, 216, 194), (210, 190, 166)))
    M.update(wood=C.mat("Bak_Wood", (196, 140, 96), 0.6, 0.15), glass=C.mat("Bak_Glass", (210, 240, 250), 0.1, 0.5),
             counter=C.mat("Bak_Counter", (255, 250, 240), 0.5, 0.2), stripe=C.mat("Bak_Stripe", (240, 120, 140), 0.6, 0.1),
             bread=C.mat("Bak_Bread", (220, 160, 90), 0.8, 0.05), crust=C.mat("Bak_Crust", (190, 125, 70), 0.8, 0.05),
             cake=C.mat("Bak_Cake", (255, 200, 220), 0.6, 0.1), icing=C.mat("Bak_Icing", (255, 255, 255), 0.5, 0.2),
             cherry=C.mat("Bak_Cherry", (230, 60, 70), 0.3, 0.4), cup=C.mat("Bak_CupCase", (140, 200, 240), 0.6, 0.1),
             oven=C.mat("Bak_Oven", (200, 120, 90), 0.8, 0.05), glow=C.mat("Bak_OvenGlow", (255, 190, 110), 0.5, 0.0, emit=1.2),
             awning=C.mat("Bak_Awning", (255, 240, 200), 0.7, 0.1))
    for i in range(14):                                                       # striped awning along the back wall
        C.box(f"Bak_Awning{i:02}", g, (0.5, 0.25, 0.08), M["stripe"] if i % 2 else M["awning"], (-3.25 + i * 0.5, 1.45, 2.45),
              rot=(D(-25), 0, 0), bevel=0.01)
    for k, z in enumerate((1.05, 1.55, 2.05)):                                # bread shelves (back right)
        C.box(f"Bak_Shelf{k}", g, (2.2, 0.3, 0.04), M["wood"], (1.3, 1.45, z), bevel=0.01, outline=OL)
        for j in range(5):
            C.ellipsoid(f"Bak_Bread{k}_{j}", g, (0.16, 0.1, 0.09), M["bread"] if j % 2 else M["crust"],
                        (0.45 + j * 0.42, 1.42, z + 0.09), seg=14, rings=7, outline=OL * 0.6)
    cx = -1.0                                                                 # display counter with a glass front (left)
    C.box("Bak_Counter", g, (2.4, 0.6, 0.85), M["counter"], (cx, 1.0, 0.425), bevel=0.02, outline=OL)
    C.box("Bak_CounterStripe", g, (2.4, 0.02, 0.12), M["stripe"], (cx, 0.69, 0.6))
    for j in range(4):                                                        # cupcakes + a cake on the counter
        x = cx - 0.9 + j * 0.4
        C.cylinder(f"Bak_CupCase{j}", g, 0.07, 0.08, M["cup"], (x, 1.0, 0.9), seg=14, r2=0.085, outline=OL * 0.5)
        C.ellipsoid(f"Bak_CupIcing{j}", g, (0.09, 0.09, 0.07), M["cake"] if j % 2 else M["icing"], (x, 1.0, 0.98), seg=14, rings=7, outline=OL * 0.5)
        C.ellipsoid(f"Bak_Cherry{j}", g, (0.025, 0.025, 0.025), M["cherry"], (x, 1.0, 1.06), seg=8, rings=4)
    C.cylinder("Bak_Cake", g, 0.22, 0.22, M["cake"], (cx + 0.75, 1.05, 0.97), seg=24, outline=OL * 0.75)
    C.cylinder("Bak_CakeTop", g, 0.23, 0.04, M["icing"], (cx + 0.75, 1.05, 1.09), seg=24)
    C.ellipsoid("Bak_CakeCherry", g, (0.04, 0.04, 0.04), M["cherry"], (cx + 0.75, 1.05, 1.14), seg=10, rings=5)
    C.box("Bak_Oven", g, (0.9, 0.5, 0.9), M["oven"], (2.3, 0.9, 0.45), bevel=0.06, outline=OL)          # oven (right)
    C.ellipsoid("Bak_OvenGlow", g, (0.28, 0.02, 0.2), M["glow"], (2.3, 0.64, 0.5), seg=16, rings=6)
    _room_lights(sc, P, (255, 226, 230))
    return sc, {"loc": (0.2, 0.2, 0), "rot": 0}


def library():
    sc = C.fresh_scene("Set_Library"); g = C.new_coll(sc, "Set_Library"); P = "Lib"
    M = _room(g, P, (214, 232, 214))
    M.update(wood=C.mat("Lib_Wood", (170, 118, 80), 0.6, 0.15), rug=C.mat("Lib_Rug", (150, 190, 240), 0.95, 0.05),
             rug2=C.mat("Lib_Rug2", (255, 214, 120), 0.95, 0.05), chair=C.mat("Lib_Chair", (240, 130, 120), 0.8, 0.05),
             sky=C.mat("Lib_Sky", (170, 222, 255), 0.6, 0.0, emit=0.8), globe=C.mat("Lib_Globe", (110, 180, 240), 0.4, 0.3),
             land=C.mat("Lib_Land", (130, 205, 110), 0.6, 0.1))
    books = [C.mat(f"Lib_Book{i}", c, 0.6, 0.1) for i, c in enumerate(((240, 110, 110), (255, 200, 90), (120, 175, 240),
                                                                      (130, 205, 130), (200, 155, 240), (255, 160, 190)))]
    for b, x0 in enumerate((-2.4, -0.9, 1.0)):                                # three tall bookcases on the back wall
        C.box(f"Lib_Case{b}", g, (1.3, 0.35, 2.2), M["wood"], (x0 + 0.65, 1.42, 1.1), bevel=0.02, outline=OL)
        for k, z in enumerate((0.3, 0.8, 1.3, 1.8)):
            C.box(f"Lib_Board{b}_{k}", g, (1.2, 0.3, 0.03), M["wood"], (x0 + 0.65, 1.38, z), outline=OL * 0.5)
            x = x0 + 0.12
            for j in range(8):
                w = 0.09 + 0.03 * ((j + k + b) % 3); h = 0.3 + 0.06 * ((j * 3 + k) % 3)
                C.box(f"Lib_Book{b}_{k}_{j}", g, (w * 0.8, 0.22, h), books[(j + k + b) % 6], (x + w / 2, 1.3, z + 0.015 + h / 2),
                      bevel=0.008, outline=OL * 0.4)
                x += w + 0.015
    C.cylinder("Lib_Rug", g, 1.1, 0.012, M["rug"], (-0.2, 0.25, 0.006), seg=40, outline=OL * 0.5).scale = (1, 0.6, 1)
    C.cylinder("Lib_RugInner", g, 0.75, 0.012, M["rug2"], (-0.2, 0.25, 0.008), seg=40).scale = (1, 0.6, 1)
    C.box("Lib_ChairSeat", g, (0.7, 0.6, 0.3), M["chair"], (1.75, 0.45, 0.25), bevel=0.08, bevel_seg=3, outline=OL)
    C.box("Lib_ChairBack", g, (0.7, 0.18, 0.7), M["chair"], (1.75, 0.72, 0.6), bevel=0.08, bevel_seg=3, outline=OL)
    for s in (-1, 1):
        C.box(f"Lib_ChairArm{'LR'[s > 0]}", g, (0.14, 0.6, 0.45), M["chair"], (1.75 + s * 0.38, 0.45, 0.35), bevel=0.06, outline=OL)
    C.box("Lib_Table", g, (0.7, 0.45, 0.04), M["wood"], (-1.6, 0.2, 0.45), bevel=0.01, outline=OL)
    for s in (-1, 1):
        C.box(f"Lib_TableLeg{'LR'[s > 0]}", g, (0.05, 0.4, 0.43), M["wood"], (-1.6 + s * 0.3, 0.2, 0.215), outline=OL * 0.5)
    for j in range(3):
        C.box(f"Lib_TableBook{j}", g, (0.25, 0.18, 0.05), books[j * 2], (-1.65, 0.2, 0.495 + j * 0.05), rot=(0, 0, D(j * 12 - 10)), bevel=0.006, outline=OL * 0.4)
    C.ellipsoid("Lib_Globe", g, (0.14, 0.14, 0.14), M["globe"], (-1.4, 0.15, 0.68), seg=18, rings=9, outline=OL * 0.6)
    C.ellipsoid("Lib_GlobeLand", g, (0.06, 0.03, 0.07), M["land"], (-1.43, 0.02, 0.7), seg=10, rings=5)
    _room_lights(sc, P, (226, 240, 226))
    return sc, {"loc": (-0.2, 0.25, 0), "rot": 0}


def rainy_street():
    sc = C.fresh_scene("Set_RainyStreet"); g = C.new_coll(sc, "Set_RainyStreet"); P = "RS"
    M = dict(pave=C.brick_mat("RS_Pavement", (214, 216, 226), (206, 208, 220), (176, 180, 196), 1.2, 0.02, rough=0.4),
             road=C.mat("RS_Road", (150, 156, 172), 0.5, 0.3), line=C.mat("RS_Line", (255, 255, 255), 0.5, 0.2),
             puddle=C.mat("RS_Puddle", (170, 205, 240), 0.05, 0.7), curb=C.mat("RS_Curb", (236, 236, 242), 0.6, 0.1),
             pole=C.mat("RS_Pole", (90, 110, 150), 0.4, 0.4), lamp=C.mat("RS_Lamp", (255, 236, 170), 0.4, 0.0, emit=1.5),
             win=C.mat("RS_Window", (255, 240, 190), 0.4, 0.0, emit=0.6), door=C.mat("RS_Door", (150, 100, 80), 0.6, 0.1),
             roof=C.mat("RS_Roof", (110, 120, 160), 0.7, 0.1), cloud=C.mat("RS_Cloud", (236, 240, 248), 0.9, 0.0, emit=0.3))
    houses = [C.mat(f"RS_House{i}", c, 0.8, 0.05) for i, c in enumerate(((255, 196, 170), (170, 214, 240), (255, 226, 150),
                                                                         (190, 226, 180), (220, 190, 240)))]
    C.box("RS_Pavement", g, (16, 4.0, 0.06), M["pave"], (0, 0.3, -0.03))
    C.box("RS_Curb", g, (16, 0.15, 0.12), M["curb"], (0, -1.75, 0.0))
    C.box("RS_Road", g, (16, 5, 0.04), M["road"], (0, -4.3, -0.06))
    for i in range(8):
        C.box(f"RS_Line{i}", g, (0.9, 0.1, 0.01), M["line"], (-7 + i * 2, -3.2, -0.035))
    for i, x in enumerate((-4.2, -2.1, 0.0, 2.1, 4.2)):                       # row of bright houses
        h = 2.6 + 0.4 * (i % 2)
        C.box(f"RS_House{i}", g, (2.0, 1.2, h), houses[i], (x, 2.9, h / 2), bevel=0.03, outline=OL)
        S.prism(f"RS_Roof{i}", g, [(-1.1, 0), (1.1, 0), (0, 0.7)], 1.3, M["roof"], (x, 2.9, h), outline=OL)
        C.box(f"RS_Door{i}", g, (0.45, 0.04, 0.85), M["door"], (x, 2.28, 0.43), bevel=0.02, outline=OL * 0.6)
        for s in (-1, 1):
            C.box(f"RS_Window{i}{'LR'[s > 0]}", g, (0.45, 0.04, 0.45), M["win"], (x + s * 0.55, 2.28, 1.55), bevel=0.02, outline=OL * 0.6)
    for i, x in enumerate((-2.6, 2.6)):                                       # friendly street lamps (lit)
        C.cylinder(f"RS_Pole{i}", g, 0.04, 2.2, M["pole"], (x, 1.3, 1.1), seg=10, outline=OL * 0.6)
        C.ellipsoid(f"RS_Lamp{i}", g, (0.14, 0.14, 0.16), M["lamp"], (x, 1.3, 2.3), seg=14, rings=7, outline=OL * 0.6)
    for i, (x, y, r) in enumerate(((0.9, -0.5, 0.45), (-1.4, 0.2, 0.35), (2.3, 0.6, 0.3))):
        C.cylinder(f"RS_Puddle{i}", g, r, 0.01, M["puddle"], (x, y, 0.005), seg=24).scale = (1.4, 0.7, 1)
    for i, (x, z) in enumerate(((-3.5, 4.6), (0.5, 5.2), (4.0, 4.8))):        # soft rain clouds (light, not stormy)
        for j, (dx, dz, rx, rz) in enumerate(((0, 0, 1.1, 0.45), (0.6, 0.3, 0.7, 0.5), (-0.6, 0.15, 0.6, 0.35))):
            C.ellipsoid(f"RS_Cloud{i}_{j}", g, (rx, 0.35, rz), M["cloud"], (x + dx, 7, z + dz), seg=14, rings=7)
    L = C.new_coll(sc, "Set_RainyStreet_Lights")
    C.world(sc, "RS_World", (196, 214, 236), 0.6, 1.0)
    C.sun_light(L, "RS_Sun", (50, 0, -20), 2.2, 20, (236, 240, 255))
    C.area_light(L, "RS_Fill", (2.5, -3.0, 1.8), (0, 0.5, 0.5), 160, 3.0, (240, 244, 255))
    C.camera(sc, L, "RS_Cam", (0.0, -4.0, 1.1), (0.0, 1.0, 0.8), lens=30)
    return sc, {"loc": (-0.3, 0.0, 0), "rot": 0}


def farm():
    sc = C.fresh_scene("Set_Farm"); g = C.new_coll(sc, "Set_Farm"); P = "Farm"
    M = dict(grass=C.mat("Farm_Grass", (150, 214, 110), 0.95, 0.05), field=C.mat("Farm_Field", (200, 170, 110), 0.95, 0.05),
             crop=C.mat("Farm_Crop", (120, 190, 90), 0.9, 0.05), barn=C.mat("Farm_Barn", (222, 92, 84), 0.7, 0.1),
             roof=C.mat("Farm_Roof", (150, 80, 80), 0.7, 0.1), white=C.mat("Farm_White", (255, 250, 240), 0.6, 0.1),
             hay=C.mat("Farm_Hay", (240, 206, 110), 0.95, 0.05), hay2=C.mat("Farm_HayEnd", (226, 186, 90), 0.95, 0.05),
             fence=C.mat("Farm_Fence", (200, 150, 100), 0.8, 0.05), trunk=C.mat("Farm_Trunk", (170, 120, 85), 0.8, 0.05),
             leaf=C.mat("Farm_Leaf", (110, 186, 95), 0.9, 0.05), leaf2=C.mat("Farm_Leaf2", (130, 200, 105), 0.9, 0.05),
             trough=C.mat("Farm_Trough", (150, 160, 180), 0.5, 0.3), water=C.mat("Farm_Water", (130, 200, 240), 0.1, 0.5),
             hill=C.mat("Farm_Hill", (132, 206, 120), 0.95, 0.05))
    C.cylinder("Farm_Ground", g, 30, 0.04, M["grass"], (0, 0, -0.02), seg=48)
    for i, (x, y, rx, rz) in enumerate(((-6, 13, 9, 2.4), (7, 15, 10, 2.8))):
        C.ellipsoid(f"Farm_Hill{i}", g, (rx, 3, rz), M["hill"], (x, y, -0.3), seg=32, rings=10)
    C.box("Farm_Field", g, (5, 2.5, 0.02), M["field"], (2.6, 5.2, 0.0))
    for i in range(6):
        C.box(f"Farm_Crop{i}", g, (4.8, 0.12, 0.12), M["crop"], (2.6, 4.2 + i * 0.4, 0.07), bevel=0.04)
    bx, by = -1.9, 3.4                                                        # big red barn (back left)
    C.box("Farm_Barn", g, (2.0, 1.5, 1.6), M["barn"], (bx, by, 0.8), bevel=0.02, outline=OL)
    S.prism("Farm_BarnGable", g, [(-1.0, 0), (1.0, 0), (0, 0.7)], 1.5, M["barn"], (bx, by, 1.6), outline=OL)
    for s in (-1, 1):
        C.box(f"Farm_Roof{'LR'[s > 0]}", g, (1.3, 1.7, 0.07), M["roof"], (bx + s * 0.52, by, 1.98), rot=(0, D(s * 35), 0), bevel=0.01, outline=OL)
    C.box("Farm_BarnDoor", g, (0.8, 0.02, 1.0), M["white"], (bx, by - 0.76, 0.5), bevel=0.01, outline=OL * 0.6)
    for s in (-1, 1):
        C.box(f"Farm_BarnDoorX{'LR'[s > 0]}", g, (0.07, 0.02, 1.2), M["white"], (bx, by - 0.775, 0.5), rot=(0, D(s * 38), 0), bevel=0.008)
    for i, (x, y) in enumerate(((0.9, 1.3), (1.5, 1.6), (1.2, 2.2))):         # round hay bales
        C.cylinder(f"Farm_Hay{i}", g, 0.38, 0.6, M["hay"], (x, y, 0.38), rot=(0, D(90), D(20 * i)), seg=20, outline=OL)
    C.box("Farm_Trough", g, (0.9, 0.35, 0.3), M["trough"], (-0.9, 0.9, 0.15), bevel=0.03, outline=OL)
    C.box("Farm_TroughWater", g, (0.8, 0.27, 0.02), M["water"], (-0.9, 0.9, 0.29))
    fy = 2.2
    for i, x in enumerate([-4.6 + 0.6 * k for k in range(16)]):              # wooden ranch fence
        C.box(f"Farm_Post{i:02}", g, (0.08, 0.08, 0.75), M["fence"], (x, fy, 0.37), bevel=0.01, outline=OL * 0.6)
    for i, z in enumerate((0.3, 0.6)):
        C.box(f"Farm_Rail{i}", g, (9.2, 0.05, 0.08), M["fence"], (0, fy, z), bevel=0.01, outline=OL * 0.6)
    for i, (x, y, s) in enumerate(((3.6, 3.0, 1.3), (-4.2, 4.5, 1.2))):
        _tree(g, "Farm", i, x, y, s, M["trunk"], M["leaf"], M["leaf2"])
    _sky(g, "Farm", sun=(2.5, 10.0, 4.4))
    L = C.new_coll(sc, "Set_Farm_Lights")
    C.world(sc, "Farm_World", (170, 222, 255), 0.55, 1.0)
    C.sun_light(L, "Farm_SunLight", (48, 0, -28), 3.2, 8, (255, 244, 220))
    C.area_light(L, "Farm_Fill", (2.5, -3.0, 1.6), (0, 0.5, 0.5), 140, 3.0, (230, 240, 255))
    C.camera(sc, L, "Farm_Cam", (0.0, -4.4, 1.05), (0.0, 1.0, 0.75), lens=30)
    return sc, {"loc": (-0.2, 0.0, 0), "rot": 0}


STORY_SETS.update({"bakery": (bakery, "bibi"), "library": (library, "bibi"), "rainy_street": (rainy_street, "bibi"),
                   "farm": (farm, "bibi")})
