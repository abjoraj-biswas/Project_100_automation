"""Quiet-forest pieces (3D stage prop "forest_nook"). Spec: {"name": "forest_nook", "item": "trees"} or
{"name": "forest_nook", "item": "pinecone", "dx": 0.85, "dy": -0.16, "leaf_at": null, "size": 1.0}
item: trees (soft round dusk trees behind the host; use in the garden set with the fence hidden) | pinecone (a round
little pinecone on the ground at host + (dx, dy) m, ~0.2 m tall; "leaf_at": seconds a soft leaf blanket floats down
over it, 0 = already tucked in).
"""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    P = {}
    if spec.get("item", "trees") == "trees":
        trunk = C.mat("Prop_NookTrunk", (150, 112, 110), 0.7, 0.05)
        leaves = [C.mat(f"Prop_NookLeaf{i}", c, 0.7, 0.05) for i, c in
                  enumerate(((84, 148, 140), (104, 164, 132), (112, 134, 168)))]
        # dusk sky: a far glowing backdrop with tiny stars hides the day sky (this scene only)
        sky = C.mat("Prop_NookSky", (58, 66, 128), 1.0, 0.0, emit=0.55)
        star = C.mat("Prop_NookStar", (255, 240, 180), 0.8, 0.0, emit=1.0)
        P["sky"] = C.box("Prop_NookSkyWall", col, (40.0, 0.05, 16.0), sky, (hx, hy + 5.0, 8.0))
        for i in range(60):
            sx = hx - 5.0 + (i * 2.37) % 10.0
            sz = 1.0 + (i * 0.71) % 2.6
            P[f"star{i}"] = C.ellipsoid(f"Prop_NookStar{i}", col, (0.018, 0.01, 0.018), star, (sx, hy + 4.9, sz))
        spots = ((-2.3, 1.5, 1.15), (-1.45, 1.1, 0.95), (-0.75, 1.9, 1.1), (0.15, 2.3, 0.95),
                 (0.95, 1.8, 1.15), (1.55, 1.05, 0.9), (2.4, 1.6, 1.1))
        for i, (dx, dy, h) in enumerate(spots):
            x, y = hx + dx, hy + dy
            m = leaves[i % 3]
            P[f"trunk{i}"] = C.cylinder(f"Prop_NookTrunk{i}", col, 0.07 * h, 0.7 * h, trunk, (x, y, 0.35 * h),
                                        outline=0.004)
            for j, (ox, oz, r) in enumerate(((0.0, 0.95, 0.36), (-0.22, 0.75, 0.25), (0.22, 0.76, 0.26))):
                P[f"crown{i}_{j}"] = C.ellipsoid(f"Prop_NookCrown{i}_{j}", col, (r * h, 0.8 * r * h, r * h), m,
                                                 (x + ox * h, y - 0.02 * j, oz * h), outline=0.005)
        return P
    x0, y0 = hx + spec.get("dx", 0.85), hy + spec.get("dy", -0.16)
    s = spec.get("size", 1.0)
    core = C.mat("Prop_ConeCore", (150, 102, 78), 0.75, 0.05)
    scale = C.mat("Prop_ConeScale", (192, 140, 100), 0.7, 0.08)
    leaf = C.mat("Prop_ConeLeaf", (140, 204, 130), 0.65, 0.08)
    vein = C.mat("Prop_ConeVein", (96, 164, 100), 0.65, 0.08)
    root = P["root"] = C.empty("Prop_ConeRoot", col, (x0, y0, 0))
    root.scale = (s, s, s)
    P["core"] = C.ellipsoid("Prop_ConeBody", col, (0.07, 0.065, 0.105), core, (0, 0, 0.11), outline=0.004,
                            parent=root)
    for ring, (z, r, n) in enumerate(((0.045, 0.062, 9), (0.085, 0.074, 10), (0.127, 0.07, 9), (0.168, 0.054, 8),
                                      (0.2, 0.03, 5))):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (ring % 2)) / n
            P[f"scale{ring}_{i}"] = C.ellipsoid(f"Prop_ConeScale{ring}_{i}", col, (0.028, 0.022, 0.022), scale,
                                                (r * math.sin(a), -r * math.cos(a), z), (0, 0, a), outline=0.003,
                                                parent=root)
    if spec.get("leaf_at") is not None:
        lf = P["leaf"] = C.empty("Prop_ConeLeafPivot", col, (0, -0.095, 0.065), parent=root)
        P["blade"] = C.ellipsoid("Prop_ConeBlanket", col, (0.15, 0.028, 0.072), leaf, (0, 0, 0), (0, D(-8), 0),
                                 outline=0.004, parent=lf)
        P["rib"] = C.limb("Prop_ConeRib", col, (-0.12, -0.03, -0.017), (0.12, -0.03, 0.017), 0.006, vein, parent=lf)
    return P


def animate(P, t, ctx, spec):
    if "leaf" not in P:
        return
    at = spec.get("leaf_at") or 0.0
    k = 1.0 if at <= 0 else min(1.0, max(0.0, (t - at) / 2.0))
    k = k * k * (3 - 2 * k)
    P["leaf"].location = (0.06 * math.sin(k * math.pi * 2), -0.095, 0.082 + 0.3 * (1 - k))
    P["leaf"].scale = (1, 1, 1) if (at <= 0 or t >= at) else (0.001, 0.001, 0.001)
