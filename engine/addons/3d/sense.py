"""Five-senses teaching icons (3D stage prop "sense"). Spec: {"name": "sense", "item": "eye", "dx": 0.5, "dy": -0.1,
"z": 0.5, "size": 1.0, "at": 0.2, "tag": "a"}  item: eye | ear | nose | tongue | hand | balloon | bell | flower |
apple | teddy | num (card with digit "n") | stars (row of "count" stars; those from "from_n" pop in every "step" s).
Floats at host + (dx, dy) m, centre height z m, ~0.26 m at size 1."""
import math

KIND = "prop"
NO_SHADOW = True

SKIN = (255, 208, 170); SKIN_SH = (232, 164, 128); IRIS = (80, 160, 235); LIP = (236, 96, 120)
RED = (240, 90, 90); GOLD = (255, 206, 60); LEAF = (110, 190, 100); TED = (196, 144, 100)
INKC = (60, 44, 60); WHITE = (255, 255, 255); CREAM = (240, 214, 180)
DIGITS = {1: [[(-18, -30), (4, -52), (4, 52)]],
          2: [[(-28, -30), (-14, -50), (14, -50), (28, -30), (22, -8), (-28, 50), (30, 50)]],
          3: [[(-26, -40), (-8, -52), (18, -48), (26, -28), (14, -8), (-6, -2), (16, 6), (28, 26), (18, 46), (-6, 52), (-28, 40)]],
          4: [[(14, 52), (14, -52), (-32, 20), (32, 20)]],
          5: [[(24, -50), (-20, -50), (-24, -4), (0, -12), (22, -4), (30, 20), (18, 44), (-4, 52), (-28, 42)]]}
M = 0.0016          # metres per drawing unit (same drawing units as the 2D twin, y down)


def build(ctx, spec):
    C, S, D, col = ctx["C"], ctx["S"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    item = spec.get("item", "eye")
    pre = f"Prop_Sense_{item}_{spec.get('tag', 'a')}"
    P = {"_x": hx + spec.get("dx", 0.5), "_y": hy + spec.get("dy", -0.1), "_z": spec.get("z", 0.5)}
    root = P["root"] = C.empty(pre + "Root", col, (P["_x"], P["_y"], P["_z"]))
    num = [0]
    mats = {}

    def mat(rgb):
        if rgb not in mats:
            mats[rgb] = C.mat(f"{pre}M{len(mats)}", rgb, 0.6, 0.12, emit=0.12)
        return mats[rgb]

    def name():
        num[0] += 1
        return f"{pre}{num[0]}"

    def E(x, y, rx, ry, rgb, layer=0, ol=True, parent=None):
        return C.ellipsoid(name(), col, (rx * M, 0.012, ry * M), mat(rgb), (x * M, -0.012 * layer, -y * M),
                           outline=0.003 if ol else 0.0, parent=parent or root)

    def L(pts, rgb, w, layer=1):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            C.limb(name(), col, (a * M, -0.012 * layer, -b * M), (c * M, -0.012 * layer, -d * M), w * M / 2,
                   mat(rgb), parent=root)

    if item == "stars":
        count = spec.get("count", 1)
        for i in range(count):
            P[f"star{i}"] = S.star(name(), col, 0.06, 0.025, mat(GOLD), inner=0.5,
                                   loc=((i - (count - 1) / 2) * 0.13, 0, 0), outline=0.003, parent=root)
    elif item == "num":
        C.box(name(), col, (124 * M, 0.02, 160 * M), mat(WHITE), (0, 0.012, 0), bevel=0.02, outline=0.004, parent=root)
        for stroke in DIGITS[spec.get("n", 1)]:
            L(stroke, (40, 120, 220), 18)
    elif item == "eye":
        E(0, 0, 84, 56, WHITE)
        E(0, 0, 38, 38, IRIS, 1)
        E(0, 0, 19, 19, INKC, 2, False)
        E(10, -12, 9, 9, WHITE, 3, False)
        for a, b, c, d in ((-52, -44, -66, -70), (0, -56, 0, -84), (52, -44, 66, -70)):
            L([(a, b), (c, d)], INKC, 9)
    elif item == "ear":
        E(0, 0, 56, 80, SKIN)
        L([(-24, -30), (0, -52), (26, -38), (30, -6), (10, 18), (8, 38), (-10, 48)], SKIN_SH, 13)
        E(-8, 6, 13, 18, SKIN_SH, 1, False)
    elif item == "nose":
        L([(-12, -74), (-16, -10)], SKIN_SH, 12)
        L([(12, -74), (16, -10)], SKIN_SH, 12)
        E(-34, 28, 32, 30, SKIN, 1)
        E(34, 28, 32, 30, SKIN, 1)
        E(0, 20, 42, 42, SKIN, 2)
        E(-24, 48, 11, 7, INKC, 4, False)
        E(24, 48, 11, 7, INKC, 4, False)
    elif item == "tongue":
        E(0, -6, 84, 48, LIP)
        E(0, -8, 66, 30, (130, 50, 70), 1, False)
        E(0, 32, 38, 52, (255, 140, 160), 2)
        L([(0, 4), (0, 56)], LIP, 6, 3)
    elif item == "hand":
        for a, h in ((-39, -52), (-13, -72), (13, -70), (39, -50)):
            C.limb(name(), col, (a * M, 0, -20 * M), (a * M, 0, -h * M), 12 * M, mat(SKIN), outline=0.003, parent=root)
        C.limb(name(), col, (-30 * M, 0, -40 * M), (-74 * M, 0, 0), 13 * M, mat(SKIN), outline=0.003, parent=root)
        E(0, 34, 52, 46, SKIN, 1, False)
    elif item == "balloon":
        L([(0, 56), (-10, 78), (6, 100)], INKC, 4, 0)
        E(0, -12, 54, 68, RED)
        E(-20, -38, 12, 18, (255, 190, 190), 2, False)
    elif item == "bell":
        E(0, 52, 16, 16, (230, 150, 50))
        E(0, -66, 13, 13, GOLD)
        E(0, -18, 42, 46, GOLD, 1)
        C.box(name(), col, (84 * M, 0.024, 52 * M), mat(GOLD), (0, -0.014, -8 * M), bevel=0.004, parent=root)
        E(0, 36, 66, 16, GOLD, 2)
    elif item == "flower":
        L([(0, 20), (0, 92)], LEAF, 12, 0)
        E(26, 66, 26, 12, LEAF)
        for i in range(5):
            a = math.radians(-90 + 72 * i)
            E(40 * math.cos(a), -16 + 40 * math.sin(a), 30, 30, (255, 140, 180), 1)
        E(0, -16, 26, 26, GOLD, 3)
    elif item == "apple":
        L([(0, -40), (8, -76)], (130, 90, 60), 10, 0)
        E(30, -64, 24, 12, LEAF)
        E(-22, 6, 46, 54, RED, 1)
        E(22, 6, 46, 54, RED, 1)
        E(0, 8, 44, 50, RED, 2, False)
        E(-32, -14, 10, 16, (255, 190, 190), 4, False)
    elif item == "teddy":
        E(-44, -62, 22, 22, TED)
        E(44, -62, 22, 22, TED)
        E(0, 46, 50, 46, TED)
        E(-36, 78, 22, 18, TED, 2)
        E(36, 78, 22, 18, TED, 2)
        E(0, -28, 52, 46, TED, 1)
        E(0, -14, 26, 19, CREAM, 2, False)
        E(-19, -40, 6, 8, INKC, 3, False)
        E(19, -40, 6, 8, INKC, 3, False)
        E(0, -21, 9, 6, INKC, 4, False)
        E(0, 50, 28, 28, CREAM, 2, False)
    return P


def animate(P, t, ctx, spec):
    def pop(start):
        k = max(0.0, min(1.0, (t - start) / 0.4))
        return max(0.001, k * (1 + 0.25 * math.sin(math.pi * k)))

    size, at = spec.get("size", 1.0), spec.get("at", 0.2)
    if spec.get("item") == "stars":
        count = spec.get("count", 1)
        first = spec.get("from_n", count - 1)
        step = spec.get("step", 0.7)
        P["root"].scale = (size, size, size)
        for i in range(count):
            k = 1.0 if i < first else pop(at + (i - first) * step)
            P[f"star{i}"].scale = (k, k, k)
        return
    k = size * pop(at)
    P["root"].scale = (k, k, k)
    P["root"].location = (P["_x"], P["_y"], P["_z"] + 0.012 * math.sin(t * 2.0 + P["_x"] * 5))
    if spec.get("item") == "bell":
        P["root"].rotation_euler = (0, ctx["D"](9 * math.sin(t * 6.0)), 0)
