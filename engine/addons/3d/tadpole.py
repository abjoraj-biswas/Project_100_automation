"""Tadpole pond patch (3D stage prop "tadpole"): frogspawn eggs or a growing tadpole in a little patch of water.
Spec: {"name": "tadpole", "item": "tadpole", "dx": 0.55, "dy": -0.12, "keys": [[0, 0.0], [8.0, 4.0]], "size": 1.0}
item: spawn (a clump of jelly eggs with dark dots, wobbling) | tadpole (swims and wiggles its tail).
keys: [[time_s, growth], ...] growth 0 = tadpole with a tail only, 1 = back legs begin to grow (full at 2),
3 = front legs grown (from 2), 4 = little froglet with a short tail. Values between are blended.
"""
import math

KIND = "prop"
NO_SHADOW = False
TAIL_N = 10

EGGS = [(-0.10, 0.02, 0.0), (0.0, 0.0, 0.0), (0.10, 0.03, 0.0), (-0.05, -0.03, 0.07), (0.05, -0.02, 0.07),
        (-0.15, -0.05, 0.0), (0.15, -0.04, 0.0), (0.0, -0.07, 0.0), (-0.09, -0.08, 0.06), (0.09, -0.08, 0.06)]


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    tag = spec.get("tag", "a")
    n = f"Prop_Tad{tag}"
    sz = min(1.0, float(spec.get("size", 1.0) or 1.0))      # a tadpole is small: never bigger than the host's knee
    dx = float(spec.get("dx", 0.55)); dy = max(-0.3, float(spec.get("dy", -0.12)))   # not right under the camera
    x0, y0 = hx + dx, hy + dy
    away = 1 if dx >= 0 else -1                              # the tail points away from the host (never across it)
    water = C.mat(n + "Water", (140, 200, 238), 0.4, 0.3)
    jelly = C.mat(n + "Jelly", (182, 226, 214), 0.35, 0.4)
    dot = C.mat(n + "Dot", (60, 70, 60), 0.5, 0.2)
    skin = C.mat(n + "Skin", (92, 112, 70), 0.6, 0.1)  # dark olive: reads as a tadpole, not a frog
    legskin = C.mat(n + "LegSkin", (112, 178, 80), 0.6, 0.1)  # bright, so new legs stand out
    belly = C.mat(n + "Belly", (222, 232, 170), 0.6, 0.1)
    white = C.mat(n + "White", (255, 255, 255), 0.4, 0.2)
    ink = C.mat(n + "Ink", (40, 30, 50), 0.3, 0.5)
    P = {"_x0": x0, "_y0": y0, "_item": spec.get("item", "tadpole"), "_away": away}
    root = P["root"] = C.empty(n + "Root", col, (x0, y0, 0))
    root.scale = (sz, sz, sz)
    P["water"] = C.ellipsoid(n + "WaterPatch", col, (0.30, 0.18, 0.025), water, (0, 0, 0.02), outline=0.004, parent=root)
    P["eggs"] = []
    P["eggdots"] = []
    for k, (ex, ey, ez) in enumerate(EGGS):
        e = C.ellipsoid(f"{n}Egg{k}", col, (0.05, 0.05, 0.05), jelly, (ex, ey, 0.09 + ez), outline=0.003, parent=root)
        d = C.ellipsoid(f"{n}EggDot{k}", col, (0.011, 0.008, 0.011), dot, (ex, ey - 0.049, 0.09 + ez), parent=root)  # tiny seed, not a pupil
        P["eggs"].append((e, (ex, ey, 0.09 + ez)))
        P["eggdots"].append((d, (ex, ey - 0.049, 0.09 + ez)))
    tad = P["tad"] = C.empty(n + "Tad", col, (0, 0, 0.11), parent=root)
    P["body"] = C.ellipsoid(n + "Body", col, (0.095, 0.072, 0.082), skin, (0.01, 0, 0), outline=0.004, parent=tad)
    P["belly"] = C.ellipsoid(n + "Belly", col, (0.058, 0.028, 0.038), belly, (0.015, -0.055, -0.028), parent=tad)
    for s in (-1, 1):
        ex = -0.03 * away + 0.042 * s
        P[f"eyew{s}"] = C.ellipsoid(f"{n}EyeW{s}", col, (0.024, 0.014, 0.027), white, (ex, -0.068, 0.03), outline=0.003, parent=tad)
        P[f"eyep{s}"] = C.ellipsoid(f"{n}EyeP{s}", col, (0.012, 0.008, 0.016), ink, (ex + 0.006, -0.082, 0.028), parent=tad)
    tp = P["tailp"] = C.empty(n + "TailPivot", col, (0.06 * away, 0, 0), parent=tad)
    P["tail"] = []  # a long, tapering, wavy tail: the shape that says "tadpole"
    for i in range(TAIL_N):
        h = 0.05 * (1 - i / TAIL_N) + 0.008
        P["tail"].append(C.ellipsoid(f"{n}Tail{i}", col, (0.032, 0.016, h), skin, ((0.022 * i + 0.02) * away, 0, 0), parent=tp))
    # four legs side by side on the near side, splayed apart so a child can count them
    for nm, x, ang in (("bl", -0.075, 48), ("br", -0.022, 16), ("fl", 0.038, -16), ("fr", 0.09, -48)):
        pv = P[nm + "p"] = C.empty(f"{n}Leg{nm}P", col, (x, -0.035, -0.055), parent=tad)
        pv.rotation_euler = (0, ctx["D"](ang), 0)
        C.ellipsoid(f"{n}Leg{nm}", col, (0.017, 0.017, 0.055), legskin, (0, 0, -0.05), outline=0.004, parent=pv)
        C.ellipsoid(f"{n}Foot{nm}", col, (0.028, 0.022, 0.018), legskin, (0, 0, -0.108), outline=0.004, parent=pv)
    return P


def _g(keys, t):
    if not keys:
        return 0.0
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return keys[-1][1]


def _sc(o, k):
    k = max(0.001, k)
    o.scale = (k, k, k)


def animate(P, t, ctx, spec):
    D = ctx["D"]
    item = P["_item"]
    show_eggs = item == "spawn"
    for i, (e, (ex, ey, ez)) in enumerate(P["eggs"]):
        w = 1.0 + 0.03 * math.sin(t * 2.0 + i)
        _sc(e, w if show_eggs else 0.0)
    for d, _ in P["eggdots"]:
        _sc(d, 1.0 if show_eggs else 0.0)
    tad = P["tad"]
    if show_eggs:
        _sc(tad, 0.0)
        return
    g = _g(spec.get("keys", [[0, 0.0]]), t)
    tad.location = (0.025 * math.sin(t * 0.8), 0.0, 0.1 + 0.01 * math.sin(t * 1.7))    # swims just above the water
    tad.rotation_euler = (0, 0, 0)
    grow = 1.0 + 0.08 * min(1.0, g / 4.0)
    tad.scale = (grow, grow, grow)
    tail_k = 1.0 - 0.85 * max(0.0, min(1.0, g - 3.0))
    for i, o in enumerate(P["tail"]):
        v = i / TAIL_N
        o.location = ((0.022 * i + 0.02) * tail_k * P["_away"], 0.03 * v * math.sin(t * 6.0 - i * 0.6), 0.012 * v * math.sin(t * 6.0 - i * 0.6))
    back = max(0.0, min(1.0, g - 1.0))
    front = max(0.0, min(1.0, g - 2.0))
    for nm in ("bl", "br"):
        _sc(P[nm + "p"], back)
    for nm in ("fl", "fr"):
        _sc(P[nm + "p"], front)
