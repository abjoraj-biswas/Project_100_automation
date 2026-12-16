"""Rainbow counting card (3D stage prop "rainbow_card"): a white card with a rainbow of "n" stripes (1 = red on top).
Spec: {"name": "rainbow_card", "n": 3, "new": true, "word": "YELLOW", "item": "sun", "digit": true, "dx": 0.69, "dy": -0.1, "z": 0.65, "size": 1.25}
new: stripe n sweeps in. word: colour name in the colour of stripe "color" (default n). item: apple | orange | sun |
leaf | balloon | grapes. digit: big number "color" under the rainbow. "mark": 3 = an arrow under stripe 3 (quiz).
"pulse_ats": [s, ...] = stripe k grows briefly at the k-th time (recap). "at": when things appear, "size": 1.0."""
import math

KIND = "prop"
NO_SHADOW = True

STRIPES = [(235, 50, 60), (255, 135, 20), (255, 215, 20), (60, 175, 75), (40, 125, 235), (145, 80, 200)]
R, TH, BASE = 0.3, 0.036, -0.1
SEG = 14


def _mesh(ctx, name, pts, depth, mat, parent, loc=(0, 0, 0)):
    """A flat convex shape in the X-Z plane (facing the camera) from (x, z) points."""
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


def _arc(ctx, name, r0, r1, a0, a1, steps, mat, parent):
    """One piece of a stripe between angles a0 and a1 (radians), built from quads."""
    bpy = ctx["bpy"]
    verts, faces = [], []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        for r in (r0, r1):
            verts.append((r * math.cos(a), -0.006, r * math.sin(a)))
    for i in range(steps):
        k = i * 2
        faces.append([k, k + 1, k + 3, k + 2])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ctx["coll"].objects.link(ob)
    ob.parent = parent
    return ob


def _text(ctx, name, text, size, mat, parent, loc, offset=0.0):
    bpy = ctx["bpy"]
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = size * 0.05
    cu.offset = offset
    ob = bpy.data.objects.new(name, cu)
    ctx["coll"].objects.link(ob)
    cu.materials.append(mat)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = (ctx["D"](90), 0, 0)
    return ob


def _label(ctx, P, key, text, size, mat, ink, parent):
    """Coloured text with a dark rim so that yellow reads on white."""
    P[key + "rim"] = _text(ctx, f"Prop_Rb{key}Rim", text, size, ink, parent, (0, 0.004, 0), size * 0.035)
    P[key + "txt"] = _text(ctx, f"Prop_Rb{key}Txt", text, size, mat, parent, (0, -0.008, 0), size * 0.008)


def _item(ctx, P, kind, parent, M):
    C, col = ctx["C"], ctx["coll"]
    if kind == "apple":
        P["ia"] = C.ellipsoid("Prop_RbApple", col, (0.066, 0.045, 0.062), M[0], (0, 0, 0), outline=0.004, parent=parent)
        P["is"] = C.cylinder("Prop_RbStalk", col, 0.007, 0.035, M["brown"], (0, 0, 0.07), parent=parent)
        P["il"] = C.ellipsoid("Prop_RbALeaf", col, (0.028, 0.008, 0.013), M[3], (0.028, 0, 0.077), parent=parent)
    elif kind == "orange":
        P["ia"] = C.ellipsoid("Prop_RbOrange", col, (0.066, 0.05, 0.066), M[1], (0, 0, 0), outline=0.004, parent=parent)
        P["il"] = C.ellipsoid("Prop_RbOLeaf", col, (0.028, 0.008, 0.013), M[3], (0.022, -0.02, 0.07), parent=parent)
    elif kind == "sun":
        P["ia"] = C.ellipsoid("Prop_RbSun", col, (0.048, 0.03, 0.048), M[2], (0, 0, 0), outline=0.004, parent=parent)
        for j in range(8):
            a = 2 * math.pi * j / 8
            c, s = math.cos(a), math.sin(a)
            P[f"ir{j}"] = C.limb(f"Prop_RbRay{j}", col, (0.062 * c, 0, 0.062 * s), (0.084 * c, 0, 0.084 * s), 0.008,
                                 M[2], outline=0.003, parent=parent)
    elif kind == "leaf":
        pts = [(0.1 * math.cos(a), 0.052 * math.sin(a) * (1 - 0.25 * math.cos(a) ** 2))
               for a in (2 * math.pi * i / 24 for i in range(24))]
        P["ia"] = _mesh(ctx, "Prop_RbLeaf", pts, 0.022, M[3], parent)
        P["iv"] = C.limb("Prop_RbVein", col, (-0.125, -0.016, 0), (0.06, -0.016, 0), 0.005, M["brown"], parent=parent)
    elif kind == "balloon":
        P["ia"] = C.ellipsoid("Prop_RbBalloon", col, (0.055, 0.045, 0.068), M[4], (0, 0, 0.012), outline=0.004, parent=parent)
        P["ik"] = C.cylinder("Prop_RbKnot", col, 0.012, 0.018, M[4], (0, 0, -0.064), r2=0.004, parent=parent)
        P["it"] = C.limb("Prop_RbString", col, (0, 0, -0.07), (0.015, 0, -0.105), 0.003, M["ink"], parent=parent)
    elif kind == "grapes":
        for j, (gx, gz) in enumerate(((-0.05, 0.035), (0, 0.035), (0.05, 0.035), (-0.025, -0.008), (0.025, -0.008),
                                      (0, -0.05))):
            P[f"ig{j}"] = C.ellipsoid(f"Prop_RbGrape{j}", col, (0.029, 0.028, 0.029), M[5], (gx, 0, gz),
                                      outline=0.004, parent=parent)
        P["is"] = C.cylinder("Prop_RbGStalk", col, 0.007, 0.035, M["brown"], (0, 0, 0.075), parent=parent)


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    M = {i: C.mat(f"Prop_RbStripe{i}", c, 0.6, 0.1, emit=0.12) for i, c in enumerate(STRIPES)}
    M["white"] = C.mat("Prop_RbWhite", (252, 252, 255), 0.7, 0.05, emit=0.12)
    M["ink"] = C.mat("Prop_RbInk", (60, 45, 80), 0.6, 0.0)
    M["brown"] = C.mat("Prop_RbBrown", (140, 95, 65), 0.6, 0.0)
    x0, y0, z0 = hx + spec.get("dx", 0.69), hy + spec.get("dy", -0.1), float(spec.get("z", 0.65))
    P = {"_x0": x0, "_y0": y0, "_z0": z0, "_k": float(spec.get("size", 1.25))}
    root = P["root"] = C.empty("Prop_RbRoot", col, (x0, y0, z0))
    P["card"] = C.box("Prop_RbCard", col, (0.68, 0.02, 0.76), M["white"], (0, 0.035, 0.0), bevel=0.008,
                      outline=0.005, parent=root)
    n = int(spec.get("n", 6))
    new = bool(spec.get("new", False))
    for k in range(n):
        r1 = R - k * TH
        r0 = r1 - TH
        piv = P[f"s{k}"] = C.empty(f"Prop_RbPivot{k}", col, (0, 0, BASE), parent=root)
        if new and k == n - 1:
            for j in range(SEG):    # sweeps in from left to right
                a0 = math.pi * (1 - j / SEG)
                a1 = math.pi * (1 - (j + 1) / SEG)
                P[f"g{j}"] = _arc(ctx, f"Prop_RbSeg{j}", r0, r1, a0, a1, 3, M[k], piv)
        else:
            P[f"a{k}"] = _arc(ctx, f"Prop_RbArc{k}", r0, r1, math.pi, 0.0, 48, M[k], piv)
    color = int(spec.get("color", n))
    if spec.get("word"):
        w = P["word"] = C.empty("Prop_RbWord", col, (0, 0, 0.29), parent=root)
        text = str(spec["word"])
        _label(ctx, P, "w", text, 0.13 if len(text) < 6 else 0.115, M[color - 1], M["ink"], w)
    digit, item = spec.get("digit", False), spec.get("item")
    if digit:
        d = P["num"] = C.empty("Prop_RbNum", col, (-0.15 if item else 0.0, 0, -0.24), parent=root)
        if color == 1:    # the font's "1" is a plain bar: draw one with a flag and a foot
            for key, shape in (("flag", [(-0.062, 0.035), (-0.02, 0.08), (-0.02, 0.035), (-0.048, 0.01)]),
                               ("stem", [(-0.02, -0.08), (0.022, -0.08), (0.022, 0.08), (-0.02, 0.08)]),
                               ("foot", [(-0.055, -0.08), (0.057, -0.08), (0.057, -0.05), (-0.055, -0.05)])):
                _mesh(ctx, "Prop_RbOne" + key, shape, 0.03, M[0], d)
        else:
            _label(ctx, P, "d", str(color), 0.22, M[color - 1], M["ink"], d)
    if item:
        it = P["item"] = C.empty("Prop_RbItem", col, (0.12 if digit else 0.0, 0, -0.24), parent=root)
        _item(ctx, P, item, it, M)
    mark = int(spec.get("mark", 0))
    if mark:
        mx = -(R - (mark - 0.5) * TH)
        a = P["arrow"] = C.empty("Prop_RbArrow", col, (mx, -0.01, BASE - 0.012), parent=root)
        _mesh(ctx, "Prop_RbHead", [(-0.034, -0.045), (0.034, -0.045), (0.0, 0.0)], 0.016, M["ink"], a)
        _mesh(ctx, "Prop_RbShaft", [(-0.012, -0.095), (0.012, -0.095), (0.012, -0.045), (-0.012, -0.045)], 0.016,
              M["ink"], a)
    return P


def _pop(t, at):
    u = max(0.0, min(1.0, (t - at) / 0.4))
    return max(0.001, u * u * (3 - 2 * u) + 0.15 * math.sin(math.pi * u))


def animate(P, t, ctx, spec):
    P["root"].scale = (P["_k"],) * 3
    P["root"].location = (P["_x0"], P["_y0"], P["_z0"] + 0.008 * math.sin(t * 1.7))
    at = float(spec.get("at", 0.3))
    for j in range(SEG):
        if f"g{j}" in P:
            s = 1.0 if t >= at + j * 0.08 else 0.001
            P[f"g{j}"].scale = (s, s, s)
    for k, when in enumerate(spec.get("pulse_ats", [])):
        if f"s{k}" in P:
            u = max(0.0, min(1.0, (t - float(when)) / 0.7))
            lift = math.sin(math.pi * u)
            P[f"s{k}"].scale = (1 + 0.07 * lift,) * 3
            P[f"s{k}"].location = (0, -0.02 * lift, BASE)
    if "word" in P:
        s = _pop(t, float(spec.get("word_at", at + 0.5)))
        P["word"].scale = (s, s, s)
    if "num" in P:
        s = _pop(t, at)
        P["num"].scale = (s, s, s)
    if "item" in P:
        s = _pop(t, float(spec.get("item_at", at + 1.4)))
        P["item"].scale = (s, s, s)
    if "arrow" in P:
        loc = P["arrow"].location
        P["arrow"].location = (loc[0], loc[1], BASE - 0.015 + 0.012 * math.sin(t * 4.0))
