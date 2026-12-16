"""Dot the duckling (3D stage prop "duck"). 2D twin: engine/addons/2d/duck.py.

Spec: {"name": "duck", "dx": 0.5, "dy": -0.15, "move": "idle"}
  Stands beside the host at host + (dx, dy) m, ~0.4 m tall, facing the camera, turned a little towards the host.
  move: idle | waddle_in (walks in from the right, arrives by 2.4 s) | hop (little hops, for the host's 'hop')
        | shake (shakes her feathers, drops fly off) | flap (waves her wings).
"""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    bx, by = ctx["host_xy"]
    x0, y0 = bx + spec.get("dx", 0.5), by + spec.get("dy", -0.15)
    yel = C.mat("Prop_DuckYellow", (255, 214, 90), 0.6, 0.15); org = C.mat("Prop_DuckOrange", (255, 150, 60), 0.5, 0.2)
    blk = C.mat("Prop_DuckEye", (40, 30, 50), 0.3, 0.5); wht = C.mat("Prop_DuckShine", (255, 255, 255), 0.3, 0.3, emit=0.5)
    pnk = C.mat("Prop_DuckCheek", (255, 168, 196), 0.6, 0.1)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_DuckRoot", col, (x0, y0, 0))
    body = P["body"] = C.empty("Prop_DuckBody", col, (0, 0, 0), parent=root)
    P["torso"] = C.ellipsoid("Prop_DuckTorso", col, (0.15, 0.18, 0.12), yel, (0, 0, 0.15), seg=20, rings=10, outline=0.005, parent=body)
    P["tail"] = C.ellipsoid("Prop_DuckTail", col, (0.05, 0.06, 0.04), yel, (0, 0.17, 0.21), rot=(D(-35), 0, 0), seg=12, rings=6,
                            outline=0.004, parent=body)
    for s in (-1, 1):
        lr = "LR"[s > 0]
        P["foot" + lr] = C.ellipsoid(f"Prop_DuckFoot{lr}", col, (0.045, 0.06, 0.014), org, (s * 0.06, -0.08, 0.014), seg=12, rings=6,
                                     outline=0.003, parent=root)
        piv = P["wingpiv" + lr] = C.empty(f"Prop_DuckWingPivot{lr}", col, (s * 0.14, 0.0, 0.2), parent=body)
        P["wing" + lr] = C.ellipsoid(f"Prop_DuckWing{lr}", col, (0.03, 0.11, 0.065), yel, (s * 0.01, 0.02, -0.04), seg=12, rings=6,
                                     outline=0.004, parent=piv)
    head = P["head"] = C.empty("Prop_DuckHeadPivot", col, (0, -0.09, 0.25), parent=body)
    P["headball"] = C.ellipsoid("Prop_DuckHead", col, (0.1, 0.095, 0.1), yel, (0, 0, 0.08), seg=20, rings=10, outline=0.005, parent=head)
    P["beak"] = C.ellipsoid("Prop_DuckBeak", col, (0.055, 0.05, 0.02), org, (0, -0.11, 0.06), seg=14, rings=7, outline=0.004, parent=head)
    P["tuft"] = C.ellipsoid("Prop_DuckTuft", col, (0.02, 0.02, 0.04), yel, (0, 0.0, 0.18), rot=(D(-20), 0, 0), seg=8, rings=4,
                            outline=0.003, parent=head)
    for s in (-1, 1):
        lr = "LR"[s > 0]
        P["eye" + lr] = C.ellipsoid(f"Prop_DuckEye{lr}", col, (0.017, 0.01, 0.024), blk, (s * 0.042, -0.088, 0.105), seg=10, rings=5, parent=head)
        P["shine" + lr] = C.ellipsoid(f"Prop_DuckEyeShine{lr}", col, (0.006, 0.004, 0.007), wht, (s * 0.042 + 0.005, -0.097, 0.114),
                                      seg=6, rings=3, parent=head)
        P["cheek" + lr] = C.ellipsoid(f"Prop_DuckCheek{lr}", col, (0.02, 0.008, 0.013), pnk, (s * 0.068, -0.075, 0.06), seg=8, rings=4, parent=head)
    if spec.get("move", "idle") in ("shake", "hop"):
        m = C.mat("Prop_DuckDrop", (150, 205, 250), 0.1, 0.5, emit=0.45)
        for i in range(8):
            d = P[f"drop{i}"] = C.ellipsoid(f"Prop_DuckDrop{i:02}", col, (0.014, 0.014, 0.018), m, seg=8, rings=4)
            d.visible_shadow = False
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]; s_ = math.sin; w = 2 * math.pi; face = -25
    x0, y0, move = P["_x0"], P["_y0"], spec.get("move", "idle")
    x, y, z = x0, y0, 0.0
    rz, ry, hx, wing, blink = face, 0.0, 0.0, 0.0, (t % 2.9) > 2.9 - 0.12
    if move == "waddle_in":
        k = min(1.0, t / 2.4); e = k * k * (3 - 2 * k); x = x0 + 1.3 * (1 - e)
        if k < 1:
            rz = -80 + 12 * s_(w * 2.2 * t); ry = 7 * s_(w * 2.2 * t); z = 0.015 * abs(s_(w * 2.2 * t))
        else:
            kk = min(1.0, (t - 2.4) / 0.4); rz = -80 + (face + 80) * kk; hx = 8 * s_(w * 1.2 * t) * kk
    elif move == "hop":
        z = 0.08 * abs(s_(w * 0.75 * t)); wing = 25 + 20 * s_(w * 3 * t); ry = 4 * s_(w * 0.75 * t)
    elif move == "shake":
        rz = face + 14 * s_(w * 4.5 * t); ry = 8 * s_(w * 4.5 * t + 1); wing = 30 + 15 * s_(w * 6 * t); hx = -6
    elif move == "flap":
        wing = 35 + 30 * s_(w * 2.5 * t); z = 0.015 * abs(s_(w * 1.25 * t)); hx = 5 * s_(w * 1.25 * t)
    else:  # idle: gentle bob and little nods
        z = 0.008 * s_(w * 0.7 * t); hx = 7 * s_(w * 0.9 * t)
    P["root"].location = (x, y, z); P["root"].rotation_euler = (0, 0, D(rz))
    P["body"].rotation_euler = (0, D(ry), 0); P["head"].rotation_euler = (D(hx), 0, 0)
    for sd in (-1, 1):
        P["wingpiv" + "LR"[sd > 0]].rotation_euler = (0, -sd * D(wing), 0)
    for k in ("eyeL", "eyeR", "shineL", "shineR"):
        P[k].scale = (1, 1, 0.15 if blink else 1.0)
    drops = [P[k] for k in sorted(P) if k.startswith("drop")]
    for i, d in enumerate(drops):
        a = i / len(drops) * 2 * math.pi
        ph = ((t * (2.0 if move == "shake" else 1.5) + (i / len(drops) if move == "shake" else 0.02)) % 1)
        if ph < 0.5:
            r = 0.16 + 0.45 * ph; dz = (0.22 if move == "shake" else 0.02) + 1.0 * ph - 2.2 * ph * ph; sc = 1.0 - ph
        else:
            r, dz, sc = 0.16, 0.0, 0.0
        d.location = (x + r * math.cos(a), y - 0.02 + 0.6 * r * math.sin(a), max(0.0, dz)); d.scale = (sc, sc, sc)
