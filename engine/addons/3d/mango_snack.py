"""Mango snack (3D stage prop "mango_snack"). Spec: {"name": "mango_snack", "dx": -0.44, "dy": -0.14, "keys": [[0, "plate"]]}
A little round table with a whole mango and a plate of soft mango cubes at host + (dx, dy) m, plus one tasting cube. keys: [[time_s, place], ...] moves the tasting cube there (0.8 s): plate | show (held up beside the face) | nose | lick (at the mouth) | mouth (goes into the mouth, then disappears)."""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", -0.44), hy + spec.get("dy", -0.14)
    wood = C.mat("Prop_MangoWood", (214, 164, 112), 0.65, 0.15)
    plate = C.mat("Prop_MangoPlate", (168, 206, 255), 0.45, 0.3)
    rim = C.mat("Prop_MangoPlateIn", (250, 250, 255), 0.5, 0.3)
    mango = C.mat("Prop_MangoCube", (255, 180, 36), 0.5, 0.25)
    skin = C.mat("Prop_MangoSkin", (255, 150, 60), 0.5, 0.25)
    leaf = C.mat("Prop_MangoLeaf", (96, 184, 96), 0.6, 0.15)
    P = {"_x0": x0, "_y0": y0, "_hx": hx, "_hy": hy}
    P["base"] = C.cylinder("Prop_MangoBase", col, 0.09, 0.025, wood, (x0, y0, 0.013), seg=24, outline=0.004)
    P["leg"] = C.cylinder("Prop_MangoLeg", col, 0.028, 0.2, wood, (x0, y0, 0.12), outline=0.004)
    P["top"] = C.cylinder("Prop_MangoTop", col, 0.18, 0.03, wood, (x0, y0, 0.23), seg=32, outline=0.004)
    P["plate"] = C.cylinder("Prop_MangoPlateRim", col, 0.13, 0.016, plate, (x0 + 0.025, y0 - 0.02, 0.255), seg=32, outline=0.003)
    P["inner"] = C.cylinder("Prop_MangoPlateMid", col, 0.1, 0.004, rim, (x0 + 0.025, y0 - 0.02, 0.266), seg=32)
    for i, (dx, dy, dz, a) in enumerate([(-0.03, -0.05, 0, 15), (0.055, -0.045, 0, -20), (0.095, 0.02, 0, 35), (0.02, 0.01, 0, -8)]):
        P[f"cube{i}"] = C.box(f"Prop_MangoPiece{i}", col, (0.05, 0.05, 0.045), mango, (x0 + dx, y0 + dy, 0.29 + dz), (0, 0, D(a)),
                              bevel=0.01, outline=0.0035)
    P["fruit"] = C.ellipsoid("Prop_MangoFruit", col, (0.065, 0.058, 0.085), skin, (x0 - 0.095, y0 + 0.05, 0.33), (0, D(-28), 0), outline=0.004)
    P["leaf"] = C.ellipsoid("Prop_MangoFruitLeaf", col, (0.045, 0.012, 0.022), leaf, (x0 - 0.1, y0 + 0.04, 0.43), (0, D(24), 0), outline=0.003)
    P["piece"] = C.box("Prop_MangoTaste", col, (0.09, 0.09, 0.09), mango, (x0, y0 - 0.06, 0.31), bevel=0.02, outline=0.004)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    hx, hy, hz = P["_hx"], P["_hy"], ctx["head_z"]
    places = {"plate": (P["_x0"] + 0.025, P["_y0"] - 0.1, 0.305),
              "show": (hx - 0.23, hy - 0.3, hz - 0.1),
              "nose": (hx - 0.03, hy - 0.31, hz - 0.095),
              "lick": (hx - 0.025, hy - 0.3, hz - 0.15),
              "mouth": (hx, hy - 0.25, hz - 0.12)}
    keys = spec.get("keys", [[0, "plate"]])
    pos, scale, prev = places[keys[0][1]], 1.0, places[keys[0][1]]
    for kt, name in keys:
        if t < kt:
            break
        k = min(1.0, (t - kt) / 0.8)
        e = k * k * (3 - 2 * k)
        a, b = prev, places[name]
        pos = tuple(a[i] + (b[i] - a[i]) * e for i in range(3))
        pos = (pos[0], pos[1], pos[2] + 0.07 * math.sin(math.pi * k))
        scale = max(0.0, 1 - max(0.0, t - kt - 0.9) / 0.35) if name == "mouth" else 1.0
        prev = b
    P["piece"].location = (pos[0], pos[1], pos[2] + 0.004 * math.sin(t * 3))
    P["piece"].rotation_euler = (D(8), 0, D(22 + 6 * math.sin(t * 1.5)))
    P["piece"].scale = (scale, scale, scale)
