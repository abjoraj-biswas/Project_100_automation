"""Sock counting card (3D stage prop "sock_card"): a big blue number over matching pairs of socks (3 pairs per row).
Spec: {"name": "sock_card", "n": 6, "dx": 0.64, "dy": -0.1, "z": 0.62, "at": 0.3, "step": 0.5, "size": 1.0}
n = number of socks (even, 2..10); pairs pop in one by one from "at" every "step" s. "digit": false hides the number.
"ask": true shows a big "?" instead of the number (quiz). "mode": "line" shows 2 4 6 8 10 popping in (recap)."""
import math

KIND = "prop"
NO_SHADOW = True

PAIR_COLS = [(240, 90, 110), (255, 150, 50), (90, 185, 100), (150, 110, 220), (255, 120, 180)]
SOCK = [(-0.25, 0.5), (0.17, 0.5), (0.17, 0.0), (0.22, -0.1), (0.42, -0.17), (0.52, -0.3), (0.5, -0.43),
        (0.38, -0.5), (0.1, -0.5), (-0.12, -0.45), (-0.24, -0.33), (-0.27, -0.15), (-0.25, 0.05)]


def _text(ctx, name, text, size, mat, parent, loc):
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


def _sock(ctx, name, h, mat, M, parent, loc):
    """A flat sock in the X-Z plane, h metres tall, toe pointing right, with an ink outline and two stripes."""
    bpy, C, col = ctx["bpy"], ctx["C"], ctx["coll"]
    root = C.empty(name, col, loc, parent=parent)
    pts = [(x * h, z * h) for x, z in SOCK]
    n, d = len(pts), 0.024
    verts = [(x, -d / 2, z) for x, z in pts] + [(x, d / 2, z) for x, z in pts]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    me = bpy.data.meshes.new(name + "Mesh")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    body = bpy.data.objects.new(name + "Body", me)
    col.objects.link(body)
    body.parent = root
    for i in range(n):
        (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
        C.limb(f"{name}Edge{i}", col, (ax, -d / 2, az), (bx, -d / 2, bz), 0.0036, M["ink"], parent=root)
    for k, z in enumerate((0.34, 0.2)):
        C.box(f"{name}Stripe{k}", col, (0.39 * h, 0.006, 0.065 * h), M["white"], (-0.04 * h, -d / 2 - 0.002, z * h),
              parent=root)
    return root


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    M = {k: C.mat("Prop_SockMat" + k, v, 0.5, 0.2, emit=e) for k, v, e in (
        ("blue", (40, 140, 230), 0.1), ("panel", (255, 252, 244), 0.25), ("white", (255, 255, 255), 0.1), ("ink", (70, 55, 90), 0.0))}
    socks = [C.mat(f"Prop_SockCol{i}", c, 0.65, 0.1, emit=0.05) for i, c in enumerate(PAIR_COLS)]
    x0, y0 = hx + spec.get("dx", 0.64), hy + spec.get("dy", -0.1)
    P = {"_x0": x0, "_y0": y0, "_z0": float(spec.get("z", 0.62)), "_pops": [], "_k": float(spec.get("size", 1.0))}
    root = P["root"] = C.empty("Prop_SockRoot", col, (x0, y0, P["_z0"]))
    at, step = float(spec.get("at", 0.3)), float(spec.get("step", 0.5))
    P["panel"] = C.box("Prop_SockPanel", col, (0.82, 0.02, 0.76), M["panel"], (0, 0.05, 0.03), bevel=0.008, outline=0.005, parent=root)

    if spec.get("mode") == "line":
        spots = [(-0.2, 0.17), (0.0, 0.17), (0.2, 0.17), (-0.11, -0.1), (0.13, -0.1)]
        for i, (x, z) in enumerate(spots):
            mat = C.mat(f"Prop_SockNum{i}", PAIR_COLS[i], 0.5, 0.2, emit=0.1)
            P[f"d{i}"] = _text(ctx, f"Prop_SockDigit{i}", str(2 * (i + 1)), 0.22, mat, root, (x, 0, z))
            P["_pops"].append((f"d{i}", at + i * step))
        if at > 1.0:
            P["_pops"].append(("panel", at - 0.3))
        return P

    pairs = int(spec.get("n", 2)) // 2
    ask = spec.get("ask", False)
    show = ask or spec.get("digit", True)
    if show:
        P["digit"] = _text(ctx, "Prop_SockBig", "?" if ask else str(pairs * 2), 0.38, M["blue"], root, (0, 0, 0.23))
        P["_pops"].append(("digit", at))
    rows = [min(3, pairs)] + ([pairs - 3] if pairs > 3 else [])
    h = 0.14 if show else 0.19
    gap = 0.255 if show else 0.36
    i = 0
    for row, count in enumerate(rows):
        z = ((-0.07 if pairs > 3 else -0.13) if show else 0.03) - row * (h + 0.03)
        for j in range(count):
            key = f"pair{i}"
            P[key] = C.empty(f"Prop_SockPair{i}", col, ((j - (count - 1) / 2) * gap, 0, z), parent=root)
            for k, dx in enumerate((-0.4, 0.4)):
                _sock(ctx, f"Prop_Sock{i}_{k}", h, socks[i], M, P[key], (dx * h - 0.1 * h, -0.004 * k, 0))
            P["_pops"].append((key, at + i * step))
            i += 1
    if at > 1.0:    # late reveal: the board pops in just before its content, never sits empty
        P["_pops"].append(("panel", at - 0.3))
    return P


def animate(P, t, ctx, spec):
    P["root"].scale = (P["_k"],) * 3
    P["root"].location = (P["_x0"], P["_y0"], P["_z0"] + 0.012 * math.sin(t * 1.7))
    for key, at in P["_pops"]:
        u = max(0.0, min(1.0, (t - at) / 0.35))
        s = max(0.001, u * u * (3 - 2 * u) + 0.15 * math.sin(math.pi * u))
        P[key].scale = (s, s, s)
