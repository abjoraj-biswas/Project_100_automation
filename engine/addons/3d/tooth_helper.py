"""Tooth-brushing helpers (3D stage prop "tooth_helper"). Spec: {"name": "tooth_helper", "item": "paste", "dx": 0.5,
"dy": -0.15, "z": 0.6, "size": 1.0, "at": 0.2, "tag": "a"}
item: paste (big toothbrush, tube squeezes a pea-sized dot) | round (turning round-and-round arrow) | lr (back-and-forth
arrow) | timer (sand timer) | tooth (happy smiling tooth) | sun | moon. Floats at host + (dx, dy) m, height z m.
"""
import math

KIND = "prop"
NO_SHADOW = True


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    item = spec.get("item", "tooth")
    n = f"Prop_TH_{item}{spec.get('tag', '')}"
    x0, y0 = hx + spec.get("dx", 0.5), hy + spec.get("dy", -0.15)
    z0 = spec.get("z", 0.6)

    def mat(key, rgb, emit=0.0):
        return C.mat(f"Prop_TH_{key}", rgb, 0.55, 0.2, 0.0, emit)

    white = mat("White", (255, 255, 255), 0.12)
    ink = mat("Ink", (45, 32, 55))
    pink = mat("Pink", (255, 140, 170))
    blue = mat("Blue", (90, 170, 245))
    green = mat("Green", (80, 200, 115), 0.15)
    yellow = mat("Yellow", (255, 208, 70), 0.25)
    mint = mat("Mint", (110, 225, 200), 0.15)
    wood = mat("Wood", (214, 160, 105))
    P = {"_x0": x0, "_y0": y0, "_z0": z0, "_item": item}
    root = P["root"] = C.empty(n + "_Root", col, (x0, y0, z0))

    def ball(key, radii, m, loc, rot=(0, 0, 0), outline=0.004, parent=None):
        P[key] = C.ellipsoid(f"{n}_{key}", col, radii, m, loc, rot, outline=outline, parent=parent or root)
        return P[key]

    def limb(key, a, b, r, m, outline=0.003):
        P[key] = C.limb(f"{n}_{key}", col, a, b, r, m, outline=outline, parent=root)

    def cone(key, tip_dir, loc, r, depth, m):                       # tip_dir = (x, z) direction of the point
        ang = math.atan2(tip_dir[0], tip_dir[1])
        P[key] = C.cylinder(f"{n}_{key}", col, r, depth, m, loc, (0, ang, 0), r2=0.002, outline=0.003, parent=root)

    if item == "paste":
        limb("handle", (-0.17, 0, -0.05), (0.07, 0, -0.05), 0.02, blue)
        P["head"] = C.box(n + "_head", col, (0.11, 0.05, 0.032), blue, (0.12, 0, -0.045), bevel=0.012, outline=0.003, parent=root)
        P["bristles"] = C.box(n + "_bristles", col, (0.095, 0.042, 0.035), white, (0.12, 0, -0.012), bevel=0.008, outline=0.003, parent=root)
        ball("pea", (0.027, 0.027, 0.023), mint, (0.12, -0.01, 0.025))
        tube = P["tube"] = C.empty(n + "_TubePivot", col, (0.12, 0, 0.07), parent=root)
        P["nozzle"] = C.cylinder(n + "_nozzle", col, 0.016, 0.035, white, (0.012, 0, 0.018), (0, D(35), 0), outline=0.003, parent=tube)
        P["body"] = C.limb(n + "_body", col, (0.04, 0, 0.058), (0.11, 0, 0.158), 0.043, pink, outline=0.004, parent=tube)
        P["band"] = C.limb(n + "_band", col, (0.115, 0, 0.165), (0.135, 0, 0.193), 0.024, white, outline=0.003, parent=tube)
    elif item == "round":
        R, k = 0.12, 12
        pts = [(R * math.cos(D(40 + 290 * i / k)), 0, R * math.sin(D(40 + 290 * i / k))) for i in range(k + 1)]
        for i in range(k):
            limb(f"seg{i}", pts[i], pts[i + 1], 0.022, green, outline=0.0)
        a = D(330)
        cone("tip", (-math.sin(a), math.cos(a)), pts[-1], 0.055, 0.09, green)
    elif item == "lr":
        limb("shaft", (-0.1, 0, 0), (0.1, 0, 0), 0.026, green)
        cone("tipl", (-1, 0), (-0.13, 0, 0), 0.062, 0.09, green)
        cone("tipr", (1, 0), (0.13, 0, 0), 0.062, 0.09, green)
    elif item == "timer":
        for key, z in (("top", 0.17), ("bot", -0.17)):
            P[key] = C.cylinder(n + "_" + key, col, 0.1, 0.035, wood, (0, 0, z), outline=0.004, parent=root)
        for s in (-1, 1):
            limb(f"post{s}", (s * 0.082, 0, -0.16), (s * 0.082, 0, 0.16), 0.011, wood)
        P["sandtop"] = C.cylinder(n + "_sandtop", col, 0.006, 0.14, yellow, (0, 0, 0.075), r2=0.068, outline=0.003, parent=root)
        P["sandbot"] = C.cylinder(n + "_sandbot", col, 0.068, 0.12, yellow, (0, 0, -0.09), r2=0.004, outline=0.003, parent=root)
        limb("trickle", (0, 0, -0.1), (0, 0, 0.01), 0.005, yellow, outline=0.0)
    elif item == "tooth":
        ball("crown", (0.12, 0.07, 0.1), white, (0, 0, 0.02))
        for s in (-1, 1):
            ball(f"rootb{s}", (0.05, 0.045, 0.085), white, (s * 0.055, 0.005, -0.07), (0, D(s * -12), 0))
            ball(f"eye{s}", (0.014, 0.008, 0.02), ink, (s * 0.042, -0.072, 0.04), outline=0.0)
            ball(f"cheek{s}", (0.019, 0.006, 0.012), pink, (s * 0.072, -0.065, 0.005), outline=0.0)
        pts = [(0.032 * math.cos(D(a)), -0.074, 0.012 + 0.028 * math.sin(D(a))) for a in (205, 237, 270, 303, 335)]
        for i in range(4):
            limb(f"smile{i}", pts[i], pts[i + 1], 0.006, ink, outline=0.0)
    elif item == "sun":
        ball("disc", (0.085, 0.045, 0.085), yellow, (0, 0, 0))
        for i in range(8):
            a = D(i * 45)
            limb(f"ray{i}", (0.113 * math.cos(a), 0, 0.113 * math.sin(a)), (0.145 * math.cos(a), 0, 0.145 * math.sin(a)), 0.014, yellow)
    elif item == "moon":                                              # fat crescent made of overlapping balls
        k = 14
        for i in range(k + 1):
            a = D(70 + 220 * i / k)
            r = 0.012 + 0.036 * math.sin(math.pi * i / k)
            ball(f"c{i}", (r, r * 0.7, r), yellow, (0.1 * math.cos(a), 0, 0.1 * math.sin(a)), outline=0.0)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    item = P["_item"]
    k = min(1.0, max(0.0, (t - spec.get("at", 0.2)) / 0.45))
    pop = k * k * (3 - 2 * k) * spec.get("size", 1.0)
    s = max(0.001, pop)
    P["root"].scale = (s, s, s)
    x, z = P["_x0"], P["_z0"] + 0.012 * math.sin(t * 2.2)
    if item == "lr":
        x += 0.06 * math.sin(t * 5.0)
    P["root"].location = (x, P["_y0"], z)
    if item == "round":
        P["root"].rotation_euler = (0, -t * 1.8, 0)                  # slow round and round
    elif item in ("tooth", "sun", "moon"):
        P["root"].rotation_euler = (0, D(7 * math.sin(t * 2.0)), 0)
    if item == "paste":
        g = min(1.0, max(0.0, (t - 1.2) / 1.2))
        g = max(0.001, g * g * (3 - 2 * g))
        P["pea"].scale = (g, g, g)
        P["tube"].location = (0.12, 0, 0.07 - 0.03 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.9) / 1.8))))
    elif item == "timer":
        f = min(1.0, t / max(1.0, ctx["n"] / ctx["fps"]))
        a, b = 1.0 - 0.65 * f, 0.35 + 0.65 * f
        P["sandtop"].scale = (a, a, a)
        P["sandtop"].location = (0, 0, 0.005 + 0.07 * a)
        P["sandbot"].scale = (b, b, b)
        P["sandbot"].location = (0, 0, -0.15 + 0.06 * b)
