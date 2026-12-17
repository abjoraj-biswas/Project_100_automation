"""Bobbin, a little toy boat (3D stage prop "little_boat"). Spec: {"name": "little_boat", "dx": 0.55, "dy": -0.12,
"keys": [[0, 0.0]], "eyes": "awake", "size": 1.0} A red wooden boat with a sleepy face and a white star sail, floating
on a small patch of blue water on the floor. keys: [[time_s, rock], ...] rock 0 = still, 1 = slow gentle rocking.
eyes: awake | drowsy (slowly droop and open) | asleep. "tub": true = the boat floats in a low wooden paddling tub full of
water (hull dipped in, ripples around it), so it clearly reads as floating.
"""
import math

KIND = "prop"
NO_SHADOW = False
TUB_WATER = 0.13     # water surface of the pool


def build(ctx, spec):
    C, S, col, bpy = ctx["C"], ctx["S"], ctx["coll"], ctx["bpy"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.55), hy + spec.get("dy", -0.12)
    k = spec.get("size", 1.0)
    red = C.mat("Prop_BoatRed", (218, 48, 44), 0.6, 0.15)
    wood = C.mat("Prop_BoatWood", (222, 172, 120), 0.65, 0.1)
    sail = C.mat("Prop_BoatSail", (255, 250, 236), 0.7, 0.05)
    star = C.mat("Prop_BoatStar", (255, 214, 96), 0.5, 0.2, emit=0.2)
    sea = C.mat("Prop_BoatSea", (112, 168, 232), 0.45, 0.3)
    foam = C.mat("Prop_BoatFoam", (180, 216, 250), 0.5, 0.2)
    ink = C.mat("Prop_BoatInk", (40, 30, 50), 0.4, 0.3)
    white = C.mat("Prop_BoatShine", (255, 255, 255), 0.4, 0.2, emit=0.4)
    pink = C.mat("Prop_BoatCheek", (255, 176, 190), 0.7, 0.05)
    P = {"_x0": x0, "_y0": y0}
    base = P["base"] = C.empty("Prop_BoatBase", col, (x0, y0, 0))
    base.scale = (k, k, k)
    P["sea"] = C.ellipsoid("Prop_BoatSeaDisc", col, (0.31, 0.17, 0.022), sea, (0, 0, 0.018), outline=0.004,
                           parent=base, seg=32)
    rock = P["rock"] = C.empty("Prop_BoatRocker", col, (0, 0, 0.04), parent=base)
    # a real boat shape: wide flat top, narrower flat bottom, slanted bow and stern
    side = [(-0.235, 0.15), (0.235, 0.15), (0.14, 0.02), (-0.14, 0.02)]
    verts = [(x, y, z) for y in (-0.086, 0.086) for x, z in side]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    hull_mesh = bpy.data.meshes.new("Prop_BoatHullMesh")
    hull_mesh.from_pydata(verts, [], faces)
    hull_mesh.materials.append(red)
    hull = bpy.data.objects.new("Prop_BoatHull", hull_mesh)
    col.objects.link(hull)
    hull.parent = rock
    P["hull"] = hull
    for i in range(4):
        a, b = side[i], side[(i + 1) % 4]
        P[f"keel{i}"] = C.limb(f"Prop_BoatHullEdge{i}", col, (a[0], -0.087, a[1]), (b[0], -0.087, b[1]), 0.006, ink,
                               parent=rock)
    P["deck"] = C.box("Prop_BoatDeck", col, (0.49, 0.18, 0.03), wood, (0, 0, 0.158), bevel=0.012, outline=0.004,
                      parent=rock)
    P["mast"] = C.cylinder("Prop_BoatMast", col, 0.011, 0.28, wood, (-0.02, 0.01, 0.3), outline=0.003, parent=rock)
    pts = [(0.0, 0.0, 0.2), (0.17, 0.0, 0.2), (0.0, 0.0, 0.43)]
    mesh = bpy.data.meshes.new("Prop_BoatSailMesh")
    mesh.from_pydata(pts, [], [(0, 1, 2)])
    mesh.materials.append(sail)
    cloth = bpy.data.objects.new("Prop_BoatSailCloth", mesh)
    col.objects.link(cloth)
    cloth.parent = rock
    P["sail"] = cloth
    for i in range(3):
        P[f"edge{i}"] = C.limb(f"Prop_BoatSailEdge{i}", col, pts[i], pts[(i + 1) % 3], 0.005, ink, parent=rock)
    P["star"] = S.star("Prop_BoatSailStar", col, 0.032, 0.008, star, inner=0.5)
    P["star"].parent = rock
    P["star"].location = (0.05, -0.008, 0.265)
    for s in (-1, 1):
        ex = s * 0.055
        P[f"eye{s}"] = C.ellipsoid(f"Prop_BoatEye{s}", col, (0.017, 0.008, 0.022), ink, (ex, -0.092, 0.095), parent=rock)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_BoatEyeShine{s}", col, (0.005, 0.003, 0.006), white,
                                     (ex + 0.006, -0.101, 0.104), parent=rock)
        P[f"lid{s}"] = S.tube(f"Prop_BoatLid{s}", col, [(-0.022, 0, 0.006), (0, -0.003, -0.006), (0.022, 0, 0.006)],
                              [0.005, 0.005, 0.005], ink)
        P[f"lid{s}"].parent = rock
        P[f"lid{s}"].location = (ex, -0.097, 0.095)
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_BoatCheekBall{s}", col, (0.018, 0.006, 0.012), pink,
                                     (s * 0.1, -0.082, 0.064), parent=rock)
    P["smile"] = S.tube("Prop_BoatSmile", col, [(-0.022, 0, 0.008), (0, -0.003, -0.006), (0.022, 0, 0.008)],
                        [0.0045, 0.0045, 0.0045], ink)
    P["smile"].parent = rock
    P["smile"].location = (0, -0.096, 0.06)
    for i in range(5):
        P[f"wave{i}"] = C.ellipsoid(f"Prop_BoatWave{i}", col, (0.062, 0.03, 0.022), foam,
                                    (-0.22 + 0.11 * i, -0.135 + 0.012 * abs(i - 2), 0.028), outline=0.003,
                                    parent=base)
    if spec.get("tub"):
        for name in ["sea"] + [f"wave{i}" for i in range(5)]:
            P[name].hide_render = P[name].hide_viewport = True
            for child in P[name].children:
                child.hide_render = child.hide_viewport = True
        water = C.mat("Prop_BoatTubWater", (90, 180, 240), 0.5, 0.2, 0.0, 0.12)
        crest = C.mat("Prop_BoatTubFoam", (240, 252, 255), 0.5, 0.2, 0.0, 0.3)
        # a low wooden paddling tub: four walls a little higher than the water, so the water clearly sits INSIDE it
        wood = C.mat("Prop_BoatTubWood", (214, 160, 108), 0.7, 0.1)
        P["pool"] = C.box("Prop_BoatPool", col, (0.64, 0.32, TUB_WATER), water, (0, 0, TUB_WATER / 2), bevel=0.01,
                          parent=base)
        for i, (sx, sy, x, y) in enumerate(((0.70, 0.03, 0, -0.175), (0.70, 0.03, 0, 0.175), (0.03, 0.38, -0.335, 0),
                                            (0.03, 0.38, 0.335, 0))):
            hw = TUB_WATER - 0.06 if i == 0 else TUB_WATER + 0.045    # the front wall stays below the water line
            P[f"wall{i}"] = C.box(f"Prop_BoatTubWall{i}", col, (sx, sy, hw), wood,
                                  (x, y, hw / 2), bevel=0.008, outline=0.004, parent=base)
        for i in range(12):     # ripple rings hugging the hull at the water line
            a_ = 2 * math.pi * i / 12
            P[f"ripple{i}"] = C.ellipsoid(f"Prop_BoatTubRipple{i}", col, (0.03, 0.012, 0.008), crest,
                                          (0.2 * math.cos(a_), 0.075 * math.sin(a_), TUB_WATER), parent=base)
    return P


def _rock_at(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            u = (t - a) / max(1e-6, b - a)
            return va + (vb - va) * u * u * (3 - 2 * u)
    return keys[-1][1]


def animate(P, t, ctx, spec):
    D = ctx["D"]
    r = _rock_at(spec.get("keys", [[0, 0.0]]), t)
    w = 2 * math.pi * t / 3.6
    k = spec.get("size", 1.0)
    P["base"].scale = (k, k, k)
    P["rock"].rotation_euler = (0, D(11 * r * math.sin(w)), 0)
    z = 0.04
    if spec.get("tub"):
        z = TUB_WATER - 0.07 + 0.008 * math.sin(2 * math.pi * t / 2.4)    # sits IN the water, bobbing
        for i in range(12):
            a_ = 2 * math.pi * i / 12
            rr = 1.0 + 0.06 * math.sin(t * 2.2 + i * 1.1)
            P[f"ripple{i}"].location = (0.2 * rr * math.cos(a_), 0.075 * rr * math.sin(a_),
                                        TUB_WATER + 0.004 * math.sin(t * 2.2 + i * 1.1))
    P["rock"].location = (0.015 * r * math.sin(w), 0, z + 0.006 * r * math.sin(2 * w))
    for i in range(5):
        P[f"wave{i}"].location = (-0.22 + 0.11 * i + 0.02 * r * math.sin(w - i), -0.135 + 0.012 * abs(i - 2),
                                  0.028 + 0.012 * r * math.sin(w - i * 1.3))
    mode = spec.get("eyes", "awake")
    if mode == "asleep":
        o = 0.0
    elif mode == "drowsy":
        o = 0.55 + 0.4 * math.cos(2 * math.pi * t / 4.0)
    else:
        o = 0.12 if (t % 3.3) > 3.3 - 0.13 else 1.0
    shut = o < 0.2
    for s in (-1, 1):
        P[f"eye{s}"].scale = (0, 0, 0) if shut else (1, 1, o)
        P[f"shine{s}"].scale = (1, 1, 1) if o > 0.75 else (0, 0, 0)
        P[f"lid{s}"].scale = (1, 1, 1) if shut else (0, 0, 0)
