"""Big teaching items for letter lessons (3D stage prop "abc_item").
Spec: {"name": "abc_item", "item": "ball", "dx": -0.55, "dy": -0.1, "z": 0.5, "size": 1.0, "at": 0.3, "tag": "a"}
item: letter (big blue 3D letter, "char": "B") | ball (beach ball) | balloon | book (open picture book)
      | bus (yellow bus, rolls in from the left) | apple.
Floats at host + (dx, dy) m, centre height z m; pops in at "at" s; gentle float. "badge": true adds a small letter
("char") next to the item, placed automatically where the camera sees all of it (below, outer side, above or inner
side: on screen, clear of the item, the host and the caption band); "badge_dx", "badge_dz" (m from the item centre)
force a spot instead. "tag" makes names unique when one scene uses several abc_items. "glow": true = soft sparkle pulse."""
import math

KIND = "prop"
NO_SHADOW = True


def _mats(C):
    return {
        "blue": C.mat("Prop_AbcBlue", (40, 140, 230), 0.45, 0.3, emit=0.1),
        "red": C.mat("Prop_AbcRed", (240, 90, 100), 0.5, 0.2),
        "white": C.mat("Prop_AbcWhite", (255, 255, 255), 0.6, 0.1),
        "yellow": C.mat("Prop_AbcYellow", (255, 206, 70), 0.5, 0.2),
        "ink": C.mat("Prop_AbcInk", (70, 60, 90), 0.5, 0.2),
        "glass": C.mat("Prop_AbcGlass", (180, 225, 255), 0.3, 0.4, emit=0.15),
        "pink": C.mat("Prop_AbcPink", (255, 120, 160), 0.45, 0.3),
        "green": C.mat("Prop_AbcGreen", (110, 196, 110), 0.6, 0.1),
        "brown": C.mat("Prop_AbcBrown", (150, 104, 70), 0.6, 0.1),
        "cover": C.mat("Prop_AbcCover", (120, 170, 240), 0.6, 0.1),
        "grey": C.mat("Prop_AbcGrey", (90, 90, 110), 0.6, 0.1),
    }


def _letter(ctx, name, ch, size, mat, parent, loc):
    bpy = ctx["bpy"]
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = ch
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = size * 0.09
    cu.bevel_depth = size * 0.03
    cu.bevel_resolution = 3
    ob = bpy.data.objects.new(name, cu)
    ctx["coll"].objects.link(ob)
    cu.materials.append(mat)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = (ctx["D"](90), 0, 0)          # face the camera (-Y), letter upright
    return ob


def build(ctx, spec):
    C, col, D = ctx["C"], ctx["coll"], ctx["D"]
    hx, hy = ctx["host_xy"]
    item = spec.get("item", "ball")
    tag = str(spec.get("tag", item))
    k = float(spec.get("size", 1.0))
    z = float(spec.get("z", 0.5))
    M = _mats(C)
    n = f"Prop_Abc{tag}"
    x0, y0 = hx + spec.get("dx", -0.55), hy + spec.get("dy", -0.1)
    P = {"_x0": x0, "_y0": y0, "_z0": z}
    root = P["root"] = C.empty(n + "Root", col, (x0, y0, z))
    ch = spec.get("char", "B")

    if item == "letter":
        P["glyph"] = _letter(ctx, n + "Glyph", ch, 0.62 * k, M["blue"], root, (0, 0, 0))
    elif item == "ball":
        r = 0.2 * k
        spin = P["spin"] = C.empty(n + "Spin", col, (0, 0, 0), parent=root)
        P["ball"] = C.ellipsoid(n + "Ball", col, (r, r, r), M["red"], (0, 0, 0), seg=28, rings=14,
                                outline=0.005, parent=spin)
        P["band1"] = C.ellipsoid(n + "Band1", col, (r * 1.015, r * 1.015, r * 0.32), M["white"], (0, 0, 0),
                                 seg=28, rings=14, parent=spin)
        P["band2"] = C.ellipsoid(n + "Band2", col, (r * 0.3, r * 1.02, r * 1.02), M["yellow"], (0, 0, 0),
                                 seg=28, rings=14, parent=spin)
        P["band3"] = C.ellipsoid(n + "Band3", col, (r * 1.025, r * 0.3, r * 1.025), M["blue"], (0, 0, 0),
                                 seg=28, rings=14, parent=spin)
    elif item == "balloon":
        P["body"] = C.ellipsoid(n + "Body", col, (0.16 * k, 0.15 * k, 0.2 * k), M["pink"], (0, 0, 0),
                                seg=28, rings=14, outline=0.005, parent=root)
        P["shine"] = C.ellipsoid(n + "Shine", col, (0.03 * k, 0.012 * k, 0.05 * k), M["white"],
                                 (-0.06 * k, -0.14 * k, 0.07 * k), (0, D(-20), 0), parent=root)
        P["knot"] = C.cylinder(n + "Knot", col, 0.025 * k, 0.04 * k, M["pink"], (0, 0, -0.215 * k),
                               r2=0.008 * k, outline=0.003, parent=root)
        P["string"] = C.limb(n + "String", col, (0, 0, -0.235 * k), (0.03 * k, 0, -0.55 * k), 0.005,
                             M["ink"], parent=root)
    elif item == "book":
        P["cover"] = C.box(n + "Cover", col, (0.56 * k, 0.03 * k, 0.38 * k), M["cover"], (0, 0.03 * k, 0),
                           bevel=0.01, outline=0.005, parent=root)
        for s in (-1, 1):
            pg = P[f"page{s}"] = C.box(f"{n}Page{s}", col, (0.25 * k, 0.025 * k, 0.33 * k), M["white"],
                                       (s * 0.135 * k, -0.01 * k + 0.02 * k, 0.0), (0, 0, D(s * 12)),
                                       bevel=0.006, outline=0.003, parent=root)
            for j in range(4):
                P[f"line{s}{j}"] = C.box(f"{n}Line{s}{j}", col, (0.16 * k, 0.004, 0.014 * k), M["grey"],
                                         (s * 0.135 * k, -0.012 * k - 0.004 * abs(s), 0.08 * k - j * 0.055 * k),
                                         (0, 0, D(s * 12)), parent=root)
        P["heart"] = C.ellipsoid(n + "Spot", col, (0.035 * k, 0.01, 0.035 * k), M["red"],
                                 (0.135 * k, -0.026 * k, 0.12 * k), parent=root)
    elif item == "bus":
        body = P["body"] = C.box(n + "Body", col, (0.7 * k, 0.28 * k, 0.32 * k), M["yellow"], (0, 0, 0),
                                 bevel=0.05 * k, outline=0.005, parent=root)
        for j in range(4):
            P[f"win{j}"] = C.box(f"{n}Win{j}", col, (0.12 * k, 0.02, 0.1 * k), M["glass"],
                                 (-0.24 * k + j * 0.15 * k, -0.142 * k, 0.06 * k), bevel=0.015, outline=0.003,
                                 parent=root)
        P["stripe"] = C.box(n + "Stripe", col, (0.66 * k, 0.02, 0.03 * k), M["red"], (0, -0.142 * k, -0.04 * k),
                            parent=root)
        P["light"] = C.ellipsoid(n + "Light", col, (0.012, 0.03 * k, 0.03 * k), M["white"],
                                 (0.355 * k, -0.05 * k, -0.07 * k), parent=root)
        for j, wx in enumerate((-0.2 * k, 0.2 * k)):
            w = P[f"wheel{j}"] = C.cylinder(f"{n}Wheel{j}", col, 0.075 * k, 0.05 * k, M["ink"],
                                            (wx, -0.13 * k, -0.16 * k), (D(90), 0, 0), seg=20, outline=0.003,
                                            parent=root)
            P[f"hub{j}"] = C.cylinder(f"{n}Hub{j}", col, 0.03 * k, 0.02, M["white"], (0, 0, 0.03 * k),
                                      seg=12, parent=w)
        P["_wheels"] = 2
    else:   # apple
        r = 0.17 * k
        P["apple"] = C.ellipsoid(n + "Body", col, (r * 1.05, r, r * 0.95), M["red"], (0, 0, 0), seg=28, rings=14,
                                 outline=0.005, parent=root)
        P["shine"] = C.ellipsoid(n + "Shine", col, (0.025 * k, 0.01, 0.04 * k), M["white"],
                                 (-0.07 * k, -0.155 * k, 0.06 * k), parent=root)
        P["stem"] = C.cylinder(n + "Stem", col, 0.012 * k, 0.08 * k, M["brown"], (0, 0, r * 0.98),
                               outline=0.003, parent=root)
        P["leaf"] = C.ellipsoid(n + "Leaf", col, (0.06 * k, 0.015, 0.03 * k), M["green"],
                                (0.05 * k, 0, r + 0.03 * k), (0, D(-25), 0), outline=0.003, parent=root)

    if spec.get("badge"):
        P["badge"] = _letter(ctx, n + "Badge", ch, 0.26 * k, M["blue"], root, (spec.get("badge_dx", -0.34 * k), -0.02, spec.get("badge_dz", 0.36 * k)))
    return P


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def animate(P, t, ctx, spec):
    D = ctx["D"]
    item = spec.get("item", "ball")
    at = float(spec.get("at", 0.3))
    x, y, z = P["_x0"], P["_y0"], P["_z0"]
    u = _ease((t - at) / 0.6)
    pop = u * (1.0 + 0.12 * math.sin(math.pi * u))            # little overshoot when it appears
    if item == "bus":
        roll = 1.6 * (1 - _ease((t - at) / 1.8))                 # rolls in from the left
        P["root"].location = (x - roll, y, z + 0.01 * abs(math.sin(t * 9)) * (1 if roll > 0.01 else 0.3))
        P["root"].scale = (1, 1, 1)
        for j in range(2):
            P[f"wheel{j}"].rotation_euler = (D(90), D(math.degrees(roll / 0.075)), 0)
    else:
        P["root"].location = (x, y, z + 0.025 * math.sin(t * 1.6))
        s = max(0.001, pop)
        if spec.get("glow"):
            s *= 1.0 + 0.06 * math.sin(t * 3.0)
        P["root"].scale = (s, s, s)
        P["root"].rotation_euler = (0, 0, D(8 * math.sin(t * 0.9)))
    if item == "ball":
        P["spin"].rotation_euler = (0, D(25 * t), 0)
    if item == "balloon":
        P["root"].rotation_euler = (0, D(5 * math.sin(t * 1.3)), D(6 * math.sin(t * 0.9)))


# ---------------------------------------------------------------- badge placement (needs the keyed camera)
SAFE = (0.03, 0.19, 0.97, 0.97)     # screen box the badge must stay in (x0, y0, x1, y1; y up): above the caption band
GAP = 0.05                          # m between the item and the badge


def _points(objs, depsgraph):
    """World positions of the evaluated mesh vertices (tight, unlike bound_box corners of a turning object)."""
    pts = []
    for o in objs:
        oe = o.evaluated_get(depsgraph)
        try:
            me = oe.to_mesh()
        except RuntimeError:
            continue
        if me is None:
            continue
        mw = oe.matrix_world; vs = me.vertices; step = max(1, len(vs) // 400)
        pts += [mw @ vs[i].co for i in range(0, len(vs), step)]
        oe.to_mesh_clear()
    return pts


def _screen_box(sc, cam, objs, w2c, depsgraph):
    ps = [w2c(sc, cam, p) for p in _points(objs, depsgraph)]
    return (min(p.x for p in ps), min(p.y for p in ps), max(p.x for p in ps), max(p.y for p in ps)) if ps else None


def _world_box(objs, depsgraph, V):
    pts = _points(objs, depsgraph)
    return (min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts),
            max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))


def _overlap(a, b, pad=0.01):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def after_camera(P, ctx, spec):
    """Move the badge to the first spot the camera sees completely: on screen inside SAFE, not over the item, not over
    the host. Tries full size first, then a little smaller. Checked when the item has fully appeared and on the last
    frame (the camera may move)."""
    b = P.get("badge")
    if b is None or "badge_dx" in spec or "badge_dz" in spec:
        return
    bpy, V = ctx["bpy"], ctx["Vector"]
    from bpy_extras.object_utils import world_to_camera_view as w2c
    sc = bpy.context.scene; cam = sc.camera
    n, fps = ctx["n"], ctx["fps"]
    item = spec.get("item", "ball")
    shown = float(spec.get("at", 0.3)) + (1.9 if item == "bus" else 0.7)
    frames = sorted({min(n, max(1, int(shown * fps) + 1)), n})
    root = P["root"]
    body = [o for k, o in P.items() if not k.startswith("_") and k not in ("badge", "root")
            and isinstance(o, bpy.types.Object) and not (item == "balloon" and k in ("string", "knot"))]
    for f in range(1, n + 1):                      # the badge only rides on the root: drop its own keys
        b.keyframe_delete("location", frame=f); b.keyframe_delete("scale", frame=f)
    hx, hy = ctx["host_xy"]; hz = ctx["head_z"]
    host_pts = [V((hx + dx, hy, z)) for dx in (-0.3, 0.3) for z in (0.0, hz + 0.2)]

    def update(f):
        sc.frame_set(f); bpy.context.view_layer.update()
        return bpy.context.evaluated_depsgraph_get()

    b.scale = (1, 1, 1)
    dg = update(frames[-1])
    ib = _world_box(body, dg, V)                   # item extents (world) at the last frame
    r = root.matrix_world.translation.copy(); s = max(0.2, root.scale.x)
    lb = _world_box([b], dg, V)
    cx, cz, front = (ib[0] + ib[3]) / 2, (ib[2] + ib[5]) / 2, ib[1] - 0.02
    out = 1 if cx >= hx else -1                    # the side away from the host
    edge_out = ib[3] if out > 0 else ib[0]; edge_in = ib[0] if out > 0 else ib[3]
    names = ["below", "outer", "below-outer", "above", "inner"]
    order = [2, 1, 3, 4, 0] if item == "balloon" else [0, 1, 2, 3, 4]   # balloon: its string hangs straight down
    onscreen = None
    for k_size in (1.0, 0.8, 0.65, 0.5):
        hw, hh = k_size * (lb[3] - lb[0]) / 2, k_size * (lb[5] - lb[2]) / 2
        cands = [(cx, ib[2] - GAP - hh),
                 (edge_out + out * (GAP + hw), cz),
                 (edge_out + out * (GAP * 0.5 + hw), ib[2] - GAP * 0.5 - hh),
                 (cx, ib[5] + GAP + hh),
                 (edge_in - out * (GAP + hw), cz)]
        b.scale = (k_size / s,) * 3
        for k in order:
            wx, wz = cands[k]
            b.location = ((wx - r.x) / s, (front - r.y) / s, (wz - r.z) / s)
            ok = True
            for f in frames:
                dg = update(f)
                bb = _screen_box(sc, cam, [b], w2c, dg)
                itb = _screen_box(sc, cam, body, w2c, dg)
                hp = [w2c(sc, cam, p) for p in host_pts]
                host = (min(p.x for p in hp), min(p.y for p in hp), max(p.x for p in hp), max(p.y for p in hp))
                inside = SAFE[0] <= bb[0] and bb[2] <= SAFE[2] and SAFE[1] <= bb[1] and bb[3] <= SAFE[3]
                if inside and onscreen is None and k_size == 0.65 and f == frames[-1]:
                    onscreen = (k, tuple(b.location))
                if not inside or _overlap(bb, itb) or _overlap(bb, host, 0.0):
                    ok = False; break
            if ok:
                print(f"ABC_BADGE {spec.get('tag', item)}: {names[k]} at size {k_size}", flush=True)
                for f in range(1, n + 1):
                    b.keyframe_insert("location", frame=f); b.keyframe_insert("scale", frame=f)
                return
    b.scale = (0.65 / s,) * 3                       # nothing is clear of everything: small, but on screen
    if onscreen:
        b.location = onscreen[1]; how = names[onscreen[0]]
    else:
        hh = 0.65 * (lb[5] - lb[2]) / 2
        b.location = ((cx - r.x) / s, (front - r.y) / s, (ib[2] - GAP - hh - r.z) / s); how = "below"
    print(f"ABC_BADGE {spec.get('tag', item)}: no clear spot, {how} at size 0.65", flush=True)
    for f in range(1, n + 1):
        b.keyframe_insert("location", frame=f); b.keyframe_insert("scale", frame=f)
