"""Smiling litter bin with rubbish to put in it (3D stage prop "litter_bin"). Spec: {"name": "litter_bin",
"dx": 0.55, "dy": -0.08, "items": [["paper", -0.3, 2.0]]}
A friendly open green bin (~0.38 m tall) on the floor at host + (dx, dy) m. items: [kind, x_m, go_s]; kind: paper |
banana | juice. Each lies on the floor at host x + x_m, in front. At go_s it floats up in front of the host's paws,
then arcs into the bin (about 2.2 s in all) and the bin does a happy wiggle. go_s null = stays on the floor. Thrown litter ends poking out of the top of the bin.
Optional "front": how far in front of the host the litter lies (m, default 0.34); "bin": false = litter only.
"fallen": true = the litter lies tipped over, as if dropped. "hold": true = at go_s the litter is lifted into the host's
paws and stays there (pair with action "pick_up", go_s 1.3)."""
import math

KIND = "prop"
NO_SHADOW = False

LIFT, HOLD, DROP = 0.7, 0.3, 0.7
FALLEN = {"paper": (-72, 0.1), "juice": (90, 0.075), "banana": (25, 0.02)}     # roll (deg), height off the floor


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.55), hy + spec.get("dy", -0.08)
    green = C.mat("Prop_BinGreen", (120, 205, 140), 0.6, 0.15)
    rim = C.mat("Prop_BinRim", (80, 170, 110), 0.55, 0.2)
    hole = C.mat("Prop_BinHole", (55, 110, 80), 0.8, 0.05)
    ink = C.mat("Prop_BinInk", (40, 30, 50), 0.3, 0.5)
    pink = C.mat("Prop_BinPink", (255, 150, 170), 0.6, 0.1)
    white = C.mat("Prop_BinPaper", (250, 250, 245), 0.7, 0.1)
    yellow = C.mat("Prop_BinBanana", (255, 218, 70), 0.55, 0.2)
    tip = C.mat("Prop_BinBananaTip", (150, 110, 60), 0.6, 0.1)
    orange = C.mat("Prop_BinJuice", (255, 160, 70), 0.55, 0.2)
    blue = C.mat("Prop_BinPaperRule", (70, 140, 220), 0.7, 0.1)
    fold = C.mat("Prop_BinPaperFold", (185, 200, 220), 0.7, 0.1)
    P = {"_x0": x0, "_y0": y0, "_hx": hx, "_hy": hy}
    root = P["root"] = C.empty("Prop_BinRoot", col, (x0, y0, 0))
    P["body"] = C.cylinder("Prop_BinBody", col, 0.14, 0.34, green, (0, 0, 0.17), seg=24, r2=0.175, outline=0.005,
                           parent=root)
    P["rim"] = C.cylinder("Prop_BinRimRing", col, 0.19, 0.04, rim, (0, 0, 0.355), seg=24, outline=0.005, parent=root)
    P["hole"] = C.cylinder("Prop_BinHoleDisc", col, 0.155, 0.006, hole, (0, 0, 0.378), seg=24, parent=root)
    for s in (-1, 1):
        P[f"eye{s}"] = C.ellipsoid(f"Prop_BinEye{s}", col, (0.022, 0.012, 0.03), ink, (s * 0.055, -0.17, 0.23),
                                   parent=root)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_BinShine{s}", col, (0.007, 0.004, 0.008), white,
                                     (s * 0.055 + 0.008, -0.183, 0.241), parent=root)
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_BinCheek{s}", col, (0.028, 0.008, 0.018), pink, (s * 0.095, -0.155, 0.17),
                                     parent=root)
    for k in range(7):                                                      # curved smile
        a = math.radians(210 + k * 20)
        P[f"smile{k}"] = C.ellipsoid(f"Prop_BinSmile{k}", col, (0.011, 0.007, 0.009), ink,
                                     (0.05 * math.cos(a), -0.165, 0.17 + 0.04 * math.sin(a)), parent=root)
    items = []
    for i, (kind, x_m, go) in enumerate(spec.get("items") or []):
        key = f"item{i}"
        e = P[key] = C.empty(f"Prop_Litter{i}", col, (hx + x_m, hy - 0.3, 0.0))
        n = f"Prop_Litter{i}"
        if kind == "banana":
            for j, ang in enumerate((-60, 0, 60)):
                a = math.radians(ang)
                P[f"{key}_p{j}"] = C.limb(f"{n}Peel{j}", col, (0, 0, 0.09),
                                          (0.09 * math.sin(a), -0.02 * j, 0.09 - 0.075 * math.cos(a)), 0.024, yellow,
                                          outline=0.004, parent=e)
            P[f"{key}_t"] = C.ellipsoid(f"{n}Tip", col, (0.02, 0.02, 0.03), tip, (0, 0, 0.115), outline=0.003, parent=e)
        elif kind == "juice":
            P[f"{key}_b"] = C.box(f"{n}Box", col, (0.1, 0.07, 0.14), orange, (0, 0, 0.07), bevel=0.01, outline=0.004,
                                  parent=e)
            P[f"{key}_l"] = C.ellipsoid(f"{n}Label", col, (0.032, 0.008, 0.032), yellow, (0, -0.038, 0.065), parent=e)
            P[f"{key}_s"] = C.limb(f"{n}Straw", col, (0.02, 0, 0.14), (0.045, 0, 0.2), 0.008, white, outline=0.003,
                                   parent=e)
        else:                                                               # a flat lined sheet, one corner folded
            P[f"{key}_s"] = C.box(f"{n}Sheet", col, (0.14, 0.016, 0.17), white, (0, 0, 0.09), bevel=0.004,
                                  outline=0.006, parent=e)
            for j in range(4):
                P[f"{key}_r{j}"] = C.box(f"{n}Rule{j}", col, (0.1, 0.006, 0.01), blue, (-0.004, -0.011, 0.045 + j * 0.03),
                                         parent=e)
            P[f"{key}_f"] = C.box(f"{n}Fold", col, (0.038, 0.008, 0.038), fold, (0.05, -0.012, 0.154), outline=0.003,
                                  parent=e)
        items.append((key, hx + x_m, go))
        P[f"_fall_{key}"] = FALLEN.get(kind, (0, 0.0)) if spec.get("fallen") else (0, 0.0)
    P["_hold"] = spec.get("hold", False)
    P["_items"] = items
    P["_front"] = spec.get("front", 0.34)
    if not spec.get("bin", True):
        for k, o in list(P.items()):
            if k in ("body", "rim", "hole") or k.startswith(("eye", "shine", "cheek", "smile")):
                o.hide_viewport = o.hide_render = True
    return P


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def animate(P, t, ctx, spec):
    hx, hy = P["_hx"], P["_hy"]
    x0, y0 = P["_x0"], P["_y0"]
    wiggle = 0.0
    for key, fx, go in P["_items"]:
        roll, rest_z = P[f"_fall_{key}"]
        pos, size = (fx, hy - P["_front"], rest_z), 1.45
        if P["_hold"] and go is not None and t > go:
            k = _ease((t - go) / 0.6)
            pos = tuple(a + (b - a) * k for a, b in zip(pos, (hx, hy - 0.34, 0.2)))
            roll *= 1 - k
        elif go is not None and t > go:
            u = t - go
            mid = (hx, hy - 0.3, 0.22)
            if u < LIFT + HOLD:
                k = _ease(u / LIFT)
                pos = tuple(a + (b - a) * k for a, b in zip(pos, mid))
                size = 1.45 - 0.15 * k
            else:
                k = _ease((u - LIFT - HOLD) / DROP)
                end = (x0, y0, 0.4)
                pos = tuple(a + (b - a) * k for a, b in zip(mid, end))
                pos = (pos[0], pos[1], pos[2] + 0.22 * math.sin(math.pi * k))
                size = 1.3 - 0.2 * k
                if k >= 1.0:
                    after = u - LIFT - HOLD - DROP
                    if after < 0.9:
                        wiggle = math.sin(after * 14) * (1 - after / 0.9)
        P[key].location = pos
        P[key].scale = (size, size, size)
        P[key].rotation_euler = (0, ctx["D"](roll), 0)
    P["root"].location = (x0, y0, 0.0)
    P["root"].rotation_euler = (0, ctx["D"](5 * wiggle), 0)
    P["root"].scale = (1.18, 1.18, 1.18 + 0.06 * abs(wiggle))
    blink = (t % 3.3) > 3.3 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)
