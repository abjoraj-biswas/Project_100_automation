"""3D Bibi the Bunny, matching engine/characters/bibi.py (the 2D design is the source of truth).

Mapping: 2D px (relative to the head centre, y down) -> metres with K = 0.002, feet on the ground (z = 0).
Bibi is ~1.05 m tall. Low-poly (UV spheres 12-24 segments), smooth shaded, INK inverted-hull outline.
Posing: rotate the empties Bibi_HeadPivot, Bibi_EarPivot.L/R, Bibi_ArmPivot.L/R. Everything is in the
"Bibi" collection, parented to the "Bibi" root empty: link that collection into any set.
"""
import math
import bpy
from mathutils import Vector
import common as C

K = 0.002
def Z(ypx): return (300 - ypx) * K      # 2D y (px below head centre) -> height in metres
def X(xpx): return xpx * K

# palette from engine/kit.py
FUR = (246, 241, 252); FUR_SH = (226, 216, 242); PINK = (255, 168, 196); PJ = (106, 164, 222)
PJ_DOT = (236, 245, 255); TOOTH = (255, 255, 255); EYE = (40, 32, 52)

HEAD_C = Vector((0, 0, Z(0))); HEAD_R = Vector((X(116), 0.20, X(104)))
MUZ_C_Z, MUZ_R = Z(52), Vector((X(60), 0.045, X(34)))
BODY_C = Vector((0, 0, Z(172))); BODY_R = Vector((X(96), 0.17, X(110)))
OL, OL_S = 0.008, 0.004  # outline widths: 4 px and 2 px in the 2D kit


def _ell_front_y(c, r, x, z):
    k = 1 - ((x - c.x) / r.x) ** 2 - ((z - c.z) / r.z) ** 2
    return None if k <= 0 else c.y - r.y * math.sqrt(k)


def face_y(x, z):
    """Front surface (most -Y point) of head + muzzle at (x, z)."""
    ys = [_ell_front_y(HEAD_C, HEAD_R, x, z)]
    mc = Vector((0, _ell_front_y(HEAD_C, HEAD_R, 0, MUZ_C_Z) + 0.02, MUZ_C_Z))
    ys.append(_ell_front_y(mc, MUZ_R, x, z))
    return min(y for y in ys if y is not None)


def normal_rot(c, r, p):
    n = Vector(((p.x - c.x) / r.x ** 2, (p.y - c.y) / r.y ** 2, (p.z - c.z) / r.z ** 2)).normalized()
    return n.to_track_quat("Y", "Z").to_euler()


def build(sc):
    coll = C.new_coll(sc, "Bibi")
    m = dict(fur=C.mat("Bibi_Fur", FUR, 0.75, 0.15), shade=C.mat("Bibi_FurShade", FUR_SH, 0.75, 0.15),
             pink=C.mat("Bibi_Pink", PINK, 0.7, 0.15), pj=C.mat("Bibi_Pajamas", PJ, 0.8, 0.1),
             dot=C.mat("Bibi_PajamaDot", PJ_DOT, 0.8, 0.1), tooth=C.mat("Bibi_Tooth", TOOTH, 0.35, 0.4),
             eye=C.mat("Bibi_Eye", EYE, 0.15, 0.6), shine=C.mat("Bibi_EyeShine", (255, 255, 255), 0.3, 0.2, emit=0.6),
             ink=C.mat("Bibi_Ink", C.INK, 0.9, 0.0))
    root = C.empty("Bibi", coll, size=0.3)
    E, L, Y = C.ellipsoid, C.limb, C.empty

    # ---- body (pajamas), feet, tail ----
    E("Bibi_Body", coll, BODY_R, m["pj"], BODY_C, seg=24, rings=12, outline=OL, parent=root)
    for s, tag in ((-1, "L"), (1, "R")):
        E(f"Bibi_Foot.{tag}", coll, (X(42), 0.1, X(22)), m["fur"], (s * X(45), -0.04, Z(278)), seg=16, rings=8, outline=OL, parent=root)
    E("Bibi_Tail", coll, (0.055, 0.05, 0.055), m["fur"], (0, BODY_R.y - 0.01, Z(230)), seg=12, rings=6, outline=OL, parent=root)
    dots = [(-40, 130), (35, 120), (-10, 175), (45, 200), (-50, 215), (10, 245)]
    for i, (dx, dy) in enumerate(dots + [(-30, 150), (40, 160), (0, 210)]):
        x, z = X(dx), Z(dy); back = i >= len(dots)
        y = _ell_front_y(BODY_C, BODY_R, x, z)
        if back: y = -y
        p = Vector((x, y, z))
        E(f"Bibi_Dot.{i:02}", coll, (X(8), 0.006, X(8)), m["dot"], p, normal_rot(BODY_C, BODY_R, p), seg=10, rings=5, parent=root)

    # ---- arms (pivot at the shoulder; default pose = 2D default hands) ----
    for s, tag in ((-1, "L"), (1, "R")):
        sh = Vector((s * X(70), 0.0, Z(115))); hand = Vector((s * X(112), -0.03, Z(205)))
        piv = Y(f"Bibi_ArmPivot.{tag}", coll, sh, parent=root, size=0.05)
        E(f"Bibi_Shoulder.{tag}", coll, (0.036, 0.036, 0.036), m["pj"], (0, 0, 0), seg=12, rings=6, outline=OL, parent=piv)
        L(f"Bibi_Arm.{tag}", coll, (0, 0, 0), hand - sh, 0.034, m["pj"], seg=12, outline=OL, parent=piv)
        E(f"Bibi_Hand.{tag}", coll, (0.04, 0.04, 0.04), m["fur"], hand - sh, seg=12, rings=6, outline=OL, parent=piv)

    # ---- head (pivot at the neck) ----
    neck = Vector((0, 0, Z(104) - 0.02))
    hp = Y("Bibi_HeadPivot", coll, neck, parent=root, size=0.08)
    rel = lambda v: Vector(v) - neck
    E("Bibi_Head", coll, HEAD_R, m["fur"], rel(HEAD_C), seg=24, rings=12, outline=OL, parent=hp)
    mc = Vector((0, _ell_front_y(HEAD_C, HEAD_R, 0, MUZ_C_Z) + 0.02, MUZ_C_Z))
    E("Bibi_Muzzle", coll, MUZ_R, m["shade"], rel(mc), seg=16, rings=8, parent=hp)

    # ears: pivot at the base, tilted out 10 degrees like the 2D rell(..., side*10)
    for s, tag in ((-1, "L"), (1, "R")):
        base = Vector((s * X(48), 0.02, Z(-140) - X(84) + 0.03))  # 2D ear centre is 140 px ABOVE the head centre
        ep = Y(f"Bibi_EarPivot.{tag}", coll, rel(base), parent=hp, size=0.05)
        ep.rotation_euler = (0, math.radians(s * 10), 0)
        E(f"Bibi_Ear.{tag}", coll, (X(32), 0.045, X(84)), m["fur"], (0, 0, X(84) - 0.03), seg=16, rings=10, outline=OL, parent=ep)
        E(f"Bibi_EarInner.{tag}", coll, (X(15), 0.02, X(60)), m["pink"], (s * X(1), -0.038, X(84) - 0.03 - X(8)), seg=12, rings=8, parent=ep)

    # eyes + shine, cheeks, nose: sit on the face surface, oriented to its normal
    def on_face(name, x, z, r, mat, out=0.0, seg=12, rings=6, outline=0.0):
        p = Vector((x, face_y(x, z) - out, z))
        return E(name, coll, r, mat, rel(p), normal_rot(HEAD_C, HEAD_R, p), seg=seg, rings=rings, outline=outline, parent=hp)
    for s, tag in ((-1, "L"), (1, "R")):
        on_face(f"Bibi_Eye.{tag}", s * X(42), Z(-14), (X(15), 0.014, X(20)), m["eye"], out=-0.004, seg=16, rings=8)
        on_face(f"Bibi_EyeShine.{tag}", s * X(42) + X(5), Z(-21), (X(5.5), 0.006, X(6.5)), m["shine"], out=0.008)
        on_face(f"Bibi_Cheek.{tag}", s * X(74), Z(30), (X(19), 0.006, X(12)), m["pink"], out=0.0)
    on_face("Bibi_Nose", 0, Z(22), (X(11), 0.014, X(8)), m["pink"], out=0.004, outline=OL_S)

    # smile: two little arcs like the 2D mouth="smile"
    for s, tag in ((-1, "L"), (1, "R")):
        cx, cz = s * X(13), Z(38); pts = []
        for a in range(10, 171, 20):
            x = cx + X(13) * math.cos(math.radians(a)); z = cz - X(11) * math.sin(math.radians(a))
            pts.append(rel((x, face_y(x, z) - 0.003, z)))
        C.curve_line(f"Bibi_Smile.{tag}", coll, pts, m["ink"], depth=0.0045, parent=hp)
    # two front teeth
    for s, tag in ((-1, "L"), (1, "R")):
        x, z = s * X(6.5), Z(56)
        C.box(f"Bibi_Tooth.{tag}", coll, (X(11), 0.01, X(18)), m["tooth"], rel((x, face_y(x, z) - 0.002, z)),
              bevel=0.003, bevel_seg=1, outline=OL_S * 0.75, parent=hp)
    return coll, root


def build_scene():
    sc = C.fresh_scene("Bibi")
    coll, root = build(sc)
    studio = C.new_coll(sc, "Studio")
    C.cylinder("Studio_Floor", studio, 1.6, 0.02, C.mat("Studio_Floor", (236, 228, 250), 0.9, 0.05), (0, 0, -0.01), seg=48)
    C.world(sc, "Studio_World", (244, 240, 252), 0.45, 1.0)
    C.area_light(studio, "Key", (-1.6, -2.6, 2.3), (0, 0, 0.6), 260, 2.5, (255, 246, 232))
    C.area_light(studio, "Fill", (2.0, -1.8, 1.2), (0, 0, 0.5), 110, 2.0, (232, 240, 255))
    C.area_light(studio, "Rim", (0.8, 1.9, 1.9), (0, 0, 0.8), 140, 1.2)
    C.camera(sc, studio, "Studio_Cam", (0, -4.6, 0.85), (0, 0, 0.52), lens=50)
    return sc, coll, root
