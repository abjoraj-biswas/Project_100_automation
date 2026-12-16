"""Playground slide with turns (3D stage prop "play_slide"). Spec: {"name": "play_slide", "at": [-0.1, 0.1],
"host_keys": [[0, "home"]], "frog_keys": [[0, "front"]]}
A little slide (ladder left, chute going down to the right) with its ladder foot at world "at". keys: [[time_s, place],
...] moves the host / Ribby the frog there from that time (first key = where they start). places: home (host's own
stage spot) | back (waiting spot left of the ladder) | front (foot of the ladder) | top (climbs up) | bottom (slides
down from the top) | off (clear, right of the slide). "frog_keys": [] = no frog."""
import importlib.util
import math
import os

KIND = "prop"
NO_SHADOW = False
H = 0.40                                       # platform height
DUR = {"top": 1.8, "bottom": 1.3}


def _frog_module():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frog.py")
    sp = importlib.util.spec_from_file_location("addon_frog_for_slide", path)
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    X, Y = spec.get("at", [-0.1, 0.1])
    chute = C.mat("Prop_SlideChute", (255, 206, 90), 0.4, 0.35)
    rail = C.mat("Prop_SlideRail", (240, 120, 130), 0.45, 0.3)
    frame = C.mat("Prop_SlideFrame", (110, 170, 235), 0.5, 0.25)
    P = {"_X": X, "_Y": Y}
    for i, y in enumerate((Y - 0.1, Y + 0.1)):
        P[f"side{i}"] = C.limb(f"Prop_SlideLadder{i}", col, (X - 0.07, y, 0.0), (X + 0.04, y, H + 0.1), 0.018, frame,
                               outline=0.003)
        P[f"post{i}"] = C.limb(f"Prop_SlidePost{i}", col, (X + 0.22, y, 0.0), (X + 0.22, y, H + 0.1), 0.018, frame,
                               outline=0.003)
        P[f"hand{i}"] = C.limb(f"Prop_SlideHandle{i}", col, (X + 0.04, y, H + 0.1), (X + 0.22, y, H + 0.1), 0.016,
                               rail, outline=0.003)
    for j in range(4):
        u = (j + 1) / 5.0
        x, z = X - 0.07 + 0.11 * u, (H + 0.1) * u * 0.9
        P[f"rung{j}"] = C.limb(f"Prop_SlideRung{j}", col, (x, Y - 0.1, z), (x, Y + 0.1, z), 0.014, rail, outline=0.002)
    P["deck"] = C.box("Prop_SlideDeck", col, (0.2, 0.22, 0.035), frame, (X + 0.12, Y, H - 0.018), bevel=0.008,
                      outline=0.003)
    x0, z0, x1, z1 = X + 0.21, H, X + 0.74, 0.07
    length, ang = math.hypot(x1 - x0, z0 - z1), math.atan2(z0 - z1, x1 - x0)
    P["chute"] = C.box("Prop_SlideBed", col, (length + 0.02, 0.2, 0.03), chute,
                       ((x0 + x1) / 2, Y, (z0 + z1) / 2 - 0.018), (0, ang, 0), bevel=0.006, outline=0.003)
    P["lip"] = C.box("Prop_SlideLip", col, (0.13, 0.2, 0.03), chute, (x1 + 0.055, Y, z1 - 0.018), bevel=0.006,
                     outline=0.003)
    P["wall"] = C.box("Prop_SlideWall", col, (length + 0.02, 0.025, 0.085), chute,
                      ((x0 + x1) / 2, Y - 0.11, (z0 + z1) / 2 - 0.02), (0, ang, 0), bevel=0.008, outline=0.003)
    P["wallend"] = C.box("Prop_SlideWallEnd", col, (0.13, 0.025, 0.085), chute, (x1 + 0.055, Y - 0.11, z1 - 0.02),
                         bevel=0.008, outline=0.003)
    P["edge"] = C.limb("Prop_SlideEdge", col, (x0, Y + 0.11, z0 + 0.05), (x1, Y + 0.11, z1 + 0.05), 0.022, rail,
                       outline=0.003)
    P["edgeb"] = C.limb("Prop_SlideEdgeEnd", col, (x1, Y + 0.11, z1 + 0.05), (x1 + 0.11, Y + 0.11, z1 + 0.05), 0.022,
                        rail, outline=0.003)
    P["leg"] = C.limb("Prop_SlideFootLeg", col, (x1 + 0.06, Y, 0.0), (x1 + 0.06, Y, z1 - 0.03), 0.022, frame)

    if spec.get("frog_keys", [[0, "front"]]):
        fm = _frog_module()
        fp = fm.build(dict(ctx), {"dx": 0.0, "dy": 0.0})
        P["_fm"], P["_fp"] = fm, fp
        for k, v in fp.items():
            if not k.startswith("_"):
                P["frog_" + k] = v

    obj = ctx["hand"]("L")
    while obj.parent is not None:
        obj = obj.parent
    P["_host"] = obj
    return P


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _spot(name, P, home):
    X, Y = P["_X"], P["_Y"]
    return {"home": home,
            "back": (X - 0.5, Y - 0.34, 0.0),
            "front": (X - 0.12, Y - 0.14, 0.0),
            "top": (X + 0.13, Y - 0.04, H),
            "bottom": (X + 0.76, Y - 0.05, 0.075),
            "off": (X + 0.72, Y - 0.42, 0.0)}.get(name, home)


def _where(keys, t, P, home):
    pos = _spot(keys[0][1], P, home)
    for at, name in keys[1:]:
        if t < at:
            break
        goal = _spot(name, P, home)
        u = max(0.0, min(1.0, (t - at) / DUR.get(name, 0.8)))
        a = pos
        if name == "top":                                   # walk to the ladder, then climb it step by step
            foot = _spot("front", P, home)
            if u < 0.3:
                k = _ease(u / 0.3)
                pos = tuple(a[i] + (foot[i] - a[i]) * k for i in range(3))
            else:
                k = (u - 0.3) / 0.7
                step = (math.floor(k * 4) + _ease(k * 4 % 1.0)) / 4 if k < 1 else 1.0
                pos = tuple(foot[i] + (goal[i] - foot[i]) * step for i in range(3))
        elif name == "bottom":                              # glide down the chute, a little faster as it goes
            lip = (P["_X"] + 0.23, goal[1], H)
            if u < 0.12:
                k = u / 0.12
                pos = tuple(a[i] + (lip[i] - a[i]) * k for i in range(3))
            else:
                k = ((u - 0.12) / 0.88) ** 1.5
                pos = tuple(lip[i] + (goal[i] - lip[i]) * k for i in range(3))
        else:
            k = _ease(u)
            pos = tuple(a[i] + (goal[i] - a[i]) * k for i in range(3))
            pos = (pos[0], pos[1], pos[2] + 0.1 * math.sin(math.pi * u))
    return pos


def animate(P, t, ctx, spec):
    hx, hy = ctx["host_xy"]
    home = (hx, hy, 0.0)
    keys = spec.get("host_keys") or [[0, "home"]]
    pos = _where(keys, t, P, home)
    host = P["_host"]                                       # delta only: the engine's own host animation stays
    host.delta_location = (pos[0] - hx, pos[1] - hy, pos[2])
    host.keyframe_insert("delta_location", frame=int(round(t * ctx["fps"])) + 1)
    if "_fm" in P:
        fkeys = spec.get("frog_keys") or [[0, "front"]]
        P["_fm"].animate(P["_fp"], t, ctx, {"keys": [[0, "sit"]]})
        P["_fp"]["root"].location = _where(fkeys, t, P, _spot("front", P, home))
