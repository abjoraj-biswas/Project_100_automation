"""Doctor-visit items (3D stage prop "checkup"). Spec: {"name": "checkup", "item": "sign"}
item: sign (clinic sign with a green plus, up on the wall) | chart (height chart beside the host)
      | heart (big pink beating heart) | breath (soft air puffs from the host's face)
      | sticker (gold star floats onto the host's tummy; "stuck": true = already on)."""
import math

KIND = "prop"
NO_SHADOW = True


def build(ctx, spec):
    C, S, col, D = ctx["C"], ctx["S"], ctx["coll"], ctx["D"]
    hx, hy = ctx["host_xy"]
    hz = ctx["head_z"]
    item = spec.get("item", "sign")
    white = C.mat("Prop_CkWhite", (255, 255, 255), 0.6, 0.1)
    green = C.mat("Prop_CkGreen", (80, 190, 120), 0.5, 0.2)
    pink = C.mat("Prop_CkPink", (250, 105, 145), 0.4, 0.3, emit=0.15)
    gold = C.mat("Prop_CkGold", (255, 205, 60), 0.35, 0.5, emit=0.35)
    blue = C.mat("Prop_CkBlue", (175, 222, 255), 0.5, 0.2, emit=0.3)
    wood = C.mat("Prop_CkChart", (255, 226, 150), 0.6, 0.1)
    ink = C.mat("Prop_CkInk", (70, 60, 90), 0.5, 0.2)
    P = {}

    def heart(prefix, root, r, m):
        for s in (-1, 1):
            P[f"{prefix}{s}"] = C.ellipsoid(f"Prop_Ck{prefix}{s}", col, (r * 0.62, r * 0.35, r), m,
                                            (s * r * 0.36, 0, 0), (0, D(s * 40), 0), outline=0.003, parent=root)

    if item == "sign":
        root = P["root"] = C.empty("Prop_CkSign", col, (hx - 0.78, hy + 0.35, 0.86))
        P["board"] = C.box("Prop_CkBoard", col, (0.42, 0.03, 0.3), white, (0, 0, 0), bevel=0.04, outline=0.005,
                           parent=root)
        P["v"] = C.box("Prop_CkPlusV", col, (0.065, 0.02, 0.2), green, (0, -0.025, 0), bevel=0.008, parent=root)
        P["h"] = C.box("Prop_CkPlusH", col, (0.2, 0.02, 0.065), green, (0, -0.027, 0), bevel=0.008, parent=root)
    elif item == "chart":
        root = P["root"] = C.empty("Prop_CkChartRoot", col, (hx - 0.42, hy + 0.08, 0))
        P["post"] = C.box("Prop_CkPost", col, (0.13, 0.03, 1.15), wood, (0, 0, 0.575), bevel=0.015, outline=0.005,
                          parent=root)
        for k in range(10):
            w = 0.07 if k % 2 == 0 else 0.04
            P[f"mark{k}"] = C.box(f"Prop_CkMark{k}", col, (w, 0.008, 0.012), ink,
                                  (0.062 - w / 2, -0.02, 0.1 + 0.105 * k), parent=root)
        P["slider"] = C.box("Prop_CkSlider", col, (0.24, 0.05, 0.035), green, (0.09, -0.03, 0.9), bevel=0.01,
                            outline=0.004, parent=root)
    elif item == "heart":
        P["root"] = C.empty("Prop_CkHeart", col, (hx - 0.42, hy - 0.1, hz + 0.08))
        heart("lobe", P["root"], 0.12, pink)
    elif item == "breath":
        for k in range(6):
            P[f"puff{k}"] = C.ellipsoid(f"Prop_CkPuff{k}", col, (0.048, 0.034, 0.042), blue, (hx, hy - 0.3, hz),
                                        outline=0.002)
        P["_at"] = (hx, hy, hz)
    else:
        star = P["star"] = S.star("Prop_CkSticker", col, 0.062, 0.016, gold, inner=0.5)
        P["_end"] = (hx + 0.065, hy - 0.205, hz * 0.52)
        star.location = P["_end"]
    return P


def animate(P, t, ctx, spec):
    item = spec.get("item", "sign")
    D = ctx["D"]
    if item == "chart":
        P["slider"].location = (0.09, -0.03, 0.9 + 0.12 * min(1.0, max(0.0, t - 3.2)))
    elif item == "heart":
        beat = max(0.0, math.sin(t * 7.0)) ** 2
        k = 1.0 + 0.22 * beat
        P["root"].scale = (k, k, k)
    elif item == "breath":
        hx, hy, hz = P["_at"]
        for k in range(6):
            ph = (t * 0.6 + k / 6.0) % 1.0
            side = -1 if k % 2 else 1
            P[f"puff{k}"].location = (hx + side * (0.1 + 0.35 * ph), hy - 0.28, hz - 0.1 + 0.08 * math.sin(ph * 6))
            s = 0.4 + 1.0 * math.sin(math.pi * ph)
            P[f"puff{k}"].scale = (s, s, s)
    elif item == "sticker":
        ex, ey, ez = P["_end"]
        k = 1.0 if spec.get("stuck") else min(1.0, max(0.0, (t - 0.8) / 1.6))
        k = k * k * (3 - 2 * k)
        P["star"].location = (ex + 0.4 * (1 - k), ey - 0.08 * (1 - k), ez + 0.5 * (1 - k))
        s = 1.0 + 0.6 * (1 - k)
        P["star"].scale = (s, s, s)
