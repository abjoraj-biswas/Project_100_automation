"""Biscuit the puppy (3D stage prop "puppy"). 2D twin: engine/addons/2d/puppy.py.

Spec: {"name": "puppy", "dx": -0.55, "dy": -0.12, "move": "idle"}
  Sits beside the host at host + (dx, dy) m, ~0.4 m tall, facing the camera.
  move: idle | trot_in (trots in from the side, arrives by 2.4 s) | hop (happy hops) | wag (fast tail wag, head tilts).
"""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    bx, by = ctx["host_xy"]
    x0, y0 = bx + spec.get("dx", -0.55), by + spec.get("dy", -0.12)
    tan = C.mat("Prop_PupTan", (232, 176, 112), 0.6, 0.12); brn = C.mat("Prop_PupBrown", (164, 108, 74), 0.6, 0.1)
    crm = C.mat("Prop_PupCream", (255, 236, 208), 0.6, 0.1); blk = C.mat("Prop_PupEye", (40, 30, 50), 0.3, 0.5)
    wht = C.mat("Prop_PupShine", (255, 255, 255), 0.3, 0.3, emit=0.5); pnk = C.mat("Prop_PupTongue", (255, 130, 156), 0.6, 0.1)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_PupRoot", col, (x0, y0, 0))
    P["torso"] = C.ellipsoid("Prop_PupTorso", col, (0.11, 0.11, 0.12), tan, (0, 0.03, 0.13), outline=0.005, parent=root)
    P["belly"] = C.ellipsoid("Prop_PupBelly", col, (0.065, 0.03, 0.08), crm, (0, -0.07, 0.12), parent=root)
    for s in (-1, 1):
        lr = "LR"[s > 0]
        P["paw" + lr] = C.ellipsoid(f"Prop_PupPaw{lr}", col, (0.04, 0.055, 0.03), crm, (s * 0.055, -0.09, 0.03), outline=0.004, parent=root)
    tail = P["tail"] = C.empty("Prop_PupTailPivot", col, (0.08, 0.07, 0.13), parent=root)
    P["tailtip"] = C.ellipsoid("Prop_PupTail", col, (0.028, 0.028, 0.08), brn, (0.03, 0, 0.06), rot=(0, D(28), 0), outline=0.004, parent=tail)
    head = P["head"] = C.empty("Prop_PupHeadPivot", col, (0, -0.02, 0.24), parent=root)
    P["headball"] = C.ellipsoid("Prop_PupHead", col, (0.12, 0.105, 0.11), tan, (0, 0, 0.07), outline=0.005, parent=head)
    P["muzzle"] = C.ellipsoid("Prop_PupMuzzle", col, (0.058, 0.045, 0.038), crm, (0, -0.095, 0.04), outline=0.003, parent=head)
    P["nose"] = C.ellipsoid("Prop_PupNose", col, (0.022, 0.015, 0.016), blk, (0, -0.14, 0.057), parent=head)
    P["tongue"] = C.ellipsoid("Prop_PupTongueTip", col, (0.019, 0.012, 0.027), pnk, (0, -0.12, 0.0), outline=0.002, parent=head)
    for s in (-1, 1):
        lr = "LR"[s > 0]
        P["ear" + lr] = C.ellipsoid(f"Prop_PupEar{lr}", col, (0.042, 0.03, 0.085), brn, (s * 0.12, 0.0, 0.08), rot=(0, D(-s * 18), 0),
                                    outline=0.004, parent=head)
        P["eye" + lr] = C.ellipsoid(f"Prop_PupEye{lr}", col, (0.017, 0.011, 0.023), blk, (s * 0.045, -0.098, 0.095), parent=head)
        P["shine" + lr] = C.ellipsoid(f"Prop_PupShine{lr}", col, (0.006, 0.004, 0.007), wht, (s * 0.045 + 0.005, -0.109, 0.104), parent=head)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]; w = 2 * math.pi
    x, y, z, move = P["_x0"], P["_y0"], 0.0, spec.get("move", "idle")
    wag, tilt = 18 * math.sin(w * 1.5 * t), 5 * math.sin(w * 0.4 * t)
    if move == "trot_in":
        k = min(1.0, t / 2.4); e = k * k * (3 - 2 * k)
        hx0 = ctx["host_xy"][0]; walk = ctx["host_offset"](1e9)[0]
        if abs(walk) > 0.1:      # the host walks: the puppy trots the same way and stays ahead (it leads, never behind)
            d = 1 if walk > 0 else -1
            x -= d * 0.8 * (1 - e)
            hx = hx0 + ctx["host_offset"](t)[0]
            x = max(x, hx + 0.42) if d > 0 else min(x, hx - 0.42)
        else:                    # comes in from its own outer side (never through the host)
            x += (1 if x >= hx0 else -1) * 0.8 * (1 - e)
        if k < 1:
            z = 0.05 * abs(math.sin(w * 1.8 * t))
        wag = 28 * math.sin(w * 2.5 * t)
    elif move == "hop":
        z = 0.08 * abs(math.sin(w * 0.75 * t)); wag = 30 * math.sin(w * 2.5 * t)
    elif move == "wag":
        wag = 32 * math.sin(w * 2.5 * t); tilt = 12 * math.sin(w * 0.5 * t)
    P["root"].location = (x, y, z); P["root"].rotation_euler = (0, 0, D(18))
    P["tail"].rotation_euler = (0, D(wag), 0); P["head"].rotation_euler = (0, D(tilt), 0)
    blink = (t % 3.1) > 3.1 - 0.12
    for k in ("eyeL", "eyeR", "shineL", "shineR"):
        P[k].scale = (1, 1, 0.15 if blink else 1.0)
