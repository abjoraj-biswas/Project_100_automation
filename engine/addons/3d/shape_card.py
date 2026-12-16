"""Shape-hunt teaching items (3D stage prop "shape_card"). Spec: {"name": "shape_card", "item": "circle",
"dx": 0.55, "dy": -0.1, "z": 0.55, "size": 1.0, "at": 0.2, "tag": "a"}  item: circle | square | triangle |
rectangle (tall) | star (big flat shapes with a smile) | clock | window | pizza | door | sticker (everyday things of
those shapes). "face": false hides the smile. "mark": true = a white dot pops on each side in turn (from "mark_at",
every "step" s). Floats at host + (dx, dy) m, centre height z m, ~0.34 m at size 1."""
import math

KIND = "prop"
NO_SHADOW = True

INKC = (60, 44, 60); WHITE = (255, 255, 255); PINKC = (255, 150, 170)
RED = (240, 100, 100); BLUE = (80, 160, 240); GREEN = (100, 196, 110); ORANGE = (250, 160, 70); GOLD = (255, 206, 60)
SKY = (170, 220, 255); WOODC = (190, 130, 90); CHEESE = (255, 214, 100); CRUST = (220, 150, 80)
M = 0.0016          # metres per drawing unit (same drawing units as the 2D twin, y down)


def _circle(r, n=40):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _box(w, h):
    return [(-w, -h), (w, -h), (w, h), (-w, h)]


def _star(r, inner=0.52):
    pts = []
    for i in range(10):
        a = math.radians(-90 + 36 * i)
        k = r if i % 2 == 0 else r * inner
        pts.append((k * math.cos(a), k * math.sin(a)))
    return pts


TRI = [(0, -104), (112, 88), (-112, 88)]
SHAPES = {"circle": (_circle(100), RED), "square": (_box(92, 92), BLUE), "triangle": (TRI, GREEN),
          "rectangle": (_box(66, 112), ORANGE), "star": (_star(118), GOLD)}
FACE_Y = {"circle": 0, "square": 0, "triangle": 34, "rectangle": 0, "star": 6}


def build(ctx, spec):
    C, col, bpy = ctx["C"], ctx["coll"], ctx["bpy"]
    hx, hy = ctx["host_xy"]
    item = spec.get("item", "circle")
    pre = f"Prop_Shape_{item}_{spec.get('tag', 'a')}"
    P = {"_x": hx + spec.get("dx", 0.55), "_y": hy + spec.get("dy", -0.1), "_z": spec.get("z", 0.55)}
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

    def L(a, b, rgb, w, layer):
        return C.limb(name(), col, (a[0] * M, -0.012 * layer, -a[1] * M), (b[0] * M, -0.012 * layer, -b[1] * M),
                      w * M / 2, mat(rgb), parent=root)

    def E(x, y, rx, ry, rgb, layer, ol=False):
        return C.ellipsoid(name(), col, (rx * M, 0.008, ry * M), mat(rgb), (x * M, -0.012 * layer, -y * M),
                           outline=0.003 if ol else 0.0, parent=root)

    def poly(pts, rgb, layer=0, edge=9):
        """Flat prism facing the camera with an ink edge."""
        pts = list(pts)
        xz = [(x * M, -y * M) for x, y in pts]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(xz, xz[1:] + xz[:1]))
        if area < 0:
            xz.reverse()
        n = len(xz)
        front, back = -0.012 * layer - 0.012, -0.012 * layer + 0.012
        verts = [(x, front, z) for x, z in xz] + [(x, back, z) for x, z in xz]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        mesh = bpy.data.meshes.new(name())
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        mesh.materials.append(mat(rgb))
        ob = bpy.data.objects.new(mesh.name, mesh)
        col.objects.link(ob)
        ob.parent = root
        if edge:
            for a, b in zip(pts, pts[1:] + pts[:1]):
                L(a, b, INKC, edge, layer + 1)

    def face(y, layer):
        for sx in (-1, 1):
            P[f"eye{sx}"] = E(sx * 26, y - 10, 9, 12, INKC, layer)
            E(sx * 48, y + 14, 12, 8, PINKC, layer)
        smile = [(-20, y + 14), (-10, y + 24), (0, y + 27), (10, y + 24), (20, y + 14)]
        for a, b in zip(smile, smile[1:]):
            L(a, b, INKC, 7, layer)

    if item in SHAPES:
        pts, rgb = SHAPES[item]
        poly(pts, rgb)
        if spec.get("face", True):
            face(FACE_Y[item], 2)
        if spec.get("mark"):
            for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                P[f"mark{i}"] = C.ellipsoid(name(), col, (19 * M, 0.014, 19 * M), mat(WHITE), (mx * M, -0.04, -my * M),
                                            outline=0.004, parent=root)
    elif item == "clock":
        poly(_circle(100), RED)
        poly(_circle(80), WHITE, 1, 0)
        for i in range(12):
            a = math.radians(30 * i)
            E(66 * math.cos(a), 66 * math.sin(a), 5, 5, INKC, 3)
        L((0, 0), (0, -52), INKC, 11, 3)
        L((0, 0), (36, 16), INKC, 11, 3)
        E(0, 0, 11, 11, GOLD, 4)
    elif item == "window":
        poly(_box(94, 94), WHITE)
        poly(_box(76, 76), SKY, 1, 5)
        E(-36, -34, 24, 14, WHITE, 3)
        E(-18, -40, 18, 15, WHITE, 3)
        L((0, -76), (0, 76), WHITE, 14, 3)
        L((-76, 0), (76, 0), WHITE, 14, 3)
    elif item == "pizza":
        poly([(-100, -80), (100, -80), (0, 104)], CHEESE)
        L((-94, -86), (94, -86), CRUST, 34, 2)
        for x, y in ((-38, -38), (34, -34), (-2, 18), (2, 60)):
            E(x, y, 17 if y < 50 else 11, 17 if y < 50 else 11, RED, 2)
    elif item == "door":
        poly(_box(66, 112), WOODC)
        for y in (-54, 46):
            poly([(-42, y - 38), (42, y - 38), (42, y + 38), (-42, y + 38)], (214, 158, 112), 1, 5)
        E(46, 0, 11, 11, GOLD, 4, True)
    elif item == "sticker":
        poly(_star(122, 0.56), WHITE)
        poly(_star(88), GOLD, 1, 0)
        face(6, 3)
    return P


def animate(P, t, ctx, spec):
    def pop(start):
        k = max(0.0, min(1.0, (t - start) / 0.4))
        return max(0.001, k * (1 + 0.25 * math.sin(math.pi * k)))

    k = spec.get("size", 1.0) * pop(spec.get("at", 0.2))
    P["root"].scale = (k, k, k)
    P["root"].location = (P["_x"], P["_y"], P["_z"] + 0.012 * math.sin(t * 2.0 + P["_x"] * 5))
    P["root"].rotation_euler = (0, ctx["D"](3 * math.sin(t * 1.6 + P["_x"] * 3)), 0)
    if (t % 3.3) > 3.3 - 0.13:
        shut = 0.15
    else:
        shut = 1.0
    for sx in (-1, 1):
        if f"eye{sx}" in P:
            P[f"eye{sx}"].scale = (1, 1, shut)
    i = 0
    while f"mark{i}" in P:
        m = pop(spec.get("mark_at", 1.5) + i * spec.get("step", 0.8))
        P[f"mark{i}"].scale = (m, m, m)
        i += 1
