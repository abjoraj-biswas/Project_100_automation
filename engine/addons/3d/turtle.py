"""Momo the little turtle (3D stage prop "turtle"). Spec: {"name": "turtle", "dx": 0.55, "dy": -0.1, "move": "peek"}
Sits beside the host at host + (dx, dy) m, ~0.45 m tall, facing the camera. move: shy (only the eyes peek over the
shell) | peek (head slowly rises out of the shell, out by ~3 s) | idle (head out) | wave (head out, flipper waves)
| hop (little happy hops). With move shy, "tuck": true hides the whole head inside the shell.
"""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.55), hy + spec.get("dy", -0.1)
    shell = C.mat("Prop_TurtleShell", (96, 184, 150), 0.6, 0.15)
    patch = C.mat("Prop_TurtlePatch", (148, 214, 176), 0.6, 0.15)
    rim = C.mat("Prop_TurtleRim", (250, 220, 140), 0.6, 0.1)
    skin = C.mat("Prop_TurtleSkin", (186, 228, 130), 0.6, 0.1)
    eye = C.mat("Prop_TurtleEye", (40, 30, 50), 0.3, 0.5)
    white = C.mat("Prop_TurtleShine", (255, 255, 255), 0.4, 0.3, emit=0.5)
    pink = C.mat("Prop_TurtleCheek", (255, 150, 170), 0.7, 0.05)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_TurtleRoot", col, (x0, y0, 0))

    def ball(name, r, m, loc, parent=root, ol=0.004, rot=(0, 0, 0)):
        P[name] = C.ellipsoid("Prop_Turtle_" + name, col, r, m, loc, rot, outline=ol, parent=parent)
        return P[name]

    ball("shell", (0.17, 0.12, 0.14), shell, (0, 0, 0.15))
    ball("rim", (0.185, 0.13, 0.032), rim, (0, 0, 0.075))
    for i, (px, pz, r) in enumerate(((0.0, 0.18, 0.05), (-0.095, 0.135, 0.032), (0.095, 0.135, 0.032))):
        yy = -0.12 * math.sqrt(max(0.05, 1 - (px / 0.17) ** 2 - ((pz - 0.15) / 0.14) ** 2))
        ball(f"patch{i}", (r, 0.012, r * 0.85), patch, (px, yy - 0.002, pz), ol=0.0)
    for s in (-1, 1):
        ball(f"foot{s}", (0.055, 0.06, 0.035), skin, (s * 0.11, -0.09, 0.035))
    sd = -1 if spec.get("dx", 0.55) > 0 else 1        # the waving flipper on the side facing the host (stays in frame)
    P["_sd"] = sd
    arm = P["arm"] = C.empty("Prop_TurtleArmPivot", col, (0.14 * sd, -0.07, 0.13), parent=root)
    ball("flipper", (0.075, 0.03, 0.036), skin, (0.065 * sd, 0, 0), parent=arm)

    head = P["head"] = C.empty("Prop_TurtleHeadPivot", col, (0, 0.015, 0.37), parent=root)
    ball("neck", (0.045, 0.04, 0.09), skin, (0, 0.01, -0.09), parent=head)
    ball("headball", (0.10, 0.085, 0.09), skin, (0, 0, 0), parent=head)
    for s in (-1, 1):
        ball(f"eye{s}", (0.018, 0.01, 0.025), eye, (s * 0.038, -0.082, 0.018), parent=head, ol=0.0)
        ball(f"shine{s}", (0.006, 0.004, 0.007), white, (s * 0.038 + 0.006, -0.093, 0.028), parent=head, ol=0.0)
        ball(f"cheek{s}", (0.018, 0.008, 0.011), pink, (s * 0.062, -0.07, -0.016), parent=head, ol=0.0)
    for i in range(5):                                              # small smile made of dots
        a = (i - 2) / 2.0
        ball(f"smile{i}", (0.007, 0.005, 0.006), eye, (a * 0.024, -0.084, -0.032 + 0.012 * a * a), parent=head, ol=0.0)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    move = spec.get("move", "idle")
    out = 1.0
    if move == "shy":
        out = 0.0
    elif move == "peek":
        k = min(1.0, max(0.0, (t - 1.2) / 1.8))
        out = k * k * (3 - 2 * k)
    z = 0.0
    if move == "hop":
        z = 0.06 * abs(math.sin(t * math.pi * 1.5))
    P["root"].location = (P["_x0"], P["_y0"], z)
    P["root"].rotation_euler = (0, 0, D(-10))
    # tucked: head low behind the shell so only the eyes peek over it
    hz = 0.27 + 0.11 * out + 0.004 * math.sin(t * 2.2)
    if move == "shy" and spec.get("tuck"):                         # "tuck": true = head fully inside the shell
        hz = 0.16
    P["head"].location = (0, 0.015, hz)
    P["head"].rotation_euler = (0, D((12 * math.sin(t * 3.5)) if move == "wave" else 5 * math.sin(t * 1.8)), 0)
    lift = (-105 - 35 * math.sin(t * 7.0)) if move == "wave" else (-30 if move == "hop" else 15)   # flipper high over the shell
    P["arm"].rotation_euler = (0, D(lift * P.get("_sd", 1)), 0)
    blink = (t % 3.3) > 3.3 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)
