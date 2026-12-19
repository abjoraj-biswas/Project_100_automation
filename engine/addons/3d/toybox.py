"""Toy box with a hinged lid (3D stage prop "toybox"). Spec: {"name": "toybox", "dx": -0.55, "dy": -0.12,
"keys": [[0, 0], [2.0, 1]], "size": 1.0}
A purple box with a yellow star, ~0.4 m wide, on the floor at host + (dx, dy) m. keys: [[time_s, open], ...]
open: 1 = lid swings open, 0 = lid swings closed (0.6 s each). The first key sets the starting state.
Optional "emblem": star (default) | square | heart | circle | none (the shape on the front);
"contents": cake | gift | toys | key | none (rises up out of the box as the lid opens: the reveal is shown)."""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, S, col, D = ctx["C"], ctx["S"], ctx["coll"], ctx["D"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", -0.55), hy + spec.get("dy", -0.12)
    wall = C.mat("Prop_ToyboxWall", (180, 150, 235), 0.6, 0.15)
    inside = C.mat("Prop_ToyboxInside", (110, 88, 160), 0.7, 0.05)
    lid = C.mat("Prop_ToyboxLid", (255, 170, 90), 0.55, 0.2)
    gold = C.mat("Prop_ToyboxStar", (255, 220, 80), 0.4, 0.3, emit=0.3)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_ToyboxRoot", col, (x0, y0, 0))
    w, d, h, th = 0.38, 0.24, 0.22, 0.025
    P["floor"] = C.box("Prop_ToyboxFloor", col, (w, d, th), inside, (0, 0, th / 2), parent=root)
    P["front"] = C.box("Prop_ToyboxFront", col, (w, th, h), wall, (0, -d / 2, h / 2), bevel=0.008, outline=0.004,
                       parent=root)
    P["back"] = C.box("Prop_ToyboxBack", col, (w, th, h), inside, (0, d / 2, h / 2), outline=0.004, parent=root)
    for s in (-1, 1):
        P[f"side{s}"] = C.box(f"Prop_ToyboxSide{s}", col, (th, d, h), wall, (s * (w - th) / 2, 0, h / 2),
                              bevel=0.008, outline=0.004, parent=root)
    em = spec.get("emblem", "star")
    if em == "star":
        P["star"] = S.star("Prop_ToyboxStarShape", col, 0.065, 0.02, gold, inner=0.5)
        P["star"].parent = root
        P["star"].location = (0, -d / 2 - 0.022, h / 2)
    elif em == "square":
        P["star"] = C.box("Prop_ToyboxEmblem", col, (0.1, 0.02, 0.1), gold, (0, -d / 2 - 0.016, h / 2), bevel=0.004, outline=0.003, parent=root)
    elif em in ("circle", "round"):
        P["star"] = C.cylinder("Prop_ToyboxEmblem", col, 0.055, 0.02, gold, (0, -d / 2 - 0.016, h / 2), rot=(D(90), 0, 0), seg=28, outline=0.003, parent=root)
    elif em == "heart":
        for s_ in (-1, 1):
            P[f"star{s_}"] = C.ellipsoid(f"Prop_ToyboxHeart{s_}", col, (0.032, 0.012, 0.03), gold, (s_ * 0.024, -d / 2 - 0.016, h / 2 + 0.015), outline=0.003, parent=root)
        P["star"] = S.prism("Prop_ToyboxHeartB", col, [(-0.054, 0.012), (0.054, 0.012), (0, -0.055)], 0.02, gold, loc=(0, -d / 2 - 0.016, h / 2), outline=0.003, parent=root)
    what = spec.get("contents", "none")
    piv = P["inside"] = C.empty("Prop_ToyboxInside", col, (0, 0, 0.05), parent=root)
    if what == "cake":
        pk, cr = C.mat("Prop_ToyboxCake", (255, 150, 188), 0.6, 0.15), C.mat("Prop_ToyboxCream", (255, 244, 220), 0.6, 0.15)
        fl = C.mat("Prop_ToyboxFlame", (255, 205, 70), 0.4, 0.3, emit=1.2)
        P["in0"] = C.cylinder("Prop_ToyboxInCake", col, 0.12, 0.1, pk, (0, 0, 0.05), seg=32, outline=0.004, parent=piv)
        P["in1"] = C.cylinder("Prop_ToyboxInIcing", col, 0.125, 0.03, cr, (0, 0, 0.105), seg=32, outline=0.003, parent=piv)
        for i, x in enumerate((-0.05, 0.0, 0.05)):
            P[f"inc{i}"] = C.cylinder(f"Prop_ToyboxCandle{i}", col, 0.009, 0.06, C.mat(f"Prop_ToyboxCandle{i}", ((90, 150, 235), (150, 220, 190), (190, 160, 235))[i], 0.5, 0.1),
                                      (x, 0, 0.15), outline=0.002, parent=piv)
            P[f"inf{i}"] = C.ellipsoid(f"Prop_ToyboxFlame{i}", col, (0.011, 0.011, 0.02), fl, (x, 0, 0.195), parent=piv)
    elif what == "gift":
        P["in0"] = C.box("Prop_ToyboxInGift", col, (0.16, 0.16, 0.16), C.mat("Prop_ToyboxGift", (150, 220, 190), 0.5, 0.15), (0, 0, 0.08), bevel=0.006, outline=0.003, parent=piv)
        P["in1"] = C.box("Prop_ToyboxInRibbon", col, (0.035, 0.165, 0.165), C.mat("Prop_ToyboxRib", (240, 90, 100), 0.5, 0.15), (0, 0, 0.08), parent=piv)
    elif what == "toys":
        P["in0"] = C.ellipsoid("Prop_ToyboxInBall", col, (0.06, 0.06, 0.06), C.mat("Prop_ToyboxBall", (240, 90, 100), 0.4, 0.2), (-0.06, 0, 0.06), outline=0.003, parent=piv)
        P["in1"] = C.box("Prop_ToyboxInBlock", col, (0.08, 0.08, 0.08), C.mat("Prop_ToyboxBlock", (90, 150, 235), 0.5, 0.15), (0.07, 0, 0.05), bevel=0.006, outline=0.003, parent=piv)
        # "a box of toys" reads as MANY toys: four, all poking above the rim
        P["in2"] = C.ellipsoid("Prop_ToyboxInBall2", col, (0.045, 0.045, 0.045), C.mat("Prop_ToyboxBall2", (255, 205, 70), 0.4, 0.2), (0.12, -0.04, 0.11), outline=0.003, parent=piv)
        P["in3"] = C.box("Prop_ToyboxInBlock2", col, (0.065, 0.065, 0.065), C.mat("Prop_ToyboxBlock2", (110, 200, 110), 0.5, 0.15), (-0.11, -0.03, 0.12), rot=(0, D(25), D(20)), bevel=0.006, outline=0.003, parent=piv)
    elif what == "key":
        P["in0"] = C.box("Prop_ToyboxInKey", col, (0.022, 0.016, 0.16), gold, (0, 0, 0.08), outline=0.003, parent=piv)
        P["in1"] = S.star("Prop_ToyboxInKeyHead", col, 0.06, 0.02, gold, inner=0.5, loc=(0, 0, 0.2), outline=0.003, parent=piv)
    hinge = P["hinge"] = C.empty("Prop_ToyboxHinge", col, (0, d / 2, h), parent=root)
    P["lid"] = C.box("Prop_ToyboxLidTop", col, (w + 0.03, d + 0.02, 0.045), lid, (0, -d / 2, 0.025), bevel=0.012,
                     outline=0.004, parent=hinge)
    P["knob"] = C.ellipsoid("Prop_ToyboxKnob", col, (0.03, 0.025, 0.025), gold, (0, -d - 0.015, 0.025),
                            outline=0.003, parent=hinge)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    keys = spec.get("keys") or [[0, 0]]
    k = float(keys[0][1])
    for at, state in keys[1:]:
        u = max(0.0, min(1.0, (t - at) / 0.6))
        u = u * u * (3 - 2 * u)
        k += (state - k) * u
    size = float(spec.get("size", 1.0))
    P["root"].location = (P["_x0"], P["_y0"], 0.0)
    P["root"].scale = (size, size, size)
    P["hinge"].rotation_euler = (D(-105 * k), 0, 0)
    if "inside" in P:   # contents rise out as the lid opens (hidden while closed)
        u = max(0.0, min(1.0, (k - 0.3) / 0.7)); u = u * u * (3 - 2 * u)
        P["inside"].scale = (u, u, u)
        P["inside"].location = (0, 0, 0.03 + 0.17 * u)
        P["inside"].rotation_euler = (0, 0, D(15 * math.sin(t * 1.5)) * u)
