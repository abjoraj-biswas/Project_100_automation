"""Birthday party things (3D stage prop "party_things"). Spec: {"name": "party_things", "item": "cake", "dx": -0.55, "dy": -0.1, "z": 0.8, "size": 1.0, "at": 0.2, "tag": "a"}
item: cake (pink cake with sprinkles and a yellow star on top, on a little table on the floor) | balloons (one red
and one blue balloon floating, centre height z m). Pops in at "at" s."""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, S, D, col = ctx["C"], ctx["S"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    item = spec.get("item", "cake")
    tag = spec.get("tag", "a") + item
    x0, y0 = hx + spec.get("dx", -0.55), hy + spec.get("dy", -0.1)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty(f"Prop_PartyRoot{tag}", col, (x0, y0, 0))
    if item == "balloons":
        string = C.mat("Prop_PartyString", (120, 110, 130), 0.7, 0.1)
        for i, (name, rgb) in enumerate((("Red", (240, 70, 80)), ("Blue", (70, 140, 240)))):
            m = C.mat(f"Prop_Party{name}", rgb, 0.3, 0.45)
            x = -0.12 + 0.24 * i
            piv = P[f"piv{i}"] = C.empty(f"Prop_PartyPivot{tag}{i}", col, (x, 0.01 * i, 0), parent=root)
            P[f"ball{i}"] = C.ellipsoid(f"Prop_PartyBalloon{tag}{i}", col, (0.105, 0.09, 0.13), m, (0, 0, 0), seg=28, rings=16, outline=0.004, parent=piv)
            P[f"knot{i}"] = C.ellipsoid(f"Prop_PartyKnot{tag}{i}", col, (0.022, 0.018, 0.018), m, (0, 0, -0.135), outline=0.002, parent=piv)
            P[f"shine{i}"] = C.ellipsoid(f"Prop_PartyShine{tag}{i}", col, (0.018, 0.008, 0.032), C.mat("Prop_PartyWhite", (255, 255, 255), 0.3, 0.4, emit=0.4),
                                         (-0.04, -0.085, 0.045), rot=(0, D(30), 0), parent=piv)
            P[f"str{i}"] = C.limb(f"Prop_PartyStr{tag}{i}", col, (0, 0, -0.14), (-x * 0.7, 0, -0.45), 0.004, string, parent=piv)
        return P
    wood = C.mat("Prop_PartyWood", (222, 172, 118), 0.7, 0.1)
    pink = C.mat("Prop_PartyPink", (255, 150, 188), 0.6, 0.15)
    cream = C.mat("Prop_PartyCream", (255, 244, 220), 0.6, 0.15)
    gold = C.mat("Prop_PartyGold", (255, 214, 60), 0.4, 0.4, emit=0.35)
    P["leg"] = C.cylinder(f"Prop_PartyLeg{tag}", col, 0.035, 0.14, wood, (0, 0, 0.07), outline=0.003, parent=root)
    P["top"] = C.cylinder(f"Prop_PartyTop{tag}", col, 0.19, 0.03, wood, (0, 0, 0.155), seg=32, outline=0.004, parent=root)
    P["base"] = C.cylinder(f"Prop_PartyBase{tag}", col, 0.14, 0.11, pink, (0, 0, 0.225), seg=32, outline=0.004, parent=root)
    P["icing"] = C.cylinder(f"Prop_PartyIcing{tag}", col, 0.147, 0.035, cream, (0, 0, 0.292), seg=32, outline=0.003, parent=root)
    for i in range(8):
        a = 2 * math.pi * i / 8
        P[f"drip{i}"] = C.ellipsoid(f"Prop_PartyDrip{tag}{i}", col, (0.025, 0.018, 0.032), cream,
                                    (0.136 * math.cos(a), 0.136 * math.sin(a), 0.27), parent=root)
    for i, rgb in enumerate(((90, 190, 250), (130, 210, 110), (255, 200, 60), (180, 130, 240), (90, 190, 250))):
        a = D(-150 + 30 * i)
        P[f"dot{i}"] = C.ellipsoid(f"Prop_PartyDot{tag}{i}", col, (0.014, 0.01, 0.014), C.mat(f"Prop_PartyDot{i}", rgb, 0.5, 0.3),
                                   (0.142 * math.cos(a), 0.142 * math.sin(a), 0.22 - 0.02 * (i % 2)), parent=root)
    P["stick"] = C.cylinder(f"Prop_PartyStick{tag}", col, 0.008, 0.07, cream, (0, 0, 0.335), parent=root)
    P["star"] = S.star(f"Prop_PartyStar{tag}", col, 0.065, 0.03, gold, inner=0.52, loc=(0, 0, 0.42), outline=0.003, parent=root)
    P["_star_rot"] = tuple(P["star"].rotation_euler)
    return P


def animate(P, t, ctx, spec):
    k = spec.get("size", 1.0)
    u = max(0.0, min(1.0, (t - spec.get("at", 0.2)) / 0.4))
    pop = k * u * (1.0 + 0.25 * math.sin(math.pi * u))
    P["root"].scale = (pop, pop, pop)
    if spec.get("item", "cake") == "balloons":
        P["root"].location = (P["_x0"], P["_y0"], spec.get("z", 0.8))
        for i in range(2):
            piv = P[f"piv{i}"]
            piv.location = (-0.12 + 0.24 * i, 0.01 * i, 0.025 * math.sin(t * 1.8 + i * 2.0) + 0.04 * i)
            piv.rotation_euler = (0, ctx["D"]((-8 if i == 0 else 8) + 4 * math.sin(t * 1.4 + i)), 0)
    else:
        P["root"].location = (P["_x0"], P["_y0"], 0.0)
        r = P["_star_rot"]
        P["star"].rotation_euler = (r[0], r[1] + ctx["D"](10 * math.sin(t * 2.2)), r[2])
