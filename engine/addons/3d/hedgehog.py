"""Hazel the little hedgehog (3D stage prop "hedgehog"). Spec: {"name": "hedgehog", "dx": 0.52, "dy": -0.12, "move": "idle", "eyes": "awake", "size": 1.0}
A round, soft hedgehog with a cream face and button nose (~0.35 m tall) beside the host at host + (dx, dy) m, facing
the camera. move: idle | waddle_in (walks in from the right, arrives by 3.5 s) | wave | hum (slow sway) | giggle
(small slow bounces). eyes: awake | drowsy | asleep. "yawn_at": seconds = one little yawn.
"""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.52), hy + spec.get("dy", -0.12)
    fur = C.mat("Prop_HogFur", (176, 128, 98), 0.7, 0.08)
    tuft = C.mat("Prop_HogTuft", (206, 162, 128), 0.7, 0.08)
    cream = C.mat("Prop_HogCream", (255, 232, 204), 0.65, 0.08)
    nose = C.mat("Prop_HogNose", (110, 70, 70), 0.4, 0.4)
    eye = C.mat("Prop_HogEye", (40, 30, 50), 0.3, 0.5)
    white = C.mat("Prop_HogShine", (255, 255, 255), 0.4, 0.3, emit=0.5)
    pink = C.mat("Prop_HogCheek", (255, 150, 170), 0.7, 0.05)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_HogRoot", col, (x0, y0, 0))

    def ball(name, r, m, loc, parent=root, ol=0.004, rot=(0, 0, 0)):
        P[name] = C.ellipsoid("Prop_Hog_" + name, col, r, m, loc, rot, outline=ol, parent=parent)
        return P[name]

    for s in (-1, 1):
        ball(f"foot{s}", (0.05, 0.065, 0.03), cream, (s * 0.075, -0.08, 0.03))
    body = P["body"] = C.empty("Prop_HogBodyPivot", col, (0, 0, 0.18), parent=root)
    # soft rounded quill tufts round the back and the top
    for ring, (n, span, yy, rad) in enumerate(((13, 125, 0.02, 0.165), (11, 105, 0.075, 0.14))):
        for i in range(n):
            a = D(-span + 2 * span * i / (n - 1))
            ball(f"tuft{ring}_{i}", (0.03, 0.03, 0.058), tuft if (i + ring) % 2 else fur,
                 (rad * math.sin(a), yy, rad * math.cos(a)), parent=body, rot=(0, a, 0), ol=0.003)
    ball("back", (0.175, 0.125, 0.165), fur, (0, 0.015, 0), parent=body)
    ball("face", (0.12, 0.07, 0.11), cream, (0, -0.085, -0.025), parent=body)
    for s in (-1, 1):
        ball(f"ear{s}", (0.032, 0.02, 0.032), cream, (s * 0.1, -0.11, 0.075), parent=body)
        ball(f"eye{s}", (0.016, 0.01, 0.022), eye, (s * 0.042, -0.15, 0.012), parent=body, ol=0.0)
        ball(f"shine{s}", (0.005, 0.004, 0.006), white, (s * 0.042 + 0.006, -0.16, 0.021), parent=body, ol=0.0)
        ball(f"cheek{s}", (0.019, 0.008, 0.012), pink, (s * 0.073, -0.141, -0.03), parent=body, ol=0.0)
        ball(f"paw{s}", (0.028, 0.025, 0.04), cream, (s * 0.125, -0.1, -0.07), parent=body)
    ball("nose", (0.022, 0.018, 0.017), nose, (0, -0.162, -0.02), parent=body, ol=0.0)
    for i in range(5):
        a = (i - 2) / 2.0
        ball(f"smile{i}", (0.007, 0.005, 0.006), eye, (a * 0.024, -0.152, -0.062 + 0.012 * a * a), parent=body, ol=0.0)
    ball("mouth", (0.017, 0.008, 0.022), nose, (0, -0.152, -0.058), parent=body, ol=0.0)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    move = spec.get("move", "idle")
    s = spec.get("size", 1.0)
    x, z, roll = P["_x0"], 0.0, 0.0
    if move == "waddle_in":
        k = min(1.0, t / 3.5)
        x += 0.5 * (1 - k * k * (3 - 2 * k))
        roll = 6 * math.sin(t * 6.0) * (1 - k)
    elif move == "hum":
        roll = 6 * math.sin(t * 1.5)
    elif move == "giggle":
        z = 0.025 * abs(math.sin(t * 3.4))
    P["root"].location = (x, P["_y0"], z)
    P["root"].rotation_euler = (0, D(roll), D(-10))
    P["root"].scale = (s, s, s)
    breathe = 1.0 + 0.018 * math.sin(t * 1.8)
    P["body"].scale = (1, 1, breathe)
    lift = (0.07 + 0.025 * math.sin(t * 4.0)) if move == "wave" else 0.0
    P["paw1"].location = (0.125 + lift * 0.5, -0.1, -0.07 + lift)
    eyes = spec.get("eyes", "awake")
    open_k = 1.0
    if eyes == "drowsy":
        open_k = 0.45 + 0.15 * math.sin(t * 1.3)
    elif eyes == "asleep":
        open_k = 0.14
    if (t % 3.3) > 3.3 - 0.13:
        open_k = min(open_k, 0.15)
    yawn = 0.0
    at = spec.get("yawn_at")
    if at is not None and at <= t <= at + 2.2:
        yawn = math.sin(math.pi * (t - at) / 2.2)
        open_k = min(open_k, 1.0 - 0.85 * yawn)
    for side in (-1, 1):
        P[f"eye{side}"].scale = (1, 1, open_k)
        P[f"shine{side}"].scale = (1, 1, 1) if open_k > 0.6 else (0.001, 0.001, 0.001)
    P["mouth"].scale = (yawn, yawn, yawn) if yawn > 0.02 else (0.001, 0.001, 0.001)
    for i in range(5):
        P[f"smile{i}"].scale = (0.001, 0.001, 0.001) if yawn > 0.1 else (1, 1, 1)
