"""3D versions of the four 2D channel hosts (engine/characters/<host>.py is the source of truth for the look):
Professor Hoot (kids-education), Pip the Duckling (nursery-rhymes-songs), Luna the Sleepy Bear (bedtime-stories),
Tilly the Explorer Turtle (animal-nature-facts).

Same scale and rig as 3D Bibi (build_bibi.py): 2D px relative to the head centre (y down) -> metres with K = 0.002,
feet on the ground (z = 0); ~0.85 m tall. Every host is one collection "<Name>" parented to the root empty "<Name>"
and has the rig empties/objects engine/blender_render.py poses:
  <Name>_HeadPivot, <Name>_EarPivot.L/R (empty when the host has no ears), <Name>_ArmPivot.L/R, <Name>_Hand.L/R,
  <Name>_Eye.L/R (+ any <Name>_Eye* object blinks), <Name>_EyeShine.L/R
Low-poly, smooth shaded, INK inverted-hull outlines.
"""
import math
import bpy
from mathutils import Vector
import common as C
import shapes as S

K = 0.002
OL, OL_S = 0.008, 0.004
EYE = (40, 32, 52); WHITE = (255, 255, 255)
SIDES = ((-1, "L"), (1, "R"))
V = Vector


class Rig:
    def __init__(self, sc, name, ground_px):
        self.N, self.G = name, ground_px
        self.coll = C.new_coll(sc, name)
        self.root = C.empty(name, self.coll, size=0.3)
        self.hp = None

    def X(self, px): return px * K
    def Z(self, py): return (self.G - py) * K
    def P(self, px, py, y=0.0): return V((px * K, y, (self.G - py) * K))

    def mat(self, key, rgb, rough=0.7, spec=0.15, **kw):
        return C.mat(f"{self.N}_{key}", rgb, rough, spec, **kw)

    def head_pivot(self, neck_py):
        self.neck = V((0, 0, self.Z(neck_py)))
        self.hp = C.empty(f"{self.N}_HeadPivot", self.coll, self.neck, parent=self.root, size=0.08)
        return self.hp

    def rel(self, v):
        return V(v) - self.neck

    def E(self, name, r, m, loc, rot=(0, 0, 0), head=False, seg=16, rings=8, outline=0.0, parent=None):
        par = parent or (self.hp if head else self.root)
        return C.ellipsoid(f"{self.N}_{name}", self.coll, r, m, self.rel(loc) if (head and parent is None) else loc, rot,
                           seg=seg, rings=rings, outline=outline, parent=par)

    def on(self, surf, name, px, py, r, m, out=0.0, head=True, seg=12, rings=6, outline=0.0):
        """Flat feature lying on a surface at 2D point (px, py)."""
        p, n = surf.hit(px * K, self.Z(py))
        return self.E(name, r, m, p + n * out, S.facing(n), head=head, seg=seg, rings=rings, outline=outline)

    def arc(self, surf, name, cx, cy, rx, ry, a0, a1, m, depth=0.0045, out=0.003, head=True, step=15):
        """2D p.arc (PIL angles: clockwise from 3 o'clock, y down) drawn as a thin tube on a surface."""
        pts = [(self.X(cx + rx * math.cos(math.radians(a))), self.Z(cy + ry * math.sin(math.radians(a))))
               for a in range(a0, a1 + 1, step)]
        w = surf.curve(pts, out)
        if head:
            w = [tuple(self.rel(p)) for p in w]
        return C.curve_line(f"{self.N}_{name}", self.coll, w, m, depth=depth, parent=self.hp if head else self.root)

    def arm(self, tag, sh, hand, r, m, hand_r, hand_m, wing=False, flat=0.6):
        piv = C.empty(f"{self.N}_ArmPivot.{tag}", self.coll, sh, parent=self.root, size=0.05)
        d = hand - sh
        if wing:
            S.along(f"{self.N}_Wing.{tag}", self.coll, (0, 0, 0), d, r, m, flat=flat, outline=OL, parent=piv, pad=self.X(10))
        else:
            C.ellipsoid(f"{self.N}_Shoulder.{tag}", self.coll, (r * 1.05,) * 3, m, (0, 0, 0), seg=12, rings=6, outline=OL, parent=piv)
            C.limb(f"{self.N}_Arm.{tag}", self.coll, (0, 0, 0), d, r, m, seg=12, outline=OL, parent=piv)
        hand_ob = C.ellipsoid(f"{self.N}_Hand.{tag}", self.coll, hand_r, hand_m, d, seg=12, rings=6, outline=OL, parent=piv)
        return piv, hand_ob, d

    def ear_pivot(self, tag, loc_world, tilt=10):
        s = -1 if tag == "L" else 1
        ep = C.empty(f"{self.N}_EarPivot.{tag}", self.coll, self.rel(loc_world), parent=self.hp, size=0.04)
        ep.rotation_euler = (0, math.radians(s * tilt), 0)
        return ep


def _eye_mats(R):
    return dict(eye=R.mat("Eye", EYE, 0.3, 0.3), shine=R.mat("EyeShine", WHITE, 0.3, 0.2, emit=0.6),
                ink=R.mat("Ink", C.INK, 0.9, 0.0))


# ------------------------------------------------------------------ Professor Hoot
def hoot(sc):
    OWL = (184, 138, 102); OWL_SH = (160, 116, 84); OWL_LT = (214, 176, 140); CREAM = (255, 242, 216)
    BEAK = (255, 166, 64); BOW = (104, 196, 112); BOW_SH = (76, 160, 88)
    LENS = (240, 250, 255); FRAME = (96, 72, 110); CHEEK = (255, 176, 170)
    R = Rig(sc, "Hoot", 286); X, Z, P = R.X, R.Z, R.P
    m = dict(owl=R.mat("Feathers", OWL, 0.8, 0.12), sh=R.mat("FeathersDark", OWL_SH, 0.8, 0.12),
             lt=R.mat("FeathersLight", OWL_LT, 0.8, 0.12), cream=R.mat("Tummy", CREAM, 0.8, 0.1),
             beak=R.mat("Beak", BEAK, 0.5, 0.25), bow=R.mat("BowTie", BOW, 0.6, 0.2), bow_sh=R.mat("BowKnot", BOW_SH, 0.6, 0.2),
             lens=R.mat("Lens", LENS, 0.1, 0.6), frame=R.mat("Glasses", FRAME, 0.35, 0.4), cheek=R.mat("Cheek", CHEEK, 0.8, 0.1),
             **_eye_mats(R))
    for s, tag in SIDES:  # three orange toes per foot
        for k in (-1, 0, 1):
            R.E(f"Toe.{tag}{k + 2}", (X(10), 0.045, X(9)), m["beak"], (s * X(46) + k * X(15), -0.13, X(9)), seg=10, rings=5, outline=OL_S)
    body_c, body_r = P(0, 170), V((X(116), 0.19, X(112)))
    R.E("Body", body_r, m["owl"], body_c, seg=24, rings=12, outline=OL)
    tum_c, tum_r = P(0, 182, -0.016), V((X(78), 0.19, X(86)))
    R.E("Tummy", tum_r, m["cream"], tum_c, seg=28, rings=14)
    body = S.Surface((body_c, body_r))
    for s, tag in SIDES:  # stubby wings used like hands
        piv, hand, d = R.arm(tag, P(s * 92, 125), P(s * 128, 200, -0.05), X(30), m["sh"], (X(24), X(18), X(24)), m["sh"], wing=True)
        ang = math.atan2(d.z, d.x)
        for k in (-1, 0, 1):
            a = ang + math.radians(k * 35)
            C.ellipsoid(f"Hoot_WingTip.{tag}{k + 2}", R.coll, (X(9), X(7), X(9)), m["lt"],
                        (X(19) * math.cos(a), -0.004, X(19) * math.sin(a)), seg=8, rings=4, parent=hand)
    # bow tie under the chin
    p, n = body.hit(0, Z(98)); c = p + V((0, -0.022, 0))
    for s, tag in SIDES:
        ob = S.along(f"Hoot_BowTie.{tag}", R.coll, c + V((s * X(34), 0, 0)), c, X(17), m["bow"], kind="cone", r2=X(5),
                     outline=OL_S, parent=R.root, seg=12)
        S.scale_mesh(ob, 0.5, 1, 1)
    R.E("BowKnot", (X(9), 0.02, X(9)), m["bow_sh"], c + V((0, -0.008, 0)), seg=10, rings=5, outline=OL_S)

    # head
    R.head_pivot(92)
    head_c, head_r = P(0, 0), V((X(118), 0.19, X(100)))
    disc_c, disc_r = P(0, 6, -0.014), V((X(100), 0.19, X(80)))
    R.E("Head", head_r, m["owl"], head_c, head=True, seg=24, rings=12, outline=OL)
    R.E("FaceDisc", disc_r, m["lt"], disc_c, head=True, seg=24, rings=12)
    face = S.Surface((head_c, head_r), (disc_c, disc_r))
    for s, tag in SIDES:  # ear tufts (on the ear pivots so they wiggle)
        ep = R.ear_pivot(tag, P(s * 74, -64, 0.02))
        tip = V((s * math.sin(math.radians(8)) * X(66), 0, math.cos(math.radians(8)) * X(66)))
        ob = S.along(f"Hoot_Tuft.{tag}", R.coll, (0, 0, -X(10)), tip, X(26), m["sh"], kind="cone", r2=X(4), outline=OL, parent=ep, seg=12)
        S.scale_mesh(ob, 1, 0.55, 1)
        R.on(face, f"Cheek.{tag}", s * 78, 44, (X(16), 0.006, X(10)), m["cheek"], out=0.001)
        # big round glasses: rim, pale lens, eye (pupil) and shine
        p, n = face.hit(s * X(44), Z(-6))
        C.torus(f"Hoot_GlassesRim.{tag}", R.coll, X(40), X(4), m["frame"], R.rel(p + n * 0.012), S.facing_z(n), seg=28, rseg=8, parent=R.hp)
        R.E(f"Lens.{tag}", (X(37), 0.006, X(37)), m["lens"], p + n * 0.008, S.facing(n), head=True, seg=20, rings=6)
        R.E(f"Eye.{tag}", (X(19), 0.008, X(21)), m["eye"], p + n * 0.017, S.facing(n), head=True, seg=16, rings=8)
        p2, n2 = face.hit(s * X(44) + X(7), Z(-14))
        R.E(f"EyeShine.{tag}", (X(7), 0.004, X(7)), m["shine"], p2 + n2 * 0.026, S.facing(n2), head=True, seg=10, rings=5)
    a, _ = face.hit(-X(5), Z(-10)); b, _ = face.hit(X(5), Z(-10))
    C.limb("Hoot_GlassesBridge", R.coll, R.rel(a + V((0, -0.014, 0))), R.rel(b + V((0, -0.014, 0))), X(3.5), m["frame"], seg=8, parent=R.hp)
    p, n = face.hit(0, Z(30))
    S.along("Hoot_Beak", R.coll, R.rel(p - n * 0.01), R.rel(p + V((0, -0.07, -0.04))), X(16), m["beak"], kind="cone", r2=X(2),
            outline=OL_S, parent=R.hp, seg=12)
    R.arc(face, "Smile.L", -26, 50, 12, 9, 20, 120, m["ink"], depth=0.004)
    R.arc(face, "Smile.R", 26, 50, 12, 9, 60, 160, m["ink"], depth=0.004)
    return R


# ------------------------------------------------------------------ Pip the Duckling
def pip(sc):
    DUCK = (255, 218, 64); DUCK_SH = (246, 192, 40); DUCK_LT = (255, 236, 130)
    BILL = (255, 150, 50); BILL_SH = (232, 118, 30); CAP = (226, 64, 70); CAP_SH = (196, 44, 56); CHEEK = (255, 170, 140)
    R = Rig(sc, "Pip", 275); X, Z, P = R.X, R.Z, R.P
    m = dict(duck=R.mat("Down", DUCK, 0.8, 0.12), sh=R.mat("DownDark", DUCK_SH, 0.8, 0.12), lt=R.mat("DownLight", DUCK_LT, 0.8, 0.1),
             bill=R.mat("Bill", BILL, 0.45, 0.25), bill_sh=R.mat("BillDark", BILL_SH, 0.5, 0.2), cap=R.mat("Cap", CAP, 0.6, 0.15),
             cap_sh=R.mat("CapDark", CAP_SH, 0.6, 0.15), band=R.mat("CapBand", WHITE, 0.6, 0.15), cheek=R.mat("Cheek", CHEEK, 0.8, 0.1),
             **_eye_mats(R))
    for s, tag in SIDES:  # orange legs + webbed feet
        C.cylinder(f"Pip_Leg.{tag}", R.coll, X(6), X(40), m["bill"], P(s * 46, 250, -0.03), seg=10, outline=OL_S, parent=R.root)
        R.E(f"Foot.{tag}", (X(30), 0.075, X(7)), m["bill"], (s * X(46), -0.08, X(7)), seg=16, rings=6, outline=OL_S)
    body_c, body_r = P(0, 160), V((X(112), 0.19, X(92)))
    R.E("Body", body_r, m["duck"], body_c, seg=24, rings=12, outline=OL)
    R.E("Tummy", (X(70), 0.19, X(58)), m["lt"], P(0, 178, -0.012), seg=32, rings=16)
    for s, tag in SIDES:
        piv, hand, d = R.arm(tag, P(s * 80, 118), P(s * 120, 175, -0.05), X(34), m["sh"], (X(18), X(15), X(18)), m["sh"], wing=True, flat=0.5)
        ang = math.atan2(d.z, d.x)
        for k in (-1, 0, 1):
            a = ang + math.radians(k * 38)
            C.ellipsoid(f"Pip_WingTip.{tag}{k + 2}", R.coll, (X(15), X(10), X(15)), m["sh"], (X(10) * math.cos(a), 0, X(10) * math.sin(a)),
                        seg=10, rings=5, outline=OL_S, parent=hand)
    R.head_pivot(84)
    head_c, head_r = P(0, 0), V((X(100), 0.18, X(92)))
    R.E("Head", head_r, m["duck"], head_c, head=True, seg=24, rings=12, outline=OL)
    face = S.Surface((head_c, head_r))
    for k, (dx, ang) in enumerate(((-56, -20), (-42, 15))):  # fluff tuft peeking out under the cap
        R.E(f"Tuft{k}", (X(7), 0.02, X(18)), m["duck"], P(dx, -84, -0.02), (0, math.radians(-ang), 0), head=True, seg=8, rings=5, outline=OL_S)
    for s, tag in SIDES:
        ep = R.ear_pivot(tag, P(s * 70, -40))  # no ears: empty pivots keep the rig uniform
        R.on(face, f"Cheek.{tag}", s * 66, 28, (X(17), 0.006, X(11)), m["cheek"], out=0.001)
        R.on(face, f"Eye.{tag}", s * 38, -8, (X(17), 0.012, X(22)), m["eye"], out=-0.002, seg=16, rings=8)
        R.on(face, f"EyeShine.{tag}", s * 38 + 6, -16, (X(6.5), 0.004, X(7.5)), m["shine"], out=0.009, seg=10, rings=5)
        R.on(face, f"EyeShine2.{tag}", s * 38 - 5, 0, (X(3), 0.004, X(3)), m["shine"], out=0.009, seg=8, rings=4)
    # bill (smile): a wide flat orange bill sticking forward, little nostrils
    p, n = face.hit(0, Z(34))
    bill = p + V((0, -0.03, 0))
    R.E("Bill", (X(42), 0.06, X(17)), m["bill"], bill, head=True, seg=20, rings=8, outline=OL)
    for s, tag in SIDES:
        R.E(f"Nostril.{tag}", (X(3.5), 0.006, X(2.8)), m["bill_sh"], bill + V((s * X(10), -0.045, X(8))), head=True, seg=8, rings=4)
    C.curve_line("Pip_BillSmile", R.coll, [tuple(R.rel(bill + V((X(30) * math.cos(math.radians(a)), -0.05 * math.sin(math.radians(a)) - 0.004,
                                                                    -X(2) - X(4) * math.sin(math.radians(a)))))) for a in range(20, 161, 20)],
                 m["bill_sh"], depth=0.0035, parent=R.hp)
    # little red sailor cap, tilted (right side up)
    cap = C.empty("Pip_Cap", R.coll, R.rel(P(8, -82)), parent=R.hp, size=0.05); cap.rotation_euler = (0, math.radians(-8), 0)
    band = C.cylinder("Pip_CapBand", R.coll, X(66), X(16), m["band"], (0, 0, -X(8)), seg=28, outline=OL, parent=cap)
    S.scale_mesh(band, 1, 0.125 / X(66), 1)
    R.E("CapDome", (X(62), 0.12, X(48)), m["cap"], (0, 0, 0), seg=24, rings=10, outline=OL, parent=cap)
    R.E("CapPompom", (X(14), X(14), X(14)), m["cap_sh"], (0, 0, X(50)), seg=12, rings=6, outline=OL_S, parent=cap)
    for k, (dz, dx) in enumerate(((22, 16), (34, 22))):
        C.box(f"Pip_CapRibbon{k}", R.coll, (X(7), 0.008, X(22)), m["cap_sh"], (X(52) + X(dx) * 0.3, 0.09, -X(dz)),
              rot=(0, math.radians(-20 - 10 * k), 0), bevel=0.003, outline=OL_S * 0.6, parent=cap)
    return R


# ------------------------------------------------------------------ Luna the Sleepy Bear
def luna(sc):
    CREAM = (250, 236, 212); MUZZLE = (255, 248, 236); EAR_IN = (246, 198, 180); NOSE = (112, 78, 74)
    CHEEK = (255, 158, 160); CAP = (164, 212, 246); CAP_BAND = (236, 246, 255); POM = (255, 212, 84)
    BLANKET = (255, 232, 158); STITCH = (232, 186, 104)
    R = Rig(sc, "Luna", 264); X, Z, P = R.X, R.Z, R.P
    m = dict(fur=R.mat("Fur", CREAM, 0.8, 0.12), muz=R.mat("Muzzle", MUZZLE, 0.8, 0.1), ear=R.mat("EarInner", EAR_IN, 0.8, 0.1),
             nose=R.mat("Nose", NOSE, 0.35, 0.4), cheek=R.mat("Cheek", CHEEK, 0.8, 0.1), cap=R.mat("Nightcap", CAP, 0.85, 0.05),
             band=R.mat("NightcapBand", CAP_BAND, 0.85, 0.05), pom=R.mat("StarPompom", POM, 0.6, 0.15, emit=0.15),
             blanket=R.mat("StarBlanket", BLANKET, 0.9, 0.05), stitch=R.mat("Stitch", STITCH, 0.9, 0.05), **_eye_mats(R))
    for s, tag in SIDES:  # feet with pink pads
        R.E(f"Foot.{tag}", (X(38), 0.1, X(22)), m["fur"], P(s * 50, 242, -0.04), seg=16, rings=8, outline=OL)
        R.E(f"FootPad.{tag}", (X(16), 0.01, X(10)), m["ear"], P(s * 50, 244, -0.137), (math.radians(-10), 0, 0), seg=10, rings=4)
    body_c, body_r = P(0, 150), V((X(94), 0.17, X(100)))
    R.E("Body", body_r, m["fur"], body_c, seg=24, rings=12, outline=OL)
    R.E("Tummy", (X(60), 0.17, X(64)), m["muz"], P(0, 168, -0.014), seg=20, rings=10)
    body = S.Surface((body_c, body_r))
    # her small star-shaped blanket, held against the tummy
    p, n = body.hit(0, Z(162)); bc = p + V((0, -0.03, 0))
    S.star("Luna_Blanket", R.coll, X(74), 0.035, m["blanket"], inner=0.56, loc=bc, rot=(0, math.radians(2), 0), outline=OL,
           parent=R.root, bevel=0.012)
    inner = S.star_pts(X(74) * 0.66, 0.56)
    for k in range(10):
        a, b = V((inner[k][0], 0, inner[k][1])), V((inner[(k + 1) % 10][0], 0, inner[(k + 1) % 10][1]))
        for f in (0.2, 0.6):
            q0, q1 = a + (b - a) * f, a + (b - a) * (f + 0.22)
            C.curve_line(f"Luna_BlanketStitch{k}{int(f * 10)}", R.coll, [tuple(bc + q0 + V((0, -0.03, 0))), tuple(bc + q1 + V((0, -0.03, 0)))],
                         m["stitch"], depth=0.004, parent=R.root)
    for s, tag in SIDES:
        R.arm(tag, P(s * 66, 100), P(s * 100, 185, -0.05), X(17), m["fur"], (X(22), X(22), X(22)), m["fur"])
    R.head_pivot(86)
    head_c, head_r = P(0, 0), V((X(104), 0.185, X(92)))
    R.E("Head", head_r, m["fur"], head_c, head=True, seg=24, rings=12, outline=OL)
    hs = S.Surface((head_c, head_r))
    mc = V((0, hs.y(0, Z(34)) + 0.025, Z(34))); mr = V((X(46), 0.05, X(32)))
    R.E("Muzzle", mr, m["muz"], mc, head=True, seg=16, rings=8)
    face = S.Surface((head_c, head_r), (mc, mr))
    for s, tag in SIDES:
        ep = R.ear_pivot(tag, P(s * 62, -46, 0.02))
        C.ellipsoid(f"Luna_Ear.{tag}", R.coll, (X(32), 0.055, X(32)), m["fur"], (s * X(12), 0, X(18)), seg=16, rings=8, outline=OL, parent=ep)
        C.ellipsoid(f"Luna_EarInner.{tag}", R.coll, (X(17), 0.012, X(17)), m["ear"], (s * X(12), -0.05, X(20)), seg=12, rings=6, parent=ep)
        R.on(face, f"Cheek.{tag}", s * 64, 30, (X(18), 0.006, X(11)), m["cheek"], out=0.001)
        # sleepy eyes: lower half of the eye under a soft lid line
        p, n = face.hit(s * X(38), Z(-4))
        S.half_ellipsoid(f"Luna_Eye.{tag}", R.coll, (X(15), 0.01, X(17)), m["eye"], R.rel(p + n * 0.001), S.facing(n), parent=R.hp)
        R.on(face, f"EyeShine.{tag}", s * 38 + 5, 3, (X(4), 0.004, X(4)), m["shine"], out=0.009, seg=8, rings=4)
        # soft arched lid (content, sleepy), ends tucked down at the corners
        pts = [(X(s * 38 + 16.5 * math.cos(math.radians(a))), Z(-3 - 4 * math.sin(math.radians(a)))) for a in range(180, -1, -20)]
        C.curve_line(f"Luna_EyeLid.{tag}", R.coll, [tuple(R.rel(q)) for q in face.curve(pts, 0.004)], m["ink"], depth=0.005, parent=R.hp)
    R.on(face, "Nose", 0, 22, (X(13), 0.02, X(9)), m["nose"], out=0.004, outline=OL_S)
    R.arc(face, "Smile.L", -10, 36, 10, 9, 10, 170, m["ink"], depth=0.004)
    R.arc(face, "Smile.R", 10, 36, 10, 9, 10, 170, m["ink"], depth=0.004)
    # light-blue nightcap: band + soft cone drooping to the right + yellow star pompom
    band = C.cylinder("Luna_CapBand", R.coll, X(90), X(30), m["band"], R.rel(P(0, -67)), seg=28, outline=OL, parent=R.hp)
    S.scale_mesh(band, 1, 0.14 / X(90), 1)
    for k in range(-3, 4):
        x = X(k * 24); y = -0.14 * math.sqrt(max(0.0, 1 - (x / X(90)) ** 2)) - 0.003
        C.ellipsoid(f"Luna_CapDot{k + 3}", R.coll, (X(4), 0.004, X(4)), m["cap"], R.rel(V((x, y, Z(-67)))), seg=8, rings=4, parent=R.hp)
    path = [(0, -60), (0, -84), (8, -114), (38, -140), (82, -146), (118, -126), (134, -108)]
    radii = [86, 84, 64, 44, 28, 15, 7]
    S.tube("Luna_Nightcap", R.coll, [R.rel(P(x, y)) for x, y in path], [X(r) for r in radii], m["cap"], seg=18, yscale=0.8,
           outline=OL, parent=R.hp)
    S.star("Luna_CapStar", R.coll, X(26), 0.03, m["pom"], inner=0.5, loc=R.rel(P(140, -100)), rot=(0, math.radians(12), 0),
           outline=OL_S, parent=R.hp, bevel=0.006)
    return R


# ------------------------------------------------------------------ Tilly the Explorer Turtle
def tilly(sc):
    SKIN = (150, 210, 120); SKIN_SH = (120, 186, 98); SHELL = (70, 180, 175); SHELL_LT = (130, 214, 204)
    BELLY = (255, 238, 186); BELLY_SH = (236, 214, 156); HAT = (232, 210, 160); HAT_SH = (210, 184, 128); BAND = (150, 104, 70)
    BINO = (60, 110, 120); BINO_LT = (150, 210, 230); STRAP = (150, 104, 70); CHEEK = (255, 170, 150)
    R = Rig(sc, "Tilly", 282); X, Z, P = R.X, R.Z, R.P
    m = dict(skin=R.mat("Skin", SKIN, 0.75, 0.15), skin_sh=R.mat("SkinDark", SKIN_SH, 0.75, 0.15), shell=R.mat("Shell", SHELL, 0.45, 0.3),
             shell_lt=R.mat("ShellHex", SHELL_LT, 0.45, 0.3), belly=R.mat("Belly", BELLY, 0.7, 0.15), belly_sh=R.mat("BellyLine", BELLY_SH, 0.7, 0.1),
             hat=R.mat("Hat", HAT, 0.85, 0.05), hat_sh=R.mat("HatBrim", HAT_SH, 0.85, 0.05), band=R.mat("HatBand", BAND, 0.8, 0.05),
             bino=R.mat("Binoculars", BINO, 0.35, 0.4), lens=R.mat("BinocularLens", BINO_LT, 0.1, 0.6), strap=R.mat("Strap", STRAP, 0.8, 0.05),
             cheek=R.mat("Cheek", CHEEK, 0.8, 0.1), white=R.mat("EyeWhite", WHITE, 0.4, 0.2), **_eye_mats(R))
    # shell behind the body, light hexagons on the back and around the rim
    sh_c, sh_r = P(0, 168, 0.07), V((X(128), 0.2, X(120)))
    R.E("Shell", sh_r, m["shell"], sh_c, seg=28, rings=14, outline=OL)
    def hexagon(name, p, n):
        C.cylinder(f"Tilly_{name}", R.coll, X(17), 0.012, m["shell_lt"], p + n * 0.002, S.facing_z(n), seg=6, outline=OL_S * 0.6, parent=R.root)
    k = 0
    for row in range(6):
        zz = 80 + row * 34
        for col in range(-3, 4):
            xx = col * 36 + (18 if row % 2 else 0)
            x, z = X(xx), Z(zz)
            q = 1 - ((x - sh_c.x) / sh_r.x) ** 2 - ((z - sh_c.z) / sh_r.z) ** 2
            if q < 0.18:
                continue
            p = V((x, sh_c.y + sh_r.y * math.sqrt(q), z))
            n = V(((p.x - sh_c.x) / sh_r.x ** 2, (p.y - sh_c.y) / sh_r.y ** 2, (p.z - sh_c.z) / sh_r.z ** 2)).normalized()
            hexagon(f"ShellHexBack{k:02}", p, n); k += 1
    for i in range(14):  # rim hexagons peeking out round the belly (2D: -200..20 degrees)
        a = math.radians(-200 + i * (220 / 13))
        x, z = 0.88 * sh_r.x * math.cos(a), sh_c.z - 0.84 * sh_r.z * math.sin(a)
        q = 1 - (x / sh_r.x) ** 2 - ((z - sh_c.z) / sh_r.z) ** 2
        p = V((x, sh_c.y - sh_r.y * math.sqrt(max(q, 0.0)), z))
        n = V((p.x / sh_r.x ** 2, (p.y - sh_c.y) / sh_r.y ** 2, (p.z - sh_c.z) / sh_r.z ** 2)).normalized()
        hexagon(f"ShellHexRim{i:02}", p, n)
    for s, tag in SIDES:  # legs + feet
        C.box(f"Tilly_Leg.{tag}", R.coll, (X(44), 0.09, X(54)), m["skin"], P(s * 52, 241, -0.02), bevel=0.025, outline=OL, parent=R.root)
        R.E(f"Foot.{tag}", (X(32), 0.1, X(14)), m["skin"], (s * X(58), -0.06, X(14)), seg=16, rings=6, outline=OL)
    C.cylinder("Tilly_Neck", R.coll, X(34), X(56), m["skin"], P(0, 82), seg=16, outline=OL, parent=R.root)
    bel_c, bel_r = P(0, 172, -0.02), V((X(88), 0.17, X(96)))
    R.E("Belly", bel_r, m["belly"], bel_c, seg=24, rings=12, outline=OL)
    belly = S.Surface((bel_c, bel_r))
    for name, pts in (("BellyLine0", [(X(x), Z(140)) for x in range(-70, 71, 14)]), ("BellyLine1", [(X(x), Z(196)) for x in range(-80, 81, 16)]),
                      ("BellyLine2", [(0, Z(y)) for y in range(84, 261, 16)])):
        C.curve_line(f"Tilly_{name}", R.coll, belly.curve(pts, 0.002), m["belly_sh"], depth=0.004, parent=R.root)
    for s, tag in SIDES:
        piv, hand, d = R.arm(tag, P(s * 82, 120), P(s * 128, 200, -0.05), X(14), m["skin"], (X(19), X(19), X(19)), m["skin"])
        a0 = math.atan2(d.z, d.x)
        for c in (-0.6, 0, 0.6):
            C.ellipsoid(f"Tilly_Claw.{tag}{c:+.1f}", R.coll, (X(3.5),) * 3, m["skin_sh"],
                        (X(15) * math.cos(a0 + c), -X(8), X(15) * math.sin(a0 + c)), seg=6, rings=4, parent=hand)
    # binoculars on a strap
    yb = belly.y(0, Z(142))
    for s, tag in SIDES:
        x = s * X(17)
        C.cylinder(f"Tilly_Binocular.{tag}", R.coll, X(13), 0.06, m["bino"], (x, yb - 0.03, Z(142)), rot=(math.radians(90), 0, 0), seg=14,
                   outline=OL_S, parent=R.root)
        C.cylinder(f"Tilly_BinocularLens.{tag}", R.coll, X(10), 0.006, m["lens"], (x, yb - 0.062, Z(142)), rot=(math.radians(90), 0, 0), seg=14,
                   parent=R.root)
    C.box("Tilly_BinocularBridge", R.coll, (X(12), 0.035, X(14)), m["bino"], (0, yb - 0.03, Z(140)), bevel=0.004, outline=OL_S, parent=R.root)
    neck_s = S.Surface((bel_c, bel_r), (P(0, 82), V((X(60), X(40), X(40)))))
    strap = [(X(48 * math.cos(math.radians(a))), Z(86 + 40 * math.sin(math.radians(a)))) for a in range(10, 171, 16)]
    C.curve_line("Tilly_Strap", R.coll, neck_s.curve(strap, 0.004), m["strap"], depth=0.005, parent=R.root)

    R.head_pivot(78)
    head_c, head_r = P(0, 0), V((X(98), 0.18, X(88)))
    R.E("Head", head_r, m["skin"], head_c, head=True, seg=24, rings=12, outline=OL)
    face = S.Surface((head_c, head_r))
    for s, tag in SIDES:
        R.ear_pivot(tag, P(s * 70, -40))  # no ears: empty pivots keep the rig uniform
        R.on(face, f"Cheek.{tag}", s * 64, 30, (X(16), 0.006, X(10)), m["cheek"], out=0.001)
        R.on(face, f"EyeWhite.{tag}", s * 36, -4, (X(22), 0.014, X(25)), m["white"], out=-0.004, seg=16, rings=8, outline=OL_S)
        R.on(face, f"Eye.{tag}", s * 36, -1, (X(14), 0.006, X(17)), m["eye"], out=0.008, seg=14, rings=7)
        R.on(face, f"EyeShine.{tag}", s * 36 + 5, -8, (X(5.5), 0.004, X(6.5)), m["shine"], out=0.013, seg=8, rings=4)
        R.on(face, f"Nostril.{tag}", s * 8, 18, (X(3), 0.004, X(2.5)), m["skin_sh"], out=0.001, seg=8, rings=4)
    R.arc(face, "Smile", 0, 30, 30, 18, 20, 160, m["ink"], depth=0.0048)
    hat = C.empty("Tilly_Hat", R.coll, R.rel(P(4, -78)), parent=R.hp, size=0.05); hat.rotation_euler = (0, math.radians(-6), 0)
    R.E("HatBrim", (X(118), 0.235, X(7)), m["hat_sh"], (0, 0, 0), seg=28, rings=8, outline=OL, parent=hat)
    R.E("HatDome", (X(78), 0.165, X(66)), m["hat"], (0, 0, 0), seg=24, rings=12, outline=OL, parent=hat)
    R.E("HatBand", (X(80.5), 0.169, X(9)), m["band"], (0, 0, X(12)), seg=24, rings=6, parent=hat)
    R.E("HatButton", (X(9), 0.03, X(7)), m["hat_sh"], (0, 0, X(65)), seg=10, rings=5, outline=OL_S, parent=hat)
    return R


HOSTS = {"hoot": ("Hoot", hoot), "pip": ("Pip", pip), "luna": ("Luna", luna), "tilly": ("Tilly", tilly)}


def build_scene(key):
    name, fn = HOSTS[key]
    sc = C.fresh_scene(name)
    R = fn(sc)
    studio = C.new_coll(sc, f"{name}_Studio")
    C.cylinder(f"{name}_StudioFloor", studio, 1.6, 0.02, C.mat("Studio_Floor", (236, 228, 250), 0.9, 0.05), (0, 0, -0.01), seg=48)
    C.world(sc, "Studio_World", (244, 240, 252), 0.45, 1.0)
    C.area_light(studio, f"{name}_Key", (-1.6, -2.6, 2.3), (0, 0, 0.6), 260, 2.5, (255, 246, 232))
    C.area_light(studio, f"{name}_Fill", (2.0, -1.8, 1.2), (0, 0, 0.5), 110, 2.0, (232, 240, 255))
    C.area_light(studio, f"{name}_Rim", (0.8, 1.9, 1.9), (0, 0, 0.8), 140, 1.2)
    C.camera(sc, studio, f"{name}_StudioCam", (0, -4.2, 0.75), (0, 0, 0.45), lens=50)
    return sc, R.coll, R.root
