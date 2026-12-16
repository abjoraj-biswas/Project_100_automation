"""Rinse-and-spit set (3D stage prop "rinse_cup"). Spec: {"name": "rinse_cup", "dx": -0.46, "dy": -0.18, "spit": 0.5, "sip": 2.6}
A little stool with a blue basin and an orange cup of water at host + (dx, dy) m. From "spit" s soft foam bubbles
arc from the host's mouth into the basin (about 2 s). At "sip" s the cup floats up to the mouth (1.8 s) and small
water bubbles swish round the cheeks, then the cup goes back.
"""
import math

KIND = "prop"
NO_SHADOW = False

N_FOAM = 7
N_SWISH = 8


def _ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", -0.46), hy + spec.get("dy", -0.18)
    wood = C.mat("Prop_RinseWood", (222, 176, 120), 0.65, 0.1)
    basin = C.mat("Prop_RinseBasin", (130, 190, 240), 0.5, 0.2)
    water = C.mat("Prop_RinseWater", (190, 232, 255), 0.25, 0.4, emit=0.15)
    cup = C.mat("Prop_RinseCup", (255, 168, 80), 0.5, 0.2)
    foam = C.mat("Prop_RinseFoam", (255, 255, 255), 0.4, 0.2, emit=0.3)
    drop = C.mat("Prop_RinseDrop", (140, 205, 255), 0.25, 0.4, emit=0.35)
    P = {"_x0": x0, "_y0": y0}
    C.cylinder("Prop_RinseStoolTop", col, 0.17, 0.035, wood, (x0, y0, 0.2), outline=0.004)
    for i, (ax, ay) in enumerate(((-0.1, -0.07), (0.1, -0.07), (-0.1, 0.07), (0.1, 0.07))):
        C.cylinder(f"Prop_RinseLeg{i}", col, 0.018, 0.2, wood, (x0 + ax, y0 + ay, 0.1), outline=0.003)
    C.cylinder("Prop_RinseBasin", col, 0.075, 0.075, basin, (x0 + 0.05, y0, 0.255), r2=0.105, outline=0.004)
    C.cylinder("Prop_RinseBasinWater", col, 0.088, 0.006, water, (x0 + 0.05, y0, 0.294))
    root = P["cup"] = C.empty("Prop_RinseCupRoot", col, (x0 - 0.1, y0, 0.22))
    C.cylinder("Prop_RinseCupBody", col, 0.042, 0.1, cup, (0, 0, 0.05), r2=0.055, outline=0.004, parent=root)
    C.cylinder("Prop_RinseCupWater", col, 0.047, 0.006, water, (0, 0, 0.103), parent=root)
    for i in range(N_FOAM):
        r = 0.022 + 0.006 * (i % 3)
        P[f"foam{i}"] = C.ellipsoid(f"Prop_RinseFoam{i}", col, (r, r, r), foam, (x0, y0, 0.3), outline=0.0025)
    for i in range(N_SWISH):
        r = 0.016 + 0.005 * (i % 2)
        P[f"swish{i}"] = C.ellipsoid(f"Prop_RinseSwish{i}", col, (r, r, r), drop, (x0, y0, 0.3), outline=0.0025)
    return P


def animate(P, t, ctx, spec):
    hx, hy = ctx["host_xy"]
    head_z = ctx["head_z"]
    x0, y0 = P["_x0"], P["_y0"]
    spit, sip = spec.get("spit", 0.5), spec.get("sip", 2.6)
    mouth = (hx, hy - 0.27, head_z - 0.07)
    # foam arcs from the mouth into the basin, one after another
    for i in range(N_FOAM):
        k = (t - spit - i * 0.2) / 0.8
        o = P[f"foam{i}"]
        if 0.0 < k < 1.0:
            bx = x0 + 0.05 + 0.03 * math.sin(i * 2.1)
            o.location = (mouth[0] + (bx - mouth[0]) * k,
                          mouth[1] + (y0 - mouth[1]) * k - 0.03,
                          mouth[2] + (0.3 - mouth[2]) * k + 0.14 * math.sin(math.pi * k))
            o.scale = (1, 1, 1)
        else:
            o.location = (x0 + 0.05, y0, 0.2)
            o.scale = (0, 0, 0)
    # the cup floats up to the side of the mouth and back
    up = _ease((t - sip) / 0.6) - _ease((t - sip - 1.8) / 0.6)
    rest = (x0 - 0.1, y0, 0.22)
    high = (hx - 0.16, hy - 0.3, head_z - 0.15)
    P["cup"].location = tuple(a + (b - a) * up for a, b in zip(rest, high))
    P["cup"].rotation_euler = (0, ctx["D"](28 * up), 0)
    # little water bubbles swishing round the cheeks
    on = _ease((t - sip - 0.4) / 0.4)
    for i in range(N_SWISH):
        a = t * 4.0 + i * 2 * math.pi / N_SWISH
        o = P[f"swish{i}"]
        o.location = (hx + 0.25 * math.cos(a), hy - 0.3, head_z - 0.07 + 0.09 * math.sin(a))
        o.scale = (on, on, on)
