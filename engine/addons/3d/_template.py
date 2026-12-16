"""TEMPLATE for a 3D add-on: a stage PROP / side character (this file) or a host ACTION (see the bottom).
Copy to engine/addons/3d/<name>.py. The file name IS the stage name: snail.py -> "props": [{"name": "snail", ...}].
engine/blender_render.py loads every file here automatically (files starting with "_" are skipped).
Make the 2D twin too (engine/addons/2d/<name>.py) so the 2D backup shows the same thing.
If this file has an error, only scenes that use it fail (they fall back to 2D); see .work/blender/s<id>_*/blender.log.

World: metres, Z up, floor at z=0. The camera looks along +Y, so -Y is TOWARDS the camera ("in front").
Hosts are ~0.55-0.6 m to the head centre; a small friend is ~0.3-0.45 m tall. Never touch set objects or .blend files.

ctx (given to build and animate):
  C, S        common.py / shapes.py builders:   C.mat(name, rgb, rough=0.6, spec=0.2, metal=0.0, emit=0.0)
              C.ellipsoid(name, coll, (rx, ry, rz), mat, loc, rot, seg=20, rings=10, outline=0.0, parent=None)
              C.box(name, coll, (sx, sy, sz) full size, mat, loc, rot, bevel=0.0, outline=0.0, parent=None)
              C.cylinder(name, coll, r, depth, mat, loc, rot, seg=16, r2=None, outline=0.0, parent=None)   (axis = Z)
              C.limb(name, coll, a, b, r, mat, outline=0.0, parent=None)   capsule from point a to b
              C.torus(...), C.empty(name, coll, loc, parent=None), S.star(name, coll, r, depth, mat, inner=0.5, ...),
              S.along(name, coll, a, b, r, mat, kind="ellipsoid"), S.tube(name, coll, pts, radii, mat)
              outline=0.003-0.005 draws the black cartoon outline (INK) like the hosts; use it on main shapes.
  coll        the collection to put objects in        D(deg) -> radians       Vector     bpy
  n, fps      frames in the scene (frame f is time (f-1)/fps)
  host_xy     (x, y) of the host's feet              host_rot   host facing (deg, 0 = towards camera)
  hand(side)  the host's paw object, side "L"/"R" (parent things to it to hold them)
  hands_mid   world point between the paws (mid-scene)     head_z   host head-centre height (m)
Materials: soft pastel RGB 0-255, rough 0.5-0.7; emit 0.3-1.5 only for glowing things (sparkles, drops, stars).
Name every object "Prop_<Name>..." so it never clashes with set objects.
"""
import math

KIND = "prop"        # "prop" (this template) or "action" (see bottom)
NO_SHADOW = False    # True for light, airy things (drops, sparkles): their shadows look like dirt


def build(ctx, spec):
    """Create the objects once. Return a dict: name -> object. The engine keyframes location / rotation / scale of
    every object in it on every frame after calling animate(). Keys starting with "_" hold your own data."""
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.5), hy + spec.get("dy", -0.15)     # beside the host, a bit in front
    shell = C.mat("Prop_SnailShell", (255, 176, 120), 0.6, 0.15)
    skin = C.mat("Prop_SnailSkin", (190, 226, 150), 0.6, 0.1)
    eye = C.mat("Prop_SnailEye", (40, 30, 50), 0.3, 0.5)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_SnailRoot", col, (x0, y0, 0))     # move/turn the root, parts follow
    P["foot"] = C.ellipsoid("Prop_SnailFoot", col, (0.16, 0.06, 0.035), skin, (0, 0, 0.035), outline=0.004, parent=root)
    P["shell"] = C.ellipsoid("Prop_SnailShell", col, (0.09, 0.05, 0.09), shell, (0.03, 0.01, 0.12), outline=0.004, parent=root)
    head = P["head"] = C.empty("Prop_SnailHeadPivot", col, (-0.13, 0, 0.06), parent=root)
    P["headball"] = C.ellipsoid("Prop_SnailHead", col, (0.045, 0.04, 0.045), skin, (0, 0, 0.03), outline=0.004, parent=head)
    for s in (-1, 1):
        P[f"eye{s}"] = C.ellipsoid(f"Prop_SnailEye{s}", col, (0.008, 0.005, 0.011), eye, (s * 0.018, -0.04, 0.045), parent=head)
    return P


def animate(P, t, ctx, spec):
    """Set positions / rotations / scales for time t (seconds). Called for every frame; keep it smooth (sin, ease).
    spec options (like "move") pick the motion. Blink: scale eyes' Z to ~0.15 when (t % 3.3) > 3.3 - 0.13."""
    D = ctx["D"]
    move = spec.get("move", "idle")
    x = P["_x0"] - (0.25 * min(1.0, t / 4.0) if move == "crawl_in" else 0.0)
    P["root"].location = (x, P["_y0"], 0.0)
    P["root"].rotation_euler = (0, 0, D(-20))                       # turned a little towards the camera/host
    P["head"].rotation_euler = (D(6 * math.sin(t * 2.0)), 0, 0)     # gentle nod
    blink = (t % 3.3) > 3.3 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)


# ---------------------------------------------------------------- ACTION add-on (a new host pose)
# A separate file, e.g. engine/addons/3d/jump_rope.py, used as "host": {"action": "jump_rope"}. Contents:
#
#   KIND = "action"
#   import math
#   def pose(t, p, arm):
#       """p = the default pose dict (gentle idle head sway and bob), change it and return it:
#            p["armL"], p["armR"] = arm(fwd, out, inw)  degrees: fwd swings the arm forward/up (90 = pointing ahead),
#                                    out raises it sideways (90 = horizontal, 160 = up), inw swings a forward arm inwards
#            p["head"] = (tilt_down, roll, turn) degrees      p["bob"] = metres up     p["ear"] = ear wiggle degrees"""
#       w = 2 * math.pi
#       p["armL"] = arm(40 + 30 * math.sin(w * t), 20, 0); p["armR"] = arm(40 - 30 * math.sin(w * t), 20, 0)
#       p["bob"] = 0.05 * abs(math.sin(w * t))
#       return p
#
# Works for every host (they share one rig). Rest arms are arm(4, 8, 0); "wave" is arm(10, 150 +/- 15);
# "show_paws" is arm(105, 10, 12) on both sides; "cheer" is arm(15, 140 +/- 12) on both sides.
