"""Counting card (3D stage prop "count_card"): a big blue number with that many things in rows of five under it.
Spec: {"name": "count_card", "n": 3, "thing": "apple", "dx": 0.62, "dy": -0.1, "z": 0.6, "at": 0.3, "step": 0.3, "tag": "a"}
thing: apple | balloon | flower | ball | heart | star | duck | cookie | block | fish. The things pop in one by one from
"at" every "step" s. A scene's "count": {"n": 7, "thing": "duck"} (engine/counting.py) places this card by code: exactly
n things in even rows under a big number, on a white card, sized and placed for the vertical frame.
"digit": false hides the number (quiz). "mode": "line" shows the numbers 1..10 in two rows instead (recap)."""
import math

KIND = "prop"
NO_SHADOW = True

COLS = [(240, 90, 100), (255, 150, 60), (90, 185, 100), (40, 140, 230), (160, 110, 220)]


def _digit(ctx, name, text, size, mat, parent, loc):
    bpy = ctx["bpy"]
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = size * 0.08
    cu.bevel_depth = size * 0.028
    cu.bevel_resolution = 3
    ob = bpy.data.objects.new(name, cu)
    ctx["coll"].objects.link(ob)
    cu.materials.append(mat)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = (ctx["D"](90), 0, 0)
    return ob


def _flat(ctx, name, pts, depth, mat, parent, loc):
    """A flat shape in the X-Z plane (facing the camera) from a list of (x, z) points."""
    bpy = ctx["bpy"]
    n = len(pts)
    verts = [(x, -depth / 2, z) for x, z in pts] + [(x, depth / 2, z) for x, z in pts]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ctx["coll"].objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def _star_pts(r):
    return [((r if i % 2 == 0 else r * 0.52) * math.sin(i * math.pi / 5),
             (r if i % 2 == 0 else r * 0.52) * math.cos(i * math.pi / 5)) for i in range(10)]


def _heart_pts(r):
    pts = []
    for i in range(32):
        a = 2 * math.pi * i / 32
        x = 16 * math.sin(a) ** 3
        z = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((x * r / 16, z * r / 16))
    return pts


def _thing(ctx, P, key, kind, parent, M):
    C, col = ctx["C"], ctx["coll"]
    nm = "Prop_Count" + key
    r = 0.055
    if kind in ("star", "heart"):
        shape = _star_pts if kind == "star" else _heart_pts
        rr = r * (1.2 if kind == "star" else 1.0)
        P[key + "edge"] = _flat(ctx, nm + "Edge", shape(rr * 1.14), 0.02, M["ink"], parent, (0, 0.006, 0))
        P[key + "face"] = _flat(ctx, nm + "Face", shape(rr), 0.03, M["yellow" if kind == "star" else "pink"],
                                parent, (0, -0.006, 0))
    elif kind == "apple":
        P[key + "a"] = C.ellipsoid(nm + "A", col, (r, r * 0.9, r * 0.92), M["red"], (0, 0, 0), outline=0.004, parent=parent)
        P[key + "s"] = C.cylinder(nm + "S", col, 0.007, 0.034, M["brown"], (0, 0, r), parent=parent)
        P[key + "l"] = C.ellipsoid(nm + "L", col, (0.024, 0.008, 0.012), M["green"], (0.022, 0, r + 0.012), parent=parent)
    elif kind == "balloon":
        P[key + "b"] = C.ellipsoid(nm + "B", col, (r * 0.9, r * 0.85, r * 1.1), M["blue"], (0, 0, 0.008),
                                   outline=0.004, parent=parent)
        P[key + "k"] = C.cylinder(nm + "K", col, 0.012, 0.018, M["blue"], (0, 0, -r * 1.05), r2=0.004, parent=parent)
        P[key + "t"] = C.limb(nm + "T", col, (0, 0, -r * 1.15), (0.01, 0, -r * 1.55), 0.003, M["ink"], parent=parent)
    elif kind == "flower":
        for j in range(5):
            a = 2 * math.pi * j / 5
            P[f"{key}p{j}"] = C.ellipsoid(f"{nm}P{j}", col, (0.029, 0.018, 0.029), M["pink"],
                                          (0.034 * math.sin(a), 0, 0.034 * math.cos(a)), outline=0.003, parent=parent)
        P[key + "c"] = C.ellipsoid(nm + "C", col, (0.025, 0.018, 0.025), M["yellow"], (0, -0.018, 0), parent=parent)
    elif kind == "duck":   # a little yellow duckling side-on: body, head, orange beak, eye
        P[key + "a"] = C.ellipsoid(nm + "A", col, (r * 1.05, r * 0.75, r * 0.72), M["yellow"], (0, 0, -r * 0.2), outline=0.004, parent=parent)
        P[key + "h"] = C.ellipsoid(nm + "H", col, (r * 0.55, r * 0.5, r * 0.55), M["yellow"], (r * 0.55, 0, r * 0.55), outline=0.004, parent=parent)
        P[key + "k"] = C.ellipsoid(nm + "K", col, (r * 0.32, r * 0.2, r * 0.14), M["orange"], (r * 1.12, -0.004, r * 0.48), parent=parent)
        P[key + "e"] = C.ellipsoid(nm + "E", col, (r * 0.1, r * 0.05, r * 0.12), M["ink"], (r * 0.68, -r * 0.45, r * 0.66), parent=parent)
        P[key + "w"] = C.ellipsoid(nm + "W", col, (r * 0.5, r * 0.2, r * 0.3), M["wing"], (-r * 0.1, -r * 0.6, -r * 0.12), parent=parent)
    elif kind == "cookie":   # a round cookie facing the camera with chocolate chips
        P[key + "a"] = C.cylinder(nm + "A", col, r, 0.025, M["brown"], (0, 0, 0), rot=(ctx["D"](90), 0, 0), seg=20, outline=0.004, parent=parent)
        for j, (cx, cz) in enumerate(((-0.02, 0.018), (0.022, 0.012), (0.0, -0.022), (-0.026, -0.012), (0.025, -0.022))):
            P[f"{key}c{j}"] = C.ellipsoid(f"{nm}C{j}", col, (0.008, 0.006, 0.008), M["ink"], (cx, -0.014, cz), parent=parent)
    elif kind == "block":   # a toy block (cube), colours in turn
        P[key + "a"] = C.box(nm + "A", col, (r * 1.7, r * 1.7, r * 1.7), M[("red", "blue", "green", "orange", "yellow")[int(key[-1]) % 5]],
                             (0, 0, 0), bevel=0.006, outline=0.004, parent=parent)
    elif kind == "fish":   # a little orange fish: body, tail fin, eye
        P[key + "a"] = C.ellipsoid(nm + "A", col, (r * 1.05, r * 0.45, r * 0.7), M["orange"], (0, 0, 0), outline=0.004, parent=parent)
        P[key + "t"] = _flat(ctx, nm + "T", [(-r * 0.85, 0), (-r * 1.5, r * 0.55), (-r * 1.5, -r * 0.55)], 0.02, M["orange"], parent, (0, 0, 0))
        P[key + "e"] = C.ellipsoid(nm + "E", col, (r * 0.12, r * 0.05, r * 0.12), M["ink"], (r * 0.5, -r * 0.42, r * 0.15), parent=parent)
    else:   # ball
        P[key + "a"] = C.ellipsoid(nm + "A", col, (r, r, r), M["orange"], (0, 0, 0), outline=0.004, parent=parent)
        P[key + "b"] = C.ellipsoid(nm + "B", col, (r * 1.02, r * 1.02, r * 0.28), M["white"], (0, 0, 0), parent=parent)


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    tag = str(spec.get("tag", "a"))
    M = {k: C.mat("Prop_CountMat" + k, v, 0.5, 0.2, emit=e) for k, v, e in (
        ("blue", (40, 140, 230), 0.1), ("red", (240, 80, 90), 0.05), ("green", (100, 190, 100), 0.0),
        ("brown", (140, 95, 65), 0.0), ("yellow", (255, 200, 40), 0.2), ("pink", (255, 105, 160), 0.1),
        ("orange", (255, 140, 50), 0.05), ("white", (255, 255, 255), 0.1), ("ink", (70, 55, 90), 0.0),
        ("wing", (245, 185, 30), 0.05))}
    x0, y0 = hx + spec.get("dx", 0.62), hy + spec.get("dy", -0.1)
    P = {"_x0": x0, "_y0": y0, "_z0": float(spec.get("z", 0.6)), "_pops": []}
    root = P["root"] = C.empty(f"Prop_Count{tag}Root", col, (x0, y0, P["_z0"]))
    at, step = float(spec.get("at", 0.3)), float(spec.get("step", 0.3))
    P["_k"] = float(spec.get("size", 1.0))

    if spec.get("mode") == "line":
        P["_x0"] -= 0.06    # keeps the "10" clear of the frame edge
        root.location = (P["_x0"], y0, P["_z0"])
        for i in range(10):
            mat = C.mat(f"Prop_CountLine{i % 5}", COLS[i % 5], 0.5, 0.2, emit=0.1)
            key = f"d{tag}{i}"
            P[key] = _digit(ctx, f"Prop_Count{key}", str(i + 1), 0.21, mat, root,
                            ((i % 5 - 2) * 0.19, 0, 0.14 - (i // 5) * 0.27))
            P["_pops"].append((key, at + i * step))
        return P

    n = int(spec.get("n", 1))
    show = spec.get("digit", True)
    if show:
        # every digit on its own; the font's "1" is a plain bar (reads as "I"), so a 1 gets a flag and a foot
        txt = str(n); gap = 0.3; P["digit"] = C.empty(f"Prop_Count{tag}Digit", col, (0, 0, 0.2), parent=root)
        one = [(-0.045, -0.15), (-0.045, 0.07), (-0.1, 0.035), (-0.125, 0.09), (-0.025, 0.17), (0.045, 0.17),
               (0.045, -0.15)]
        for j, ch in enumerate(txt):
            cx = (j - (len(txt) - 1) / 2) * gap
            if ch == "1":
                _flat(ctx, f"Prop_Count{tag}One{j}", one, 0.06, M["blue"], P["digit"], (cx + 0.02, 0, 0))
                _flat(ctx, f"Prop_Count{tag}Foot{j}", [(-0.1, -0.15), (0.1, -0.15), (0.1, -0.1), (-0.1, -0.1)], 0.06,
                      M["blue"], P["digit"], (cx + 0.02, 0, 0))
            else:
                _digit(ctx, f"Prop_Count{tag}D{j}", ch, 0.46, M["blue"], P["digit"], (cx, 0, 0))
        P["_pops"].append(("digit", at))
    per = int(spec.get("per_row", 5))
    rows = [min(per, n - s) for s in range(0, n, per)]
    i = 0
    for row, count in enumerate(rows):
        z = (-0.12 if show else 0.1) - row * 0.145
        for j in range(count):
            key = f"i{tag}{i}"
            P[key] = C.empty(f"Prop_Count{key}", col, ((j - (count - 1) / 2) * 0.14, 0, z), parent=root)
            _thing(ctx, P, key, spec.get("thing", "apple"), P[key], M)
            P["_pops"].append((key, at + i * step))
            i += 1
    if spec.get("card"):     # a real white card with a blue rim behind the number and the things
        w = max(rows[0] * 0.14 + 0.08, 0.42, 0.3 * len(str(n)) + 0.12 if show else 0.0)   # "10" stays on the card
        top, bot = (0.43 if show else 0.2), (-0.12 if show else 0.1) - (len(rows) - 1) * 0.145 - 0.11
        for key, grow, y, m in (("rim", 0.05, 0.095, M["blue"]), ("card", 0.0, 0.08, M["white"])):
            P[key] = C.box(f"Prop_Count{tag}{key}", col, (w + grow, 0.012, top - bot + grow), m,
                           (0, y, (top + bot) / 2), bevel=0.004, outline=0.004, parent=root)
    return P


def animate(P, t, ctx, spec):
    P["root"].scale = (P["_k"],) * 3
    P["root"].location = (P["_x0"], P["_y0"], P["_z0"] + 0.012 * math.sin(t * 1.7))
    for key, at in P["_pops"]:
        u = max(0.0, min(1.0, (t - at) / 0.35))
        s = max(0.001, u * u * (3 - 2 * u) + 0.15 * math.sin(math.pi * u))
        P[key].scale = (s, s, s)
