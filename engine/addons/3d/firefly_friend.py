"""Pim, a little firefly friend (3D stage prop "firefly_friend"). Spec: {"name": "firefly_friend", "dx": 0.52, "dy": -0.12, "z": 0.6, "hold": "none", "move": "float", "eyes": "awake", "size": 1.0}
A round firefly with a friendly face, soft wings and a glowing tail (~0.25 m) at host + (dx, dy) m, body height z m. hold (hangs under Pim): none | lemon | lantern (unlit) | lit (glowing lantern; "light_at": seconds it lights up). move: float | fly_in (drifts in from the right, arrives by 4 s) | leave (drifts slowly up and away) | still. eyes: awake | shy | asleep."""
import math

KIND = "prop"
NO_SHADOW = True


def _ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def build(ctx, spec):
    C, S, col = ctx["C"], ctx["S"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0, z0 = hx + spec.get("dx", 0.52), hy + spec.get("dy", -0.12), spec.get("z", 0.6)
    body = C.mat("Prop_PimBody", (150, 130, 200), 0.6, 0.15, emit=0.12)
    face = C.mat("Prop_PimFace", (255, 224, 196), 0.6, 0.1, emit=0.15)
    wing = C.mat("Prop_PimWing", (214, 236, 255), 0.4, 0.2, emit=0.35)
    tail = C.mat("Prop_PimTail", (255, 232, 110), 0.5, 0.1, emit=1.3)
    ink = C.mat("Prop_PimInk", (60, 45, 70), 0.4, 0.2)
    white = C.mat("Prop_PimShine", (255, 255, 255), 0.4, 0.2, emit=0.8)
    pink = C.mat("Prop_PimCheek", (255, 150, 165), 0.7, 0.05, emit=0.2)
    P = {"_x0": x0, "_y0": y0, "_z0": z0}
    root = P["root"] = C.empty("Prop_PimRoot", col, (x0, y0, z0))
    P["tail"] = C.ellipsoid("Prop_PimTailBulb", col, (0.065, 0.055, 0.06), tail, (0.065, 0.02, -0.055), outline=0.004, parent=root)
    P["body"] = C.ellipsoid("Prop_PimBodyBall", col, (0.07, 0.06, 0.075), body, (0, 0.01, -0.03), outline=0.004, parent=root)
    P["head"] = C.ellipsoid("Prop_PimHead", col, (0.085, 0.07, 0.078), face, (0, -0.01, 0.07), seg=28, rings=16, outline=0.004, parent=root)
    for s in (-1, 1):
        w = P[f"wing{s}"] = C.empty(f"Prop_PimWingPivot{s}", col, (s * 0.05, 0.05, 0.0), parent=root)
        P[f"wingshape{s}"] = C.ellipsoid(f"Prop_PimWingShape{s}", col, (0.085, 0.008, 0.048), wing, (s * 0.075, 0, 0.025), (0, ctx["D"](-s * 22), 0), outline=0.003, parent=w)
        a = S.tube(f"Prop_PimFeeler{s}", col, [(s * 0.03, -0.01, 0.138), (s * 0.05, -0.01, 0.18), (s * 0.075, -0.01, 0.19)], [0.005, 0.005, 0.005], ink)
        a.parent = root
        P[f"feeler{s}"] = a
        P[f"knob{s}"] = C.ellipsoid(f"Prop_PimKnob{s}", col, (0.014, 0.014, 0.014), tail, (s * 0.078, -0.01, 0.192), parent=root)
        P[f"eye{s}"] = C.ellipsoid(f"Prop_PimEye{s}", col, (0.012, 0.006, 0.017), ink, (s * 0.032, -0.08, 0.08), parent=root)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_PimEyeShine{s}", col, (0.0045, 0.003, 0.0055), white, (s * 0.032 + 0.004, -0.087, 0.087), parent=root)
        arc = [(s * 0.032 - 0.017, -0.081, 0.084), (s * 0.032, -0.083, 0.07), (s * 0.032 + 0.017, -0.081, 0.084)]
        P[f"lid{s}"] = S.tube(f"Prop_PimLid{s}", col, arc, [0.0045, 0.005, 0.0045], ink)
        P[f"lid{s}"].parent = root
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_PimCheek{s}", col, (0.016, 0.005, 0.011), pink, (s * 0.054, -0.07, 0.052), parent=root)
    P["smile"] = S.tube("Prop_PimSmile", col, [(-0.02, -0.079, 0.045), (0, -0.081, 0.033), (0.02, -0.079, 0.045)], [0.0045, 0.005, 0.0045], ink)
    P["smile"].parent = root

    hold = spec.get("hold", "none")
    if hold != "none":
        item = P["item"] = C.empty("Prop_PimItem", col, (0, -0.04, -0.2), parent=root)
        P["string"] = C.limb("Prop_PimString", col, (0, 0, 0.14), (0, 0, 0.06), 0.004, ink, parent=item)
        if hold == "lemon":
            lemon = C.mat("Prop_PimLemon", (255, 226, 60), 0.5, 0.2, emit=0.2)
            leaf = C.mat("Prop_PimLeaf", (110, 190, 100), 0.6, 0.1, emit=0.15)
            P["lemon"] = C.ellipsoid("Prop_PimLemonBall", col, (0.11, 0.08, 0.08), lemon, (0, 0, -0.01), seg=28, rings=16, outline=0.005, parent=item)
            for s in (-1, 1):
                P[f"tip{s}"] = C.ellipsoid(f"Prop_PimLemonTip{s}", col, (0.025, 0.022, 0.022), lemon, (s * 0.11, 0, -0.01), outline=0.003, parent=item)
            P["leaf"] = C.ellipsoid("Prop_PimLemonLeaf", col, (0.045, 0.012, 0.022), leaf, (0.045, -0.02, 0.075), (0, ctx["D"](-25), 0), outline=0.003, parent=item)
        else:
            paper = C.mat("Prop_PimPaper", (214, 196, 150), 0.7, 0.05, emit=0.1)
            rim = C.mat("Prop_PimRim", (150, 90, 170), 0.6, 0.1, emit=0.15)
            P["_paper"] = paper
            P["lamp"] = C.ellipsoid("Prop_PimLantern", col, (0.09, 0.08, 0.095), paper, (0, 0, -0.04), seg=28, rings=16, outline=0.005, parent=item)
            for k, z in enumerate((0.055, -0.133)):
                P[f"rim{k}"] = C.cylinder(f"Prop_PimLanternRim{k}", col, 0.04, 0.022, rim, (0, 0, z), outline=0.003, parent=item)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    move = spec.get("move", "float")
    size = spec.get("size", 1.0)
    x, y, z = P["_x0"], P["_y0"], P["_z0"]
    z += 0.0 if move == "still" else 0.018 * math.sin(t * 1.5)
    if move == "fly_in":
        k = 1.0 - _ease(t / 4.0)
        x += 0.65 * k
        z += 0.18 * k + 0.03 * math.sin(t * 2.6) * k
    elif move == "leave":
        k = _ease(t / 10.0)
        x += 0.18 * k
        z += 0.22 * k
    P["root"].location = (x, y, z)
    P["root"].rotation_euler = (0, D(4 * math.sin(t * 0.9)), 0)
    P["root"].scale = (size, size, size)
    eyes = spec.get("eyes", "awake")
    shut = eyes == "asleep"
    blink = (t % 3.6) > 3.6 - 0.14
    for s in (-1, 1):
        P[f"wing{s}"].rotation_euler = (0, D(s * 9 * math.sin(t * (3.0 if shut else 7.0))), 0)
        P[f"eye{s}"].scale = (0, 0, 0) if shut else (1, 1, 0.15 if blink else (0.75 if eyes == "shy" else 1.0))
        P[f"shine{s}"].scale = (0, 0, 0) if shut or blink else (1, 1, 1)
        P[f"lid{s}"].scale = (1, 1, 1) if shut else (0, 0, 0)
        P[f"cheek{s}"].scale = (1.5, 1, 1.5) if eyes == "shy" else (1, 1, 1)
    pulse = 1.0 + 0.06 * math.sin(t * 1.4)
    P["tail"].scale = (pulse, pulse, pulse)
    if "item" in P:
        P["item"].rotation_euler = (0, D(6 * math.sin(t * 1.3)), 0)

    mat = P.get("_paper")
    if mat is not None and mat.node_tree:
        g = _ease((t - spec.get("light_at", -2.0)) / 2.0) if spec.get("hold") == "lit" else 0.0
        node = mat.node_tree.nodes.get("Principled BSDF")
        if node is None:
            return
        rgb = tuple(a + (b - a) * g for a, b in zip((214, 196, 150), (255, 214, 90)))
        colour = tuple((v / 255.0) ** 2.2 for v in rgb) + (1.0,)
        frame = int(round(t * ctx["fps"])) + 1
        for name, value in (("Base Color", colour), ("Emission Color", colour), ("Emission Strength", 0.1 + 0.8 * g)):
            sock = node.inputs.get(name)
            if sock is not None and not sock.is_linked:
                sock.default_value = value
                sock.keyframe_insert("default_value", frame=frame)
