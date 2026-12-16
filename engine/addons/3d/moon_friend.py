"""Little Moon, a small round moon friend (3D stage prop "moon_friend"). Spec: {"name": "moon_friend", "dx": 0.55, "dy": -0.1, "z": 0.7, "keys": [[0, 0.0]], "move": "float", "size": 1.0}
A floating round moon with a friendly face (~0.34 m) at host + (dx, dy) m, centre height z m. keys: [[time_s, glow], ...] glow 0 = pale grey-lilac, 1 = warm golden with a ring of soft light dots. move: float | drift_in (floats down from above, arrives by 4 s) | rise (slowly floats higher)."""
import math

KIND = "prop"
NO_SHADOW = True

DIM = (176, 176, 200)
BRIGHT = (255, 232, 150)


def _lin(c):
    return tuple((v / 255.0) ** 2.2 for v in c) + (1.0,)


def _glow_at(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            return a + (b - a) * k * k * (3 - 2 * k)
    return keys[-1][1]


def build(ctx, spec):
    C, S, col = ctx["C"], ctx["S"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0, z0 = hx + spec.get("dx", 0.55), hy + spec.get("dy", -0.1), spec.get("z", 0.7)
    body = C.mat("Prop_MoonBody", DIM, 0.7, 0.05, emit=0.12)
    crater = C.mat("Prop_MoonCrater", (160, 158, 188), 0.7, 0.05, emit=0.1)
    ink = C.mat("Prop_MoonInk", (60, 45, 70), 0.4, 0.2)
    white = C.mat("Prop_MoonShine", (255, 255, 255), 0.4, 0.2, emit=0.8)
    pink = C.mat("Prop_MoonCheek", (255, 160, 170), 0.7, 0.05, emit=0.15)
    halo = C.mat("Prop_MoonHalo", (255, 226, 130), 0.6, 0.0, emit=1.2)
    P = {"_x0": x0, "_y0": y0, "_z0": z0, "_body": body, "_crater": crater}
    root = P["root"] = C.empty("Prop_MoonRoot", col, (x0, y0, z0))
    P["ball"] = C.ellipsoid("Prop_MoonBall", col, (0.17, 0.12, 0.17), body, (0, 0, 0), seg=32, rings=18, outline=0.005, parent=root)
    for i, (cx, cz, r) in enumerate(((-0.085, 0.095, 0.028), (0.1, 0.075, 0.018), (0.07, -0.1, 0.022))):
        y = -0.12 * math.sqrt(max(0.05, 1 - (cx / 0.17) ** 2 - (cz / 0.17) ** 2))
        P[f"crater{i}"] = C.ellipsoid(f"Prop_MoonCraterDot{i}", col, (r, 0.008, r), crater, (cx, y, cz), parent=root)
    for s in (-1, 1):
        P[f"eye{s}"] = C.ellipsoid(f"Prop_MoonEye{s}", col, (0.017, 0.008, 0.023), ink, (s * 0.055, -0.121, 0.015), parent=root)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_MoonEyeShine{s}", col, (0.006, 0.003, 0.007), white, (s * 0.055 + 0.006, -0.13, 0.025), parent=root)
        arc = [(s * 0.055 - 0.026, -0.124, 0.008), (s * 0.055, -0.126, 0.03), (s * 0.055 + 0.026, -0.124, 0.008)]
        P[f"happy{s}"] = S.tube(f"Prop_MoonHappyEye{s}", col, arc, [0.006, 0.007, 0.006], ink)
        P[f"happy{s}"].parent = root
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_MoonCheek{s}", col, (0.025, 0.006, 0.016), pink, (s * 0.1, -0.1, -0.03), parent=root)
    P["smile"] = S.tube("Prop_MoonSmile", col, [(-0.035, -0.118, -0.045), (0, -0.12, -0.065), (0.035, -0.118, -0.045)], [0.006, 0.007, 0.006], ink)
    P["smile"].parent = root
    P["oh"] = C.ellipsoid("Prop_MoonOh", col, (0.015, 0.008, 0.018), ink, (0, -0.117, -0.055), parent=root)
    for i in range(10):
        P[f"halo{i}"] = C.ellipsoid(f"Prop_MoonHaloDot{i}", col, (0.017, 0.01, 0.017), halo, (0, 0.02, 0), parent=root)
    return P


def animate(P, t, ctx, spec):
    g = _glow_at(spec.get("keys", [[0, 0.0]]), t)
    size = spec.get("size", 1.0)
    move = spec.get("move", "float")
    z = P["_z0"] + 0.018 * math.sin(t * 1.2)
    if move == "drift_in":
        k = min(1.0, t / 4.0)
        z += 0.55 * (1 - k * k * (3 - 2 * k))
    elif move == "rise":
        k = min(1.0, t / 8.0)
        z += 0.3 * k * k * (3 - 2 * k)
    P["root"].location = (P["_x0"], P["_y0"], z)
    P["root"].rotation_euler = (0, ctx["D"](4 * math.sin(t * 0.7)), 0)
    P["root"].scale = (size, size, size)

    # colour and light of the moon follow the glow level
    frame = int(round(t * ctx["fps"])) + 1
    for mat, dim, bright, emit in ((P["_body"], DIM, BRIGHT, 0.75), (P["_crater"], (156, 154, 184), (246, 208, 120), 0.6)):
        node = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
        if node is None:
            continue
        colour = _lin(tuple(a + (b - a) * g for a, b in zip(dim, bright)))
        for name, value in (("Base Color", colour), ("Emission Color", colour), ("Emission Strength", 0.08 + (emit - 0.08) * g)):
            sock = node.inputs.get(name)
            if sock is not None and not sock.is_linked:
                sock.default_value = value
                sock.keyframe_insert("default_value", frame=frame)

    happy = g >= 0.65
    blink = (t % 3.8) > 3.8 - 0.16
    for s in (-1, 1):
        P[f"eye{s}"].scale = (0, 0, 0) if happy else (1, 1, 0.15 if blink else 1.0)
        P[f"shine{s}"].scale = (0, 0, 0) if happy or blink else (1, 1, 1)
        P[f"happy{s}"].scale = (1, 1, 1) if happy else (0, 0, 0)
    P["smile"].scale = (1, 1, 1) if g >= 0.25 else (0, 0, 0)
    P["oh"].scale = (0, 0, 0) if g >= 0.25 else (1, 1, 1)
    for i in range(10):
        a = 2 * math.pi * i / 10 + t * 0.12
        r = 0.225 + 0.012 * math.sin(t * 1.4 + i)
        k = max(0.0, g - 0.2) / 0.8 * (1.0 + 0.15 * math.sin(t * 1.4 + i * 1.7))
        P[f"halo{i}"].location = (r * math.cos(a), 0.02, r * math.sin(a))
        P[f"halo{i}"].scale = (k, k, k)
