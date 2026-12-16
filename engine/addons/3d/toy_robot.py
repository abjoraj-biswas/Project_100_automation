"""Button, a little toy robot friend (3D stage prop "toy_robot"). Spec: {"name": "toy_robot", "dx": 0.46, "dy": -0.12, "keys": [[0, "idle"]], "size": 1.0}
A round mint-green wind-up toy with big eyes and a pink antenna ball (~0.45 m tall) at host + (dx, dy) m, on the floor. keys: [[time_s, mode], ...] mode: idle | wave | shy (paws up by the cheeks, head down) | look (leans in, towards the host's side) | sniff (holds a tiny pretend mango cube to its face) | lick (same cube, little tongue) | chew (pretend chewing) | happy (hops, arms up) | dance (sways side to side, arms up one after the other, bouncy twist)."""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.46), hy + spec.get("dy", -0.12)
    mint = C.mat("Prop_RobotMint", (140, 218, 204), 0.55, 0.25)
    blue = C.mat("Prop_RobotBlue", (128, 176, 238), 0.55, 0.25)
    face = C.mat("Prop_RobotFace", (250, 248, 240), 0.6, 0.15)
    ink = C.mat("Prop_RobotInk", (40, 30, 50), 0.3, 0.5)
    white = C.mat("Prop_RobotShine", (255, 255, 255), 0.4, 0.3, emit=0.4)
    pink = C.mat("Prop_RobotPink", (255, 140, 170), 0.55, 0.2)
    yellow = C.mat("Prop_RobotYellow", (255, 214, 80), 0.55, 0.2)
    mango = C.mat("Prop_RobotMango", (255, 180, 36), 0.5, 0.25)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_RobotRoot", col, (x0, y0, 0))
    for s in (-1, 1):
        P[f"leg{s}"] = C.cylinder(f"Prop_RobotLeg{s}", col, 0.028, 0.07, blue, (s * 0.045, 0, 0.045), outline=0.004, parent=root)
        P[f"foot{s}"] = C.ellipsoid(f"Prop_RobotFoot{s}", col, (0.045, 0.055, 0.025), blue, (s * 0.05, -0.012, 0.025), outline=0.004, parent=root)
    P["body"] = C.box("Prop_RobotBody", col, (0.19, 0.13, 0.15), mint, (0, 0, 0.15), bevel=0.04, outline=0.004, parent=root)
    P["button"] = C.ellipsoid("Prop_RobotButton", col, (0.028, 0.012, 0.028), yellow, (0, -0.07, 0.15), outline=0.003, parent=root)
    head = P["head"] = C.empty("Prop_RobotHeadPivot", col, (0, 0, 0.23), parent=root)
    P["skull"] = C.box("Prop_RobotHead", col, (0.23, 0.15, 0.17), mint, (0, 0, 0.09), bevel=0.06, outline=0.004, parent=head)
    P["screen"] = C.box("Prop_RobotScreen", col, (0.18, 0.02, 0.12), face, (0, -0.074, 0.088), bevel=0.009, parent=head)
    P["stick"] = C.cylinder("Prop_RobotAntenna", col, 0.007, 0.055, blue, (0, 0, 0.195), outline=0.003, parent=head)
    P["tip"] = C.ellipsoid("Prop_RobotTip", col, (0.025, 0.025, 0.025), pink, (0, 0, 0.235), outline=0.003, parent=head)
    for s in (-1, 1):
        P[f"ear{s}"] = C.ellipsoid(f"Prop_RobotEar{s}", col, (0.018, 0.035, 0.035), yellow, (s * 0.12, 0, 0.09), outline=0.003, parent=head)
        P[f"eye{s}"] = C.ellipsoid(f"Prop_RobotEye{s}", col, (0.017, 0.008, 0.023), ink, (s * 0.043, -0.086, 0.105), parent=head)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_RobotEyeShine{s}", col, (0.006, 0.004, 0.007), white, (s * 0.043 + 0.005, -0.095, 0.114), parent=head)
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_RobotCheek{s}", col, (0.017, 0.004, 0.011), pink, (s * 0.066, -0.086, 0.065), parent=head)
        arm = P[f"arm{s}"] = C.empty(f"Prop_RobotArmPivot{s}", col, (s * 0.11, -0.01, 0.2), parent=root)
        P[f"limb{s}"] = C.limb(f"Prop_RobotArm{s}", col, (0, 0, 0), (s * 0.012, 0, -0.09), 0.022, blue, outline=0.003, parent=arm)
        P[f"hand{s}"] = C.ellipsoid(f"Prop_RobotHand{s}", col, (0.03, 0.03, 0.03), yellow, (s * 0.014, 0, -0.105), outline=0.003, parent=arm)
    P["mouth"] = C.ellipsoid("Prop_RobotMouth", col, (0.022, 0.005, 0.008), ink, (0, -0.087, 0.055), parent=head)
    P["tongue"] = C.ellipsoid("Prop_RobotTongue", col, (0.014, 0.008, 0.018), pink, (0, -0.092, 0.042), parent=head)
    P["cube"] = C.box("Prop_RobotCube", col, (0.058, 0.058, 0.058), mango, (-0.07, -0.13, 0.23), bevel=0.012, outline=0.004, parent=root)
    return P


def _mode(t, keys):
    mode, since = keys[0][1], 0.0
    for kt, m in keys:
        if t >= kt:
            mode, since = m, t - kt
    return mode, since


def animate(P, t, ctx, spec):
    D = ctx["D"]
    mode, since = _mode(t, spec.get("keys", [[0, "idle"]]))
    k = min(1.0, since / 0.5)
    k = k * k * (3 - 2 * k)
    size = spec.get("size", 1.0)
    z, lean, tilt, turn, roll = 0.004 * math.sin(t * 2.4), 0.0, 0.0, 0.0, D(3 * math.sin(t * 1.7))
    arms = {-1: [0.0, 8.0], 1: [0.0, 8.0]}                      # [forward, outward] degrees
    mouth, tongue, cube = (1.0, 1.0, 1.0), 0.0, 0.0
    if mode == "wave":
        arms[1] = [0.0, 8 + k * (130 + 20 * math.sin(t * 7))]
    elif mode == "shy":
        arms = {-1: [95 * k, 28 * k], 1: [95 * k, 28 * k]}
        tilt, turn = 10 * k, 14 * k * math.sin(t * 1.6)
    elif mode == "look":
        lean, turn = 9 * k, -22 * k
    elif mode == "sniff":
        arms[-1] = [105 * k, 0]
        cube, tilt = k, 6 + 5 * math.sin(t * 6)
    elif mode == "lick":
        arms[-1] = [105 * k, 0]
        cube = k
        tongue = k * (0.5 + 0.5 * abs(math.sin(t * 4)))
    elif mode == "chew":
        mouth = (1.0, 1.0, 0.6 + 1.2 * abs(math.sin(t * 7)))
        tilt = 4 * math.sin(t * 7)
    elif mode == "happy":
        arms = {-1: [0, 8 + k * 135], 1: [0, 8 + k * 135]}
        z = 0.06 * abs(math.sin(t * 5)) * k
        mouth = (1.3, 1.0, 2.0)
    elif mode == "dance":
        b = math.sin(t * 4.4)
        arms = {-1: [20 * k, 8 + k * (60 + 75 * max(0.0, b))], 1: [20 * k, 8 + k * (60 + 75 * max(0.0, -b))]}
        z = 0.045 * abs(math.sin(t * 8.8)) * k
        roll = D(14 * b * k); tilt = 8 * k * math.sin(t * 8.8)
        mouth = (1.3, 1.0, 2.0)
    P["root"].location = (P["_x0"], P["_y0"], z)
    P["root"].scale = (size, size, size)
    P["root"].rotation_euler = (D(lean), (roll if mode == "dance" else 0), D(-12 + (25 * math.sin(t * 4.4) * k if mode == "dance" else 0)))
    P["head"].rotation_euler = (D(tilt), roll, D(turn))
    for s in (-1, 1):
        fwd, out = arms[s]
        P[f"arm{s}"].rotation_euler = (D(-fwd), D(-s * out), 0)
    blink = (t % 3.1) > 3.1 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)
        P[f"shine{s}"].scale = (0, 0, 0) if blink else (1, 1, 1)
    P["mouth"].scale = mouth
    P["tongue"].scale = (tongue, tongue, tongue)
    P["cube"].scale = (cube, cube, cube)
    P["tip"].scale = (1 + 0.1 * math.sin(t * 3),) * 3
