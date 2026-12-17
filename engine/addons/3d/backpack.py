"""Nursery backpack (3D stage prop "backpack"). Spec: {"name": "backpack", "dx": 0.5, "dy": -0.12, "move": "stand", "stand": false}
A small yellow backpack with a pink pocket and a star, facing the camera. move: stand (on the floor beside the host) |
hang (lifts from the floor onto the coat peg, 0.8 - 2.4 s) | hung (already on the peg). "stand": true draws the little
wooden coat stand (always drawn for hang / hung). "open": true = the bag has tipped over with its mouth open (for
things that fell out; use with move stand)."""
import math

KIND = "prop"
NO_SHADOW = False

PEG_Z = 0.52          # height of the peg
HUNG_Z = 0.22         # bag bottom when hanging


def build(ctx, spec):
    C, S, D, col = ctx["C"], ctx["S"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.5), hy + spec.get("dy", -0.12)
    bag = C.mat("Prop_BackpackBag", (255, 206, 84), 0.6, 0.15)
    pocket = C.mat("Prop_BackpackPocket", (240, 126, 164), 0.6, 0.15)
    strap = C.mat("Prop_BackpackStrap", (110, 170, 232), 0.6, 0.15)
    wood = C.mat("Prop_BackpackWood", (214, 164, 112), 0.7, 0.1)
    starm = C.mat("Prop_BackpackStar", (255, 252, 236), 0.5, 0.2)
    move = spec.get("move", "stand")
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_BackpackRoot", col, (x0, y0, 0))
    P["handle"] = C.torus("Prop_BackpackHandle", col, 0.042, 0.011, strap, (0, 0, 0.265), (D(90), 0, 0), parent=root) \
        if False else S.tube("Prop_BackpackHandle", col, [(-0.045, 0, 0.235), (-0.032, 0, 0.29), (0, 0, 0.305),
                                                          (0.032, 0, 0.29), (0.045, 0, 0.235)], [0.012] * 5, strap)
    P["handle"].parent = root
    P["body"] = C.box("Prop_BackpackBody", col, (0.24, 0.11, 0.25), bag, (0, 0, 0.125), bevel=0.05,
                      outline=0.005, parent=root)
    P["pocket"] = C.box("Prop_BackpackPocketBox", col, (0.17, 0.05, 0.105), pocket, (0, -0.065, 0.08), bevel=0.022,
                        outline=0.004, parent=root)
    P["star"] = S.star("Prop_BackpackStarShape", col, 0.034, 0.012, starm, inner=0.5)
    P["star"].parent = root
    P["star"].location = (0, -0.07, 0.18)
    for s in (-1, 1):
        P[f"side{s}"] = C.limb(f"Prop_BackpackSide{s}", col, (s * 0.125, 0, 0.19), (s * 0.125, 0, 0.05), 0.017,
                               strap, outline=0.003, parent=root)
    if spec.get("stand") or move in ("hang", "hung"):
        px = x0 + (0.0 if move != "stand" else 0.2)
        P["post"] = C.cylinder("Prop_BackpackPost", col, 0.018, 0.66, wood, (px, y0 + 0.1, 0.33), outline=0.004)
        P["foot"] = C.cylinder("Prop_BackpackFoot", col, 0.11, 0.025, wood, (px, y0 + 0.1, 0.013), outline=0.004)
        P["knob"] = C.ellipsoid("Prop_BackpackKnob", col, (0.036, 0.036, 0.036), pocket, (px, y0 + 0.1, 0.68),
                                outline=0.004)
        P["peg"] = C.limb("Prop_BackpackPeg", col, (px, y0 + 0.1, PEG_Z), (px, y0 - 0.01, PEG_Z + 0.015), 0.015,
                          wood, outline=0.003)
    if spec.get("open"):
        dark = C.mat("Prop_BackpackInside", (96, 62, 48), 0.8, 0.05)
        P["mouth"] = C.ellipsoid("Prop_BackpackMouth", col, (0.095, 0.02, 0.05), dark, (0, -0.058, 0.2),
                                 outline=0.004, parent=root)
        P["flap"] = C.box("Prop_BackpackFlap", col, (0.2, 0.035, 0.09), bag, (0, -0.03, 0.295), bevel=0.015,
                          outline=0.004, parent=root)
        for k in ("star", "handle"):
            P[k].hide_viewport = P[k].hide_render = True
    P["_open"] = bool(spec.get("open"))
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    move = spec.get("move", "stand")
    x, y, z, tilt = P["_x0"], P["_y0"], 0.0, 0.0
    if move == "hung":
        z, tilt = HUNG_Z, 3 * math.sin(t * 2.2) * math.exp(-0.2 * t)
    elif move == "hang":
        k = min(1.0, max(0.0, (t - 0.8) / 1.6))
        e = k * k * (3 - 2 * k)
        x = P["_x0"] - 0.22 * (1 - e)
        y = P["_y0"] - 0.08 * (1 - e)
        z = HUNG_Z * e + 0.1 * math.sin(math.pi * e)
        if t > 2.4:
            tilt = 8 * math.sin((t - 2.4) * 7) * math.exp(-2.0 * (t - 2.4))
    if P["_open"]:
        z, tilt = 0.11, -62
    P["root"].location = (x, y, z)
    P["root"].rotation_euler = (0, D(tilt), 0)
