"""Sharing picnic (3D stage prop "share_picnic"). Spec: {"name": "share_picnic", "bibi_dx": -0.44, "friend_dx": 0.54, "start": "basket", "moves": [[1.0, 0, "friend"]]}
A basket and two plates (pink = host's, blue = friend's) on the floor, with four red apples. start: where all apples begin (basket | bibi | friend | split = two each). moves: [[time_s, apple 0..3, place], ...] the apple hops there in an arc (0.9 s); place: basket | bibi | friend."""
import math

KIND = "prop"
NO_SHADOW = False

SLOTS = [(-0.06, -0.04), (0.06, -0.04), (-0.06, 0.07), (0.06, 0.07)]
ROW = {"bibi": (-0.062, 0.062, -0.185, 0.185), "friend": (-0.185, 0.185, -0.062, 0.062)}


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.04), hy + spec.get("dy", -0.4)
    plates = {"bibi": (hx + spec.get("bibi_dx", -0.58), hy + spec.get("plate_dy", -0.26)),
              "friend": (hx + spec.get("friend_dx", 0.58), hy + spec.get("plate_dy", -0.26))}
    pink = C.mat("Prop_ShareePink", (255, 156, 188), 0.5, 0.25)
    blue = C.mat("Prop_ShareBlue", (140, 190, 255), 0.5, 0.25)
    white = C.mat("Prop_ShareWhite", (252, 250, 255), 0.5, 0.25)
    red = C.mat("Prop_ShareApple", (236, 64, 70), 0.4, 0.35)
    leaf = C.mat("Prop_ShareLeaf", (96, 184, 96), 0.6, 0.15)
    stem = C.mat("Prop_ShareStem", (130, 90, 60), 0.7, 0.1)
    wicker = C.mat("Prop_ShareWicker", (212, 158, 96), 0.7, 0.1)
    P = {"_plates": plates, "_basket": (x0, y0)}
    for name, m in (("bibi", pink), ("friend", blue)):
        px, py = plates[name]
        P[name] = C.cylinder(f"Prop_SharePlate_{name}", col, 0.255, 0.018, m, (px, py, 0.01), seg=40, outline=0.004)
        P[name + "_in"] = C.cylinder(f"Prop_SharePlateIn_{name}", col, 0.215, 0.006, white, (px, py, 0.022), seg=40)
    P["basket"] = C.cylinder("Prop_ShareBasket", col, 0.1, 0.085, wicker, (x0, y0, 0.045), seg=32, r2=0.135, outline=0.004)
    P["rim"] = C.torus("Prop_ShareRim", col, 0.135, 0.014, wicker, (x0, y0, 0.088))
    for i in range(4):
        root = P[f"apple{i}"] = C.empty(f"Prop_ShareAppleRoot{i}", col, (x0, y0, 0.1))
        C_ = C.ellipsoid(f"Prop_ShareAppleBody{i}", col, (0.056, 0.052, 0.054), red, (0, 0, 0), outline=0.004, parent=root)
        P[f"body{i}"] = C_
        P[f"stem{i}"] = C.cylinder(f"Prop_ShareAppleStem{i}", col, 0.007, 0.035, stem, (0, 0, 0.062), parent=root)
        P[f"leaf{i}"] = C.ellipsoid(f"Prop_ShareAppleLeaf{i}", col, (0.025, 0.007, 0.012), leaf, (0.022, 0, 0.068), (0, D(-25), 0),
                                    outline=0.002, parent=root)
        P[f"shine{i}"] = C.ellipsoid(f"Prop_ShareAppleShine{i}", col, (0.011, 0.004, 0.015), white, (-0.022, -0.05, 0.016), parent=root)
    return P


def _spot(P, place, i):
    if place == "basket":
        x0, y0 = P["_basket"]
        dx, dy = SLOTS[i]
        return (x0 + dx * 0.95, y0 + dy * 0.8, 0.12 + (0.04 if i > 1 else 0.0))
    px, py = P["_plates"][place]
    return (px + ROW[place][i], py, 0.09)


def animate(P, t, ctx, spec):
    start = spec.get("start", "basket")
    moves = sorted(spec.get("moves", []), key=lambda m: m[0])
    for i in range(4):
        place = ("bibi" if i < 2 else "friend") if start == "split" else start
        pos = _spot(P, place, i)
        for mt, who, to in moves:
            if who != i or t < mt:
                continue
            k = min(1.0, (t - mt) / 0.9)
            e = k * k * (3 - 2 * k)
            b = _spot(P, to, i)
            pos = tuple(pos[j] + (b[j] - pos[j]) * e for j in range(3))
            pos = (pos[0], pos[1], pos[2] + 0.3 * math.sin(math.pi * k))
        P[f"apple{i}"].location = pos
        P[f"apple{i}"].scale = (1.18, 1.18, 1.18)
        P[f"apple{i}"].rotation_euler = (0, 0.06 * math.sin(t * 2.0 + i), 0)
