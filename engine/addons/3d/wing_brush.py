"""Toothbrush at any host's mouth (3D stage prop "wing_brush"; use with action "brush_teeth").
Spec: {"name": "wing_brush", "move": "round", "level": 0.0}
A big blue toothbrush with white bristles and a dot of paste, its head at the mouth and its handle down to the
host's right paw (screen left). move: round (tiny circles) | lr (slow back and forth). level: metres up (+, top
teeth) or down (-, bottom teeth).
"""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    handle = C.mat("Prop_WingBrushHandle", (80, 160, 240), 0.45, 0.25)
    white = C.mat("Prop_WingBrushBristle", (255, 255, 255), 0.5, 0.2, emit=0.15)
    paste = C.mat("Prop_WingBrushPaste", (120, 220, 190), 0.4, 0.2, emit=0.2)
    P = {}
    root = P["root"] = C.empty("Prop_WingBrushRoot", col, (0, 0, 0))      # origin = brush head
    C.limb("Prop_WingBrushHandle", col, (-0.26, -0.01, -0.12), (-0.02, 0, -0.012), 0.019, handle, outline=0.004, parent=root)
    C.box("Prop_WingBrushHead", col, (0.085, 0.035, 0.03), handle, (0.02, 0, -0.008), bevel=0.012, outline=0.004, parent=root)
    C.box("Prop_WingBrushBristles", col, (0.07, 0.03, 0.028), white, (0.024, 0, 0.02), bevel=0.006, outline=0.0025, parent=root)
    for i, (dx, r) in enumerate(((0.005, 0.016), (0.032, 0.019), (0.054, 0.013))):
        C.ellipsoid(f"Prop_WingBrushPaste{i}", col, (r, r, r), paste, (dx, -0.006, 0.042), outline=0.002, parent=root)
    return P


def animate(P, t, ctx, spec):
    hx, hy = ctx["host_xy"]
    x, y, z = hx - 0.02, hy - 0.31, ctx["head_z"] - 0.085 + spec.get("level", 0.0)
    w = 2 * math.pi
    if spec.get("move", "round") == "lr":
        x += 0.055 * math.sin(w * 0.9 * t)
    else:
        x += 0.032 * math.cos(w * 1.4 * t)
        z += 0.026 * math.sin(w * 1.4 * t)
    P["root"].location = (x, y, z)
