"""Splashy rain puddle (3D stage prop "rain_puddle"). Spec: {"name": "rain_puddle", "dx": 0.0, "dy": -0.04, "splash": true, "size": 1.0, "tag": "a"}
A round blue rain puddle on the ground at host + (dx, dy) m, ~0.9 m wide, with slow ripple rings. "splash": true =
soft water drops pop up from both sides on every second beat (0.72 s); "from" / "until" limit the splashing."""
import math

KIND = "prop"
NO_SHADOW = True

BEAT = 0.72
N = 5          # drops per side


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    k = spec.get("size", 1.0)
    tag = spec.get("tag", "a")
    x0, y0 = hx + spec.get("dx", 0.0), hy + spec.get("dy", -0.04)
    water = C.mat("Prop_PuddleWater", (120, 190, 245), 0.25, 0.5)
    light = C.mat("Prop_PuddleLight", (196, 232, 255), 0.3, 0.4, emit=0.2)
    drop = C.mat("Prop_PuddleDrop", (150, 212, 255), 0.2, 0.5, emit=0.4)
    P = {"_x0": x0, "_y0": y0, "_k": k}
    P["pool"] = C.ellipsoid(f"Prop_Puddle{tag}", col, (0.46 * k, 0.27 * k, 0.012), water, (x0, y0, 0.006), seg=40, outline=0.004)
    for i in range(2):
        P[f"ring{i}"] = C.torus(f"Prop_PuddleRing{tag}{i}", col, 0.3 * k, 0.006, light, (x0, y0, 0.021))
    for side in (-1, 1):
        for i in range(N):
            P[f"drop{side}_{i}"] = C.ellipsoid(f"Prop_PuddleDrop{tag}{side}_{i}", col, (0.022 * k, 0.018 * k, 0.032 * k),
                                               drop, (x0, y0, 0.05), outline=0.002)
    return P


def animate(P, t, ctx, spec):
    x0, y0, k = P["_x0"], P["_y0"], P["_k"]
    for i in range(2):
        ph = (t / 1.8 + i * 0.5) % 1.0
        r = 0.45 + 0.9 * ph
        P[f"ring{i}"].scale = (r, r * 0.58, 1.0 - 0.8 * ph)
    on = spec.get("splash", False)
    ph = (t % BEAT) / BEAT
    for side in (-1, 1):
        for i in range(N):
            d = P[f"drop{side}_{i}"]
            a = i / (N - 1)
            reach = (0.26 + 0.1 * a + 0.12 * ph) * k
            h = (0.1 + 0.14 * math.sin(math.pi * a)) * k
            d.location = (x0 + side * reach, y0 - 0.1 + 0.05 * a, 0.03 + h * math.sin(math.pi * ph))
            s = max(0.0, math.sin(math.pi * ph)) ** 0.5 if on else 0.0
            d.scale = (s, s, s)
            d.rotation_euler = (0, side * ctx["D"](30), 0)
