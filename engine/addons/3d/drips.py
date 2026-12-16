"""Wet paws (3D stage prop "drips"): blue droplets sitting on both paws and drops dripping down from them
(best with action "show_paws"). 2D twin: engine/addons/2d/drips.py.

Spec: "drips"   (no options)
"""
KIND = "prop"
NO_SHADOW = True


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    m = C.mat("Prop_Drip", (130, 195, 250), 0.1, 0.5, emit=0.45)
    P = {}
    for side in ("L", "R"):
        hand = ctx["hand"](side)
        for i, (dx, dy, dz, r) in enumerate(((-0.022, -0.04, 0.022, 0.018), (0.026, -0.038, -0.004, 0.016), (0.0, -0.042, -0.03, 0.019))):
            b = C.ellipsoid(f"Prop_DripBead.{side}{i}", col, (r, r * 0.7, r * 1.25), m, seg=8, rings=4, outline=0.002)
            b.parent = hand; b.location = (dx, dy, dz)          # rides along with the paw
            P[f"bead{side}{i}"] = b
        P["_hpos" + side] = hand.matrix_world.translation.copy()   # paw position (mid-scene) the drops fall from
        for i in range(3):
            P[f"fall{side}{i}"] = C.ellipsoid(f"Prop_DripFall.{side}{i}", col, (0.018, 0.018, 0.027), m, seg=8, rings=4, outline=0.002)
    return P


def animate(P, t, ctx, spec):
    V = ctx["Vector"]
    for side in ("L", "R"):
        for i in range(3):
            d = P[f"fall{side}{i}"]
            ph = (t * 0.9 + i / 3 + (0.15 if side == "L" else 0)) % 1
            d.location = P["_hpos" + side] + V(((i - 1) * 0.018, -0.03, -0.04 - 0.45 * ph * ph))
            sc = 1.0 if ph < 0.85 else 0.0; d.scale = (sc, sc, sc)
