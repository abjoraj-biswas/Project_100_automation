"""Block tower (3D stage prop "block_tower"). Spec: {"name": "block_tower", "dx": -0.5, "dy": -0.14, "count": 4}
Big soft toy blocks that drop one by one onto a tower beside the host (first at 0.4 s, then every 0.7 s)."""

KIND = "prop"
NO_SHADOW = False

SIZE = 0.13
COLS = [(240, 120, 130), (110, 170, 232), (255, 206, 84), (140, 206, 130)]


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", -0.5), hy + spec.get("dy", -0.14)
    P = {"_x0": x0, "_y0": y0, "_n": spec.get("count", 4)}
    for k in range(P["_n"]):
        m = C.mat(f"Prop_TowerCol{k}", COLS[k % len(COLS)], 0.6, 0.15)
        P[f"b{k}"] = C.box(f"Prop_TowerBlock{k}", col, (SIZE, SIZE, SIZE), m, (x0, y0, SIZE * (k + 0.5)),
                           bevel=0.018, outline=0.005)
    return P


def animate(P, t, ctx, spec):
    for k in range(P["_n"]):
        u = min(1.0, max(0.0, (t - 0.4 - 0.7 * k) / 0.45))
        z = SIZE * (k + 0.5) + 0.22 * (1 - u * u)
        size = 1.0 if t >= 0.4 + 0.7 * k else 0.001
        P[f"b{k}"].location = (P["_x0"] + (0.008 if k % 2 else -0.008), P["_y0"], z)
        P[f"b{k}"].scale = (size, size, size)
