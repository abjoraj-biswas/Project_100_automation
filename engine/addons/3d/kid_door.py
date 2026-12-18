"""Little front door (3D stage prop "kid_door"): a bright round-topped storybook door, about 1.05 m tall, in its own frame
beside the host, a round window, a golden knob and a little heart sign. With the host action "knock" it gives a small
shake at each knock; "open_at" (s) swings it open towards the camera (a warm light inside) so a visitor can be there.
Spec: {"name": "kid_door", "dx": 0.42, "dy": 0.05, "color": "blue", "open_at": 2.0, "tag": "a"}
color: blue | red | yellow | green | lilac. Stands on the floor; the host's knock paw reaches it at dx 0.35-0.5."""
import math

KIND = "prop"
NO_SHADOW = False

COLORS = {"blue": (110, 170, 240), "red": (235, 105, 110), "yellow": (250, 205, 90), "green": (120, 200, 140),
          "lilac": (185, 150, 230)}
H, W = 1.05, 0.56          # door leaf height / width (m)
KNOCK_TAPS = (0.45, 0.8, 1.15)   # same as engine/blender_render.py


def build(ctx, spec):
    C, D, col, V = ctx["C"], ctx["D"], ctx["coll"], ctx["Vector"]
    hx, hy = ctx["host_xy"]
    dx = float(spec.get("dx", 0.42)); side = 1 if dx >= 0 else -1
    x0, y0 = hx + dx + side * W / 2, hy + float(spec.get("dy", 0.05))
    tag = str(spec.get("tag", "a"))
    wood = C.mat(f"Prop_KDoor{tag}Wood", COLORS.get(spec.get("color", "blue"), COLORS["blue"]), 0.55, 0.15)
    frame_m = C.mat(f"Prop_KDoor{tag}Frame", (250, 244, 232), 0.6, 0.1)
    gold = C.mat(f"Prop_KDoor{tag}Knob", (255, 200, 70), 0.3, 0.4, metal=0.3)
    glass = C.mat(f"Prop_KDoor{tag}Glass", (190, 230, 255), 0.2, 0.4, emit=0.15)
    warm = C.mat(f"Prop_KDoor{tag}Warm", (255, 220, 150), 0.6, 0.1, emit=0.8)
    pink = C.mat(f"Prop_KDoor{tag}Heart", (255, 130, 170), 0.5, 0.1)
    root = C.empty(f"Prop_KDoor{tag}Root", col, (x0, y0, 0))
    rz = D(-side * 18)        # turned a little towards the host: it faces the camera and the knocking paw
    root.rotation_euler = (0, 0, rz)
    P = {"root": root}
    # frame: two posts and a round top (half ring of boxes)
    for k in (-1, 1):
        P[f"post{k}"] = C.box(f"Prop_KDoor{tag}Post{k}", col, (0.07, 0.1, H - W / 2), frame_m,
                              (k * (W / 2 + 0.035), 0, (H - W / 2) / 2), outline=0.005, parent=root)
    for i in range(9):
        a = math.pi * i / 8
        P[f"arch{i}"] = C.box(f"Prop_KDoor{tag}Arch{i}", col, (0.08, 0.1, 0.07), frame_m,
                              ((W / 2 + 0.035) * math.cos(a), 0, H - W / 2 + (W / 2 + 0.035) * math.sin(a)),
                              rot=(0, -a + math.pi / 2, 0), outline=0.004, parent=root)
    # warm light behind the door (seen when it opens)
    P["warm"] = C.box(f"Prop_KDoor{tag}Inside", col, (W, 0.02, H - 0.02), warm, (0, 0.06, H / 2), parent=root)
    # the leaf hangs on a hinge at the far edge (away from the host) and opens towards the camera
    hinge = P["hinge"] = C.empty(f"Prop_KDoor{tag}Hinge", col, (side * W / 2, -0.01, 0), parent=root)
    P["leaf"] = C.box(f"Prop_KDoor{tag}Leaf", col, (W, 0.045, H - W / 2), wood, (-side * W / 2, 0, (H - W / 2) / 2),
                      bevel=0.01, outline=0.006, parent=hinge)
    P["top"] = C.cylinder(f"Prop_KDoor{tag}Top", col, W / 2, 0.045, wood, (-side * W / 2, 0, H - W / 2),
                          rot=(D(90), 0, 0), seg=24, outline=0.006, parent=hinge)
    P["win"] = C.cylinder(f"Prop_KDoor{tag}Win", col, 0.09, 0.02, glass, (-side * W / 2, -0.03, H - W / 2 + 0.02),
                          rot=(D(90), 0, 0), seg=20, outline=0.004, parent=hinge)
    P["knob"] = C.ellipsoid(f"Prop_KDoor{tag}KnobB", col, (0.035, 0.035, 0.035), gold,
                            (-side * (W - 0.09), -0.05, 0.42), outline=0.003, parent=hinge)
    for k in (-1, 1):   # a little heart sign: two round lobes and a point
        P[f"h{k}"] = C.ellipsoid(f"Prop_KDoor{tag}H{k}", col, (0.035, 0.012, 0.035), pink,
                                 (-side * W / 2 + k * 0.03, -0.03, 0.66), outline=0.003, parent=hinge)
    P["hp"] = C.box(f"Prop_KDoor{tag}HP", col, (0.06, 0.02, 0.06), pink, (-side * W / 2, -0.03, 0.625),
                    rot=(0, D(45), 0), parent=hinge)
    P["_side"] = side; P["_rz"] = rz
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]; side = P["_side"]
    shake = 0.0
    if "knock" in (ctx.get("host_actions") or []):
        at = float(spec.get("knock_at", 0.0))
        shake = sum(max(0.0, 1.0 - abs(t - at - tt) / 0.08) for tt in KNOCK_TAPS)
    oa = spec.get("open_at")
    o = 0.0 if oa is None else max(0.0, min(1.0, (t - float(oa)) / 0.8))
    o = o * o * (3 - 2 * o)
    P["hinge"].rotation_euler = (D(0.8 * shake), 0, D(side * 95 * o))
