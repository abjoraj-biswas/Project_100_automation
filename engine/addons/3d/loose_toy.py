"""Loose toys to tidy (3D stage prop "loose_toy"). Spec: {"name": "loose_toy", "toy": "ball", "dx": 0.4, "dy": -0.15,
"z": 0.0, "go": 2.0, "to_dx": -0.55, "to_dy": -0.12, "to_z": 0.08, "stay": false, "size": 1.0, "tag": "a"}
toy: ball | teddy | block | car | toothbrush | cup (mug on a little stool, holds the toothbrush). Sits at host +
(dx, dy) m, bottom at height z. go: at that time it hops in an arc to host + (to_dx, to_dy), height to_z (1.1 s), then
hides inside unless "stay". rise: at that time it pops up out of host + (to_dx, to_dy) to (dx, dy, z); hidden before.
"tag" makes names unique when a scene has several."""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, S, col, D = ctx["C"], ctx["S"], ctx["coll"], ctx["D"]
    toy = spec.get("toy", "ball")
    n = f"Prop_Loose_{toy}_{spec.get('tag', 'a')}_"
    hx, hy = ctx["host_xy"]
    P = {"_hx": hx, "_hy": hy}
    root = P["root"] = C.empty(n + "Root", col, (hx, hy, 0))

    def m(name, rgb):
        return C.mat(n + name, rgb, 0.55, 0.2)

    def ball(key, r, mat, loc, ol=0.004):
        P[key] = C.ellipsoid(n + key, col, r, mat, loc, outline=ol, parent=root)

    def box(key, size, mat, loc, bevel=0.012):
        P[key] = C.box(n + key, col, size, mat, loc, bevel=bevel, outline=0.004, parent=root)

    white, ink = m("White", (255, 255, 255)), m("Ink", (45, 35, 55))
    red, blue = m("Red", (240, 100, 100)), m("Blue", (100, 160, 240))
    yellow, green = m("Yellow", (255, 214, 80)), m("Green", (120, 200, 120))
    if toy == "ball":
        ball("ball", (0.085, 0.085, 0.085), red, (0, 0, 0.085))
        ball("band", (0.087, 0.087, 0.026), white, (0, 0, 0.085), 0)
        ball("dot", (0.025, 0.012, 0.025), yellow, (0, -0.082, 0.13), 0)
    elif toy == "teddy":
        fur, light = m("Fur", (200, 140, 90)), m("FurLight", (240, 205, 160))
        ball("body", (0.07, 0.055, 0.08), fur, (0, 0, 0.08))
        ball("head", (0.065, 0.055, 0.06), fur, (0, -0.005, 0.2))
        ball("muzzle", (0.03, 0.018, 0.022), light, (0, -0.055, 0.185), 0)
        ball("nose", (0.01, 0.008, 0.007), ink, (0, -0.073, 0.195), 0)
        ball("tummy", (0.042, 0.015, 0.048), light, (0, -0.052, 0.08), 0)
        for s in (-1, 1):
            ball(f"ear{s}", (0.025, 0.018, 0.025), fur, (s * 0.05, 0, 0.252))
            ball(f"eye{s}", (0.008, 0.006, 0.01), ink, (s * 0.024, -0.055, 0.215), 0)
            ball(f"arm{s}", (0.026, 0.028, 0.045), fur, (s * 0.07, -0.015, 0.095))
            ball(f"leg{s}", (0.032, 0.045, 0.03), fur, (s * 0.048, -0.04, 0.03))
    elif toy == "block":
        box("low", (0.11, 0.1, 0.11), blue, (-0.04, 0, 0.055))
        box("high", (0.09, 0.085, 0.09), yellow, (0.01, 0, 0.158))
        ball("spot1", (0.025, 0.006, 0.025), white, (-0.04, -0.052, 0.055), 0)
        ball("spot2", (0.02, 0.006, 0.02), red, (0.01, -0.045, 0.158), 0)
    elif toy == "car":
        box("body", (0.22, 0.1, 0.07), red, (0, 0, 0.07), 0.025)
        box("cab", (0.12, 0.09, 0.07), red, (-0.01, 0, 0.13), 0.028)
        box("window", (0.07, 0.01, 0.04), m("Glass", (190, 230, 255)), (-0.01, -0.048, 0.132), 0.004)
        for s in (-1, 1):
            ball(f"wheel{s}", (0.036, 0.022, 0.036), ink, (s * 0.07, -0.052, 0.036))
            ball(f"hub{s}", (0.014, 0.008, 0.014), white, (s * 0.07, -0.074, 0.036), 0)
        ball("lamp", (0.012, 0.012, 0.015), yellow, (0.11, -0.03, 0.075), 0)
    elif toy == "toothbrush":
        box("handle", (0.05, 0.04, 0.24), red, (0, 0, 0.12), 0.016)
        box("head", (0.06, 0.04, 0.11), red, (0, 0, 0.28), 0.016)
        box("bristles", (0.055, 0.04, 0.095), white, (-0.055, 0, 0.28), 0.008)
    elif toy == "cup":
        wood, mug = m("Wood", (214, 170, 120)), m("Mug", (255, 160, 190))
        box("seat", (0.24, 0.18, 0.04), wood, (0, 0, 0.28))
        for s in (-1, 1):
            box(f"leg{s}", (0.035, 0.12, 0.26), wood, (s * 0.085, 0, 0.13))
        P["mug"] = C.cylinder(n + "mug", col, 0.065, 0.14, mug, (0, 0, 0.37), outline=0.004, parent=root)
        P["heart"] = S.star(n + "star", col, 0.032, 0.012, yellow, inner=0.55)
        P["heart"].parent = root
        P["heart"].location = (0, -0.072, 0.37)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    hx, hy = P["_hx"], P["_hy"]
    a = (hx + spec.get("dx", 0.45), hy + spec.get("dy", -0.15), spec.get("z", 0.0))
    b = (hx + spec.get("to_dx", -0.55), hy + spec.get("to_dy", -0.12), spec.get("to_z", 0.08))
    size = float(spec.get("size", 1.0))
    pos, k, tilt = a, size, 0.0
    if "rise" in spec:
        u = max(0.0, min(1.0, (t - spec["rise"]) / 1.1))
        e = u * u * (3 - 2 * u)
        pos = [b[i] + (a[i] - b[i]) * e for i in range(3)]
        pos[2] += 0.25 * math.sin(math.pi * u) + (0.02 * math.sin(t * 2.4) if u >= 1 else 0.0)
        tilt = 12 * math.sin(t * 2.0)
        if t < spec["rise"]:
            k = 0.001
    elif "go" in spec:
        u = max(0.0, min(1.0, (t - spec["go"]) / 1.1))
        e = u * u * (3 - 2 * u)
        pos = [a[i] + (b[i] - a[i]) * e for i in range(3)]
        pos[2] += 0.5 * math.sin(math.pi * u)
        tilt = 25 * math.sin(math.pi * u)
        if t > spec["go"] + 1.3 and not spec.get("stay"):
            k = 0.001
    P["root"].location = tuple(pos)
    P["root"].rotation_euler = (0, D(tilt + spec.get("tilt", 0.0)), 0)
    P["root"].scale = (k, k, k)
