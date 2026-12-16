"""Warm clothes for Bibi (3D stage prop "outfit"). 2D twin: engine/addons/2d/outfit.py.

Spec: {"name": "outfit", "wear": [...], "put": "hat", "wait": [...]}   items: scarf | hat | boots | mittens
  wear: already on the host (follows head / paws). put: floats from the floor onto the host (1.2 - 2.8 s).
  wait: laid out on the floor beside the host. Fitted to Bibi's shape.
"""
import math

KIND = "prop"
NO_SHADOW = False
WAIT_X = {"scarf": 0.45, "hat": 0.68, "boots": 0.92, "mittens": 1.14}
WAIT_Z = {"scarf": 0.04, "hat": 0.03, "boots": 0.055, "mittens": 0.07}


def build(ctx, spec):
    import bpy
    C, S, D, col, V = ctx["C"], ctx["S"], ctx["D"], ctx["coll"], ctx["Vector"]
    hx, hy = ctx["host_xy"]
    red = C.mat("Prop_OutfitRed", (236, 84, 98), 0.7, 0.1); grn = C.mat("Prop_OutfitGreen", (86, 188, 150), 0.7, 0.1)
    yel = C.mat("Prop_OutfitYellow", (255, 198, 62), 0.45, 0.3); wht = C.mat("Prop_OutfitWhite", (255, 250, 240), 0.8, 0.05)
    P = {"_move": []}
    count = [0]

    def nm(kind):
        count[0] += 1
        return f"Prop_Outfit{kind}{count[0]:02}"

    def make(item, root, side):
        if item == "scarf":
            pts = [(0.155 * math.cos(a), 0.142 * math.sin(a), 0.0) for a in (i / 20 * 2 * math.pi for i in range(21))]
            S.tube(nm("Scarf"), col, pts, [0.036] * len(pts), red).parent = root
            C.limb(nm("ScarfTail"), col, (0.06, -0.15, 0.0), (0.095, -0.192, -0.14), 0.034, red, outline=0.004, parent=root)
            C.limb(nm("ScarfEnd"), col, (0.093, -0.19, -0.125), (0.099, -0.197, -0.15), 0.037, wht, outline=0.003, parent=root)
        elif item == "hat":
            C.ellipsoid(nm("Dome"), col, (0.1, 0.095, 0.085), grn, (0, 0, 0.03), outline=0.004, parent=root)
            C.cylinder(nm("Brim"), col, 0.112, 0.042, wht, (0, 0, 0.012), seg=24, outline=0.004, parent=root)
            C.ellipsoid(nm("Pom"), col, (0.04, 0.04, 0.04), wht, (0, 0, 0.13), outline=0.004, parent=root)
        elif item == "boots":
            C.ellipsoid(nm("Boot"), col, (0.098, 0.122, 0.062), yel, (0, -0.008, 0.0), outline=0.004, parent=root)
            C.cylinder(nm("Shaft"), col, 0.07, 0.1, yel, (0, -0.015, 0.06), seg=20, outline=0.004, parent=root)
            C.cylinder(nm("Cuff"), col, 0.078, 0.028, wht, (0, -0.015, 0.115), seg=20, outline=0.003, parent=root)
        else:
            C.ellipsoid(nm("Mitten"), col, (0.068, 0.064, 0.07), red, (0, 0, -0.006), outline=0.004, parent=root)
            C.ellipsoid(nm("Thumb"), col, (0.026, 0.028, 0.042), red, (-side * 0.058, -0.02, 0.012), rot=(0, D(side * 35), 0),
                        outline=0.003, parent=root)
            C.cylinder(nm("MittenCuff"), col, 0.048, 0.028, wht, (0, 0, 0.06), seg=18, outline=0.003, parent=root)

    body = bpy.data.objects.get("Bibi")
    head = bpy.data.objects.get("Bibi_HeadPivot")

    def fits(item):
        """(side, object to follow, position in its space, rotation) for every piece of the item."""
        if item == "scarf":
            return [(1, body, (0, 0, 0.388), (0, 0, 0))]
        if item == "hat":
            return [(1, head, (0, -0.085, 0.418), (D(24), 0, 0))]
        if item == "boots":
            return [(s, body, (s * 0.09, -0.04, 0.047), (0, 0, D(s * 8))) for s in (-1, 1)]
        return [(s, ctx["hand"]("L" if s < 0 else "R"), (0, 0, 0), (0, 0, 0)) for s in (-1, 1)]

    def floor_spot(item, side):
        dx = side * 0.09 if item in ("boots", "mittens") else 0.0
        return V((hx + WAIT_X[item] + dx * 0.8, hy - 0.22, WAIT_Z[item]))

    for item in spec.get("wear", []):
        for side, follow, pos, rot in fits(item):
            if follow is None:
                continue
            root = C.empty(nm("Root"), col, pos, parent=follow)
            root.rotation_euler = rot
            make(item, root, side)
    for item in spec.get("wait", []):
        for side in ((-1, 1) if item in ("boots", "mittens") else (1,)):
            root = C.empty(nm("Root"), col, floor_spot(item, side))
            make(item, root, side)
    item = spec.get("put")
    if item:
        for side, follow, pos, rot in fits(item):
            if follow is None:
                continue
            root = C.empty(nm("Root"), col, floor_spot(item, side))
            make(item, root, side)
            key = f"put{side}"
            P[key] = root
            P["_move"].append((key, floor_spot(item, side), follow.matrix_world @ V(pos), rot))
    return P


def animate(P, t, ctx, spec):
    k = min(1.0, max(0.0, (t - 1.2) / 1.6))
    e = k * k * (3 - 2 * k)
    for key, a, b, rot in P["_move"]:
        pos = a.lerp(b, e)
        pos.z += 0.22 * math.sin(math.pi * e)          # a little arc through the air
        pos.y -= 0.12 * math.sin(math.pi * e)          # in front of the host on the way
        P[key].location = pos
        P[key].rotation_euler = tuple(r * e for r in rot)
