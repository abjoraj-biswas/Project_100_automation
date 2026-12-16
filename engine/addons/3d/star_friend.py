"""Nim, a little fallen star friend (3D stage prop "star_friend"). Spec: {"name": "star_friend", "dx": 0.52, "dy": -0.14, "z": 0.22, "keys": [[0, 0.3]], "move": "rest", "eyes": "awake", "size": 1.0}
A round-pointed golden star with a friendly face (~0.34 m) at host + (dx, dy) m, centre height z m. keys: [[time_s, glow], ...] glow 0 = pale, 1 = bright gold with soft light dots. move: rest | float | fall (drifts down from above, lands at z by "land" s, default 5) | rise (floats slowly up and to the side). eyes: awake | sleepy | happy. "wrap": [[time_s, k], ...] k 1 = tucked in a little blue blanket up to the chin, 0 = no blanket. "path": true = a soft trail of light dots going up from the star."""
import math

KIND = "prop"
NO_SHADOW = True

DIM = (214, 200, 160)
BRIGHT = (255, 222, 96)


def _lin(c):
    return tuple((v / 255.0) ** 2.2 for v in c) + (1.0,)


def _at(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            return a + (b - a) * k * k * (3 - 2 * k)
    return keys[-1][1]


def _ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def build(ctx, spec):
    C, S, col = ctx["C"], ctx["S"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0, z0 = hx + spec.get("dx", 0.52), hy + spec.get("dy", -0.14), spec.get("z", 0.22)
    body = C.mat("Prop_NimBody", DIM, 0.7, 0.05, emit=0.2)
    ink = C.mat("Prop_NimInk", (60, 45, 70), 0.4, 0.2)
    white = C.mat("Prop_NimShine", (255, 255, 255), 0.4, 0.2, emit=0.8)
    pink = C.mat("Prop_NimCheek", (255, 150, 160), 0.7, 0.05, emit=0.15)
    halo = C.mat("Prop_NimHalo", (255, 234, 150), 0.6, 0.0, emit=1.2)
    quilt = C.mat("Prop_NimQuilt", (150, 180, 240), 0.8, 0.05)
    trim = C.mat("Prop_NimQuiltTrim", (255, 240, 200), 0.8, 0.05)
    P = {"_x0": x0, "_y0": y0, "_z0": z0, "_body": body}
    root = P["root"] = C.empty("Prop_NimRoot", col, (x0, y0, z0))

    # a puffy five-point star in the XZ plane (faces the camera)
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        r = 0.19 if i % 2 == 0 else 0.115
        pts.append((r * math.cos(a), r * math.sin(a)))
    n = len(pts)
    verts = [(x, -0.04, z) for x, z in pts] + [(x, 0.04, z) for x, z in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    mesh = ctx["bpy"].data.meshes.new("Prop_NimStarMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(body)
    star = P["star"] = ctx["bpy"].data.objects.new("Prop_NimStar", mesh)
    col.objects.link(star)
    star.parent = root
    for i in range(10):
        (ax, az), (bx, bz) = pts[i], pts[(i + 1) % 10]
        edge = S.tube(f"Prop_NimEdge{i}", col, [(ax, -0.038, az), (bx, -0.038, bz)], [0.008, 0.008], ink)
        edge.parent = root
        P[f"edge{i}"] = edge

    for s in (-1, 1):
        P[f"eye{s}"] = C.ellipsoid(f"Prop_NimEye{s}", col, (0.015, 0.008, 0.021), ink, (s * 0.04, -0.047, 0.015), parent=root)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_NimEyeShine{s}", col, (0.005, 0.003, 0.006), white, (s * 0.04 + 0.005, -0.056, 0.024), parent=root)
        arc = [(s * 0.04 - 0.02, -0.049, 0.008), (s * 0.04, -0.051, 0.028), (s * 0.04 + 0.02, -0.049, 0.008)]
        P[f"happy{s}"] = S.tube(f"Prop_NimHappyEye{s}", col, arc, [0.005, 0.006, 0.005], ink)
        P[f"happy{s}"].parent = root
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_NimCheek{s}", col, (0.019, 0.005, 0.012), pink, (s * 0.07, -0.043, -0.02), parent=root)
    P["smile"] = S.tube("Prop_NimSmile", col, [(-0.022, -0.047, -0.025), (0, -0.049, -0.042), (0.022, -0.047, -0.025)], [0.005, 0.006, 0.005], ink)
    P["smile"].parent = root
    P["oh"] = C.ellipsoid("Prop_NimOh", col, (0.011, 0.008, 0.013), ink, (0, -0.045, -0.035), parent=root)

    wrap = P["wrap"] = C.empty("Prop_NimWrap", col, (0, 0, 0), parent=root)
    P["quilt"] = C.ellipsoid("Prop_NimQuiltBody", col, (0.2, 0.095, 0.11), quilt, (0, -0.01, -0.16), seg=28, rings=14, outline=0.005, parent=wrap)
    P["hem"] = C.limb("Prop_NimQuiltHem", col, (-0.14, -0.09, -0.07), (0.14, -0.09, -0.07), 0.018, trim, outline=0.003, parent=wrap)
    for i, (qx, qz) in enumerate(((-0.1, -0.15), (0.0, -0.19), (0.1, -0.14))):
        P[f"dot{i}"] = C.ellipsoid(f"Prop_NimQuiltDot{i}", col, (0.017, 0.008, 0.017), trim, (qx, -0.1, qz), parent=wrap)

    for i in range(10):
        P[f"halo{i}"] = C.ellipsoid(f"Prop_NimHaloDot{i}", col, (0.016, 0.01, 0.016), halo, (0, 0.03, 0), parent=root)
    if spec.get("path"):
        for i in range(14):
            P[f"path{i}"] = C.ellipsoid(f"Prop_NimPathDot{i}", col, (0.018, 0.01, 0.018), halo, (x0, y0 + 0.08, z0))
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    g = _at(spec.get("keys", [[0, 0.3]]), t)
    size = spec.get("size", 1.0)
    move = spec.get("move", "rest")
    x, z = P["_x0"], P["_z0"]
    tilt = 4 * math.sin(t * 0.9)
    if move == "float":
        z += 0.025 * math.sin(t * 1.2)
    elif move == "fall":
        land = spec.get("land", 5.0)
        k = _ease(t / land)
        z += 1.0 * (1 - k)
        x += 0.07 * math.sin(t * 1.5) * (1 - k)
        tilt = 14 * math.sin(t * 1.5) * (1 - k)
    elif move == "rise":
        k = _ease((t - 0.8) / 8.0)
        z += 0.75 * k
        x += 0.05 * math.sin(t * 1.1) * k
    else:
        z += 0.006 * math.sin(t * 1.6)
    P["root"].location = (x, P["_y0"], z)
    P["root"].rotation_euler = (0, D(tilt), 0)
    P["root"].scale = (size, size, size)

    frame = int(round(t * ctx["fps"])) + 1
    mat = P["_body"]
    node = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if node is not None:
        colour = _lin(tuple(a + (b - a) * g for a, b in zip(DIM, BRIGHT)))
        for name, value in (("Base Color", colour), ("Emission Color", colour), ("Emission Strength", 0.12 + 0.6 * g)):
            sock = node.inputs.get(name)
            if sock is not None and not sock.is_linked:
                sock.default_value = value
                sock.keyframe_insert("default_value", frame=frame)

    eyes = spec.get("eyes", "awake")
    happy = eyes == "happy"
    blink = (t % 3.6) > 3.6 - 0.16
    for s in (-1, 1):
        lid = 0.15 if blink else (0.45 if eyes == "sleepy" else 1.0)
        P[f"eye{s}"].scale = (0, 0, 0) if happy else (1, 1, lid)
        P[f"shine{s}"].scale = (0, 0, 0) if happy or lid < 1 else (1, 1, 1)
        P[f"happy{s}"].scale = (1, 1, 1) if happy else (0, 0, 0)
    P["smile"].scale = (0, 0, 0) if eyes == "sleepy" else (1, 1, 1)
    P["oh"].scale = (1, 1, 1) if eyes == "sleepy" else (0, 0, 0)

    w = _at(spec.get("wrap", [[0, 0.0]]), t)
    P["wrap"].location = (0, 0, -0.1 * (1 - w))
    k = min(1.0, w * 2.5)
    P["wrap"].scale = (k, k, k)

    for i in range(10):
        a = 2 * math.pi * i / 10 + t * 0.12
        r = 0.245 + 0.012 * math.sin(t * 1.4 + i)
        h = max(0.0, g - 0.35) / 0.65 * (1.0 + 0.15 * math.sin(t * 1.3 + i * 1.7))
        P[f"halo{i}"].location = (r * math.cos(a), 0.03, r * math.sin(a))
        P[f"halo{i}"].scale = (h, h, h)
    if "path0" in P:
        for i in range(14):
            u = (i / 14.0 + t * 0.04) % 1.0
            show = _ease(t / 2.5 - i * 0.05) * (0.45 + 0.65 * math.sin(math.pi * u))
            P[f"path{i}"].location = (P["_x0"] + 0.09 * math.sin(u * 7.0) + 0.12 * u, P["_y0"] + 0.08, P["_z0"] + 0.2 + 0.85 * u)
            P[f"path{i}"].scale = (show, show, show)
