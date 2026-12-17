"""Float-or-sink water tub (3D stage prop "float_tub"). Spec: {"name": "float_tub", "dx": 0.62, "dy": -0.15,
"items": [["duck", 0.0, 1.5]], "words": [["float", 0.0, 3.0]]}
A big see-in water tub on the floor at host + (dx, dy) m, ~0.7 m wide. items: [item, x_m, drop_s]; item: duck | apple |
leaf (these float) | rock | spoon (these sink); drop_s = when it falls in, null = it waits above the water.
words: [word, x_m, at_s]; word: float (up arrow) | sink (down arrow) | ask (question mark), a card above the tub."""
import math

KIND = "prop"
NO_SHADOW = False

FLOATS = ("duck", "apple", "leaf")
TOP = 0.44       # tub rim height
WATER = 0.31     # water line
HIGH = 0.58      # where items wait before they drop
WORDS = {"float": ("FLOAT", (30, 120, 220), 1), "sink": ("SINK", (150, 80, 200), -1), "ask": ("?", (240, 130, 40), 0)}


def _item(ctx, P, kind, name):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    root = C.empty(name, col, (0, 0, 0))

    def m(tag, rgb):
        return C.mat(f"{name}_{tag}", rgb, 0.55, 0.2)

    def ell(tag, r, mat, loc, rot=(0, 0, 0), ol=0.004):
        C.ellipsoid(f"{name}_{tag}", col, r, mat, loc, rot, outline=ol, parent=root)

    ink = m("ink", (40, 30, 50))
    if kind == "duck":
        y, o = m("y", (255, 214, 60)), m("o", (255, 140, 40))
        ell("body", (0.095, 0.06, 0.062), y, (0.012, 0, 0))
        ell("head", (0.052, 0.048, 0.052), y, (-0.045, -0.012, 0.075))
        ell("beak", (0.034, 0.022, 0.013), o, (-0.095, -0.025, 0.066))
        ell("eye", (0.008, 0.006, 0.011), ink, (-0.055, -0.058, 0.09), ol=0)
    elif kind == "apple":
        red, stem, green = m("r", (232, 62, 62)), m("s", (130, 90, 55)), m("g", (100, 190, 80))
        ell("body", (0.082, 0.065, 0.078), red, (0, 0, 0))
        C.limb(f"{name}_stem", col, (0, 0, 0.07), (0.012, 0, 0.125), 0.01, stem, outline=0.003, parent=root)
        ell("leaf", (0.052, 0.012, 0.027), green, (0.056, 0, 0.108), (0, D(-20), 0))
    elif kind == "leaf":
        green, vein = m("g", (96, 190, 76)), m("v", (210, 240, 150))
        ell("body", (0.115, 0.03, 0.05), green, (0, 0, 0), (0, D(-8), 0))
        C.limb(f"{name}_vein", col, (-0.1, -0.033, -0.012), (0.07, -0.033, 0.012), 0.005, vein, parent=root)
        # pointed tip and a stalk, so it reads as a leaf and not a green disc
        C.cylinder(f"{name}_tip", col, 0.032, 0.07, green, (0.128, 0, 0.018), (0, D(82), 0), r2=0.001, parent=root)
        C.limb(f"{name}_stalk", col, (-0.1, 0, -0.014), (-0.17, 0, -0.04), 0.009, green, outline=0.003, parent=root)
    elif kind == "rock":
        grey, light = m("g", (140, 138, 150)), m("l", (176, 174, 186))
        ell("body", (0.088, 0.062, 0.06), grey, (0, 0, 0))
        ell("bump", (0.045, 0.04, 0.036), grey, (0.045, 0, 0.032))
        ell("spot", (0.018, 0.008, 0.012), light, (-0.03, -0.062, 0.015), ol=0)
    else:  # spoon
        metal = C.mat(f"{name}_metal", (188, 200, 214), 0.3, 0.6, 0.35)
        ell("bowl", (0.045, 0.022, 0.058), metal, (-0.06, 0, 0.032), (0, D(-55), 0))
        C.limb(f"{name}_handle", col, (-0.025, 0, 0.012), (0.12, 0, -0.045), 0.014, metal, outline=0.004, parent=root)
    P[name] = root
    return root


def _word(ctx, P, word, name):
    C, D, col, bpy = ctx["C"], ctx["D"], ctx["coll"], ctx["bpy"]
    text, rgb, arrow = WORDS[word]
    root = P[name] = C.empty(name, col, (0, 0, 0))
    white = C.mat(f"{name}_card", (255, 255, 255), 0.7, 0.05, 0.0, 0.15)
    ink = C.mat(f"{name}_ink", rgb, 0.6, 0.1, 0.0, 0.1)
    w = 0.34 if arrow else 0.2
    C.box(f"{name}_bg", col, (w, 0.02, 0.17), white, (0, 0, 0), bevel=0.03, outline=0.005, parent=root)
    curve = bpy.data.curves.new(f"{name}_curve", "FONT")
    curve.body = text
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    curve.size = 0.085 if arrow else 0.13
    curve.offset = curve.size * 0.025
    curve.extrude = 0.004
    curve.materials.append(ink)
    obj = bpy.data.objects.new(f"{name}_text", curve)
    col.objects.link(obj)
    obj.parent = root
    obj.location = (-0.03 if arrow else 0.0, -0.02, 0)
    obj.rotation_euler = (D(90), 0, 0)
    if arrow:
        ax = 0.128
        C.box(f"{name}_shaft", col, (0.022, 0.012, 0.06), ink, (ax, -0.018, -0.018 * arrow), parent=root)
        C.cylinder(f"{name}_tip", col, 0.033, 0.052, ink, (ax, -0.018, 0.035 * arrow),
                   (0 if arrow > 0 else D(180), 0, 0), r2=0.001, parent=root)


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    master = C.empty("Prop_TubMaster", col, (hx + spec.get("dx", 0.62), hy + spec.get("dy", -0.15), 0))
    master.scale = (spec.get("size", 1.0),) * 3
    x0, y0 = 0.0, 0.0                                     # everything below is local to the master
    P = {"_x0": x0, "_y0": y0}
    water = C.mat("Prop_TubWater", (120, 200, 245), 0.5, 0.2, 0.0, 0.12)
    foam = C.mat("Prop_TubFoam", (240, 252, 255), 0.5, 0.2, 0.0, 0.3)
    rim = C.mat("Prop_TubRim", (255, 150, 130), 0.5, 0.2)
    # the water is a slab BEHIND the items, so everything in the tub stays visible
    P["water"] = C.box("Prop_TubBack", col, (0.7, 0.04, WATER - 0.03), water, (x0, y0 + 0.08, 0.03 + (WATER - 0.03) / 2),
                       outline=0.004)
    P["base"] = C.box("Prop_TubBase", col, (0.76, 0.22, 0.045), rim, (x0, y0 + 0.01, 0.022), bevel=0.015, outline=0.005)
    for s in (-1, 1):
        P[f"wall{s}"] = C.box(f"Prop_TubWall{s}", col, (0.036, 0.22, TOP), rim, (x0 + s * 0.368, y0 + 0.01, TOP / 2),
                              bevel=0.015, outline=0.005)
    # wavy water line in FRONT of the items: whatever is under it looks "in the water"
    for k in range(14):
        P[f"wave{k}"] = C.ellipsoid(f"Prop_TubWave{k}", col, (0.032, 0.008, 0.009), foam, (x0, y0 - 0.085, WATER))
    for i, (kind, _x, _d) in enumerate(spec.get("items", [])):
        _item(ctx, P, kind, f"Prop_TubItem{i}")
        for k in range(6):
            P[f"drop{i}_{k}"] = C.ellipsoid(f"Prop_TubDrop{i}_{k}", col, (0.013, 0.01, 0.018), water, (x0, y0, -1),
                                            outline=0.003)
    for i, (word, _x, _a) in enumerate(spec.get("words", [])):
        _word(ctx, P, word, f"Prop_TubWord{i}")
    for o in [v for k, v in P.items() if not k.startswith("_")]:
        o.parent = master
    return P


def animate(P, t, ctx, spec):
    x0, y0 = P["_x0"], P["_y0"]
    for k in range(14):
        P[f"wave{k}"].location = (x0 - 0.325 + k * 0.05, y0 - 0.085, WATER + 0.006 * math.sin(t * 2.2 + k * 1.1))
    for i, (kind, dx, drop) in enumerate(spec.get("items", [])):
        root = P[f"Prop_TubItem{i}"]
        x, z, roll, since = x0 + dx, HIGH + 0.012 * math.sin(t * 2.0 + i), 0.0, -1.0
        if drop is not None and t >= drop:
            u = t - drop
            if u < 0.45:                                       # falls to the water
                z = HIGH + (WATER - HIGH) * (u / 0.45) ** 2
            else:
                since = u - 0.45
                if kind in FLOATS:                             # bounces, then bobs on top
                    z = WATER + 0.018 - 0.09 * math.exp(-2.5 * since) * math.sin(since * 7.0) + 0.008 * math.sin(t * 2.2)
                    roll = 6 * math.sin(t * 1.7 + i)
                else:                                          # drifts slowly down to the bottom
                    k = min(1.0, since / 1.6)
                    k = k * k * (3 - 2 * k)
                    z = WATER + (0.115 - WATER) * k
                    x += 0.025 * math.sin(since * 5.0) * (1 - k)
                    roll = 14 * math.sin(since * 4.0) * (1 - k)
        root.location = (x, y0 - 0.02, z)
        root.rotation_euler = (0, ctx["D"](roll), 0)
        root.scale = (1.15, 1.15, 1.15)
        for k in range(6):                                     # little splash
            d = P[f"drop{i}_{k}"]
            if 0.0 <= since < 0.55:
                side = (k - 2.5) / 2.5
                d.location = (x0 + dx + side * (0.08 + 0.14 * since), y0 - 0.1,
                              WATER + (0.75 - 0.25 * abs(side)) * since - 1.3 * since * since)
                d.scale = (1, 1, 1)
            else:
                d.location = (x0 + dx, y0, 0.1)
                d.scale = (0, 0, 0)
    for i, (_word_name, dx, at) in enumerate(spec.get("words", [])):
        root = P[f"Prop_TubWord{i}"]
        k = max(0.0, min(1.0, (t - at) / 0.35))
        s = 1.3 * k * (1 + 0.5 * (1 - k))
        root.location = (x0 + dx, y0 - 0.04, 0.88 + 0.008 * math.sin(t * 2.0 + i))
        root.scale = (s, s, s)
