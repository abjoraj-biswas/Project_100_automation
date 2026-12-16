"""Thirsty potted flower (3D stage prop "thirsty_flower"). Spec: {"name": "thirsty_flower", "dx": 0.5, "dy": -0.15, "color": "red", "keys": [[0, 0.0], [3.0, 1.0]], "drink": [1.0, 4.0], "size": 1.0, "tag": "a"}
A friendly flower in a pot (~0.5 m) at host + (dx, dy) m. keys: [[time_s, perk], ...] perk 0 = droopy and sleepy, 1 = standing tall and smiling. color: red | yellow | blue. "drink": [from_s, to_s] = water drops fall onto it (heights "drop_from" / "drop_to" in m)."""
import math

KIND = "prop"
NO_SHADOW = False

COLS = {"red": (255, 112, 128), "yellow": (255, 200, 60), "blue": (110, 170, 250)}


def _perk(keys, t):
    v = keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t >= t0:
            k = min(1.0, (t - t0) / max(0.01, t1 - t0))
            v = a + (b - a) * k * k * (3 - 2 * k)
    return v


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.5), hy + spec.get("dy", -0.15)
    name = "Prop_Flower" + str(spec.get("tag", "a"))
    colour = spec.get("color", "red")
    petal = C.mat(name + "Petal", COLS.get(colour, COLS["red"]), 0.6, 0.15)
    pot = C.mat(name + "Pot", (216, 128, 88), 0.65, 0.1)
    green = C.mat(name + "Green", (96, 180, 90), 0.65, 0.1)
    face = C.mat(name + "Face", (255, 238, 190), 0.6, 0.1)
    ink = C.mat(name + "Ink", (40, 30, 50), 0.35, 0.4)
    pink = C.mat(name + "Cheek", (255, 150, 165), 0.6, 0.1)
    water = C.mat(name + "Water", (110, 195, 255), 0.25, 0.5, emit=0.35)

    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty(name + "Root", col, (x0, y0, 0))
    P["pot"] = C.cylinder(name + "PotBody", col, 0.07, 0.13, pot, (0, 0, 0.065), r2=0.095, outline=0.004, parent=root)
    P["rim"] = C.cylinder(name + "PotRim", col, 0.105, 0.03, pot, (0, 0, 0.14), outline=0.004, parent=root)
    stem = P["stem"] = C.empty(name + "StemPivot", col, (0, 0, 0.14), parent=root)
    P["stalk"] = C.limb(name + "Stalk", col, (0, 0, 0), (0, 0, 0.2), 0.016, green, outline=0.003, parent=stem)
    for s in (-1, 1):
        P[f"leaf{s}"] = C.ellipsoid(f"{name}Leaf{s}", col, (0.062, 0.016, 0.028), green, (s * 0.058, 0, 0.08),
                                    (0, -s * 0.45, 0), outline=0.003, parent=stem)
    head = P["head"] = C.empty(name + "HeadPivot", col, (0, 0, 0.27), parent=stem)
    for i in range(6):
        a = i * math.pi / 3 + math.pi / 2
        P[f"petal{i}"] = C.ellipsoid(f"{name}Petal{i}", col, (0.055, 0.022, 0.055), petal,
                                     (0.075 * math.cos(a), 0.01, 0.075 * math.sin(a)), outline=0.004, parent=head)
    P["disc"] = C.ellipsoid(name + "Disc", col, (0.07, 0.035, 0.07), face, (0, -0.012, 0), outline=0.004, parent=head)
    for s in (-1, 1):
        P[f"eye{s}"] = C.ellipsoid(f"{name}Eye{s}", col, (0.01, 0.006, 0.014), ink, (s * 0.024, -0.048, 0.01), parent=head)
        P[f"cheek{s}"] = C.ellipsoid(f"{name}Cheek{s}", col, (0.012, 0.004, 0.008), pink, (s * 0.043, -0.043, -0.012), parent=head)
    P["mouth"] = C.ellipsoid(name + "Mouth", col, (0.018, 0.005, 0.006), ink, (0, -0.047, -0.025), parent=head)
    if spec.get("drink"):
        for i in range(7):
            P[f"drop{i}"] = C.ellipsoid(f"{name}Drop{i}", col, (0.014, 0.014, 0.022), water, (x0, y0 - 0.05, 0.7))
    return P


def animate(P, t, ctx, spec):
    size = spec.get("size", 1.0)
    k = _perk(spec.get("keys", [[0, 0.0]]), t)
    side = 1 if spec.get("dx", 0.5) >= 0 else -1
    P["root"].location = (P["_x0"], P["_y0"], 0.0)
    P["root"].scale = (size, size, size)
    droop = (1 - k) * 0.75
    P["stem"].rotation_euler = (0, side * droop + 0.05 * k * math.sin(t * 2.2), 0)
    P["head"].rotation_euler = (0, side * droop * 0.9, 0)
    blink = (t % 3.3) > 3.3 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if (blink or k < 0.4) else 1.0)
    P["mouth"].scale = (0.6 + 0.6 * k, 1, 0.7 + 0.6 * k)
    drink = spec.get("drink")
    if drink:
        t0, t1 = drink
        for i in range(7):
            ph = ((t - t0) * 1.4 + i / 7.0) % 1.0
            on = t0 <= t <= t1
            o = P[f"drop{i}"]
            top, low = spec.get("drop_from", 0.74 * size), spec.get("drop_to", 0.34 * size)
            o.location = (P["_x0"] + 0.045 * math.sin(i * 2.4) * size, P["_y0"] - 0.09, top + (low - top) * ph)
            o.scale = (1, 1, 1) if on else (0, 0, 0)
